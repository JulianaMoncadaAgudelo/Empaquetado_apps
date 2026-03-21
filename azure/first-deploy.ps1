#Requires -Version 5.1
<#
.SYNOPSIS
    Crea RG, ACR, Log Analytics, Container Apps Environment, build en ACR y Container App.
.DESCRIPTION
    Ejecutar desde PowerShell con Azure CLI instalado y 'az login' hecho.
    Ejemplo:
      .\first-deploy.ps1 -AcrName "mitareasacr2025"
#>
param(
    [Parameter(Mandatory = $true)]
    [string] $AcrName,

    [string] $Location = "westeurope",
    [string] $ResourceGroup = "rg-tareas-entregable5",
    [string] $AppName = "tareas-app",
    [string] $EnvName = "cae-tareas",
    [string] $LogAnalyticsName = "law-tareas",
    [string] $SubscriptionId = "",
    [string] $SourceDir = ""
)

$ErrorActionPreference = "Stop"
$ImageName = "tareas-flask-app"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Resolve-Path (Join-Path $ScriptDir "..")
if (-not $SourceDir) { $SourceDir = $RepoRoot.Path }

if (-not (Get-Command az -ErrorAction SilentlyContinue)) {
    Write-Error "Azure CLI (az) no está en el PATH. Instálalo desde https://aka.ms/installazurecliwindows"
}

if ($SubscriptionId) {
    az account set --subscription $SubscriptionId | Out-Null
}

Write-Host "==> Registrando proveedores..."
az provider register -n Microsoft.App --wait 2>$null
az provider register -n Microsoft.OperationalInsights --wait 2>$null
az provider register -n Microsoft.ContainerRegistry --wait 2>$null

Write-Host "==> Grupo de recursos: $ResourceGroup"
az group create --name $ResourceGroup --location $Location --output none

Write-Host "==> Azure Container Registry: $AcrName"
az acr create --resource-group $ResourceGroup --name $AcrName --sku Basic --admin-enabled true --output none

Write-Host "==> Log Analytics: $LogAnalyticsName"
az monitor log-analytics workspace create `
    --resource-group $ResourceGroup `
    --workspace-name $LogAnalyticsName `
    --location $Location `
    --output none

$workspaceId = az monitor log-analytics workspace show `
    --resource-group $ResourceGroup `
    --workspace-name $LogAnalyticsName `
    --query customerId -o tsv

$workspaceKey = az monitor log-analytics workspace get-shared-keys `
    --resource-group $ResourceGroup `
    --workspace-name $LogAnalyticsName `
    --query primarySharedKey -o tsv

Write-Host "==> Container Apps environment: $EnvName"
az containerapp env create `
    --name $EnvName `
    --resource-group $ResourceGroup `
    --location $Location `
    --logs-workspace-id $workspaceId `
    --logs-workspace-key $workspaceKey `
    --output none

Write-Host "==> Build de imagen en ACR (contexto: $SourceDir)..."
az acr build `
    --registry $AcrName `
    --resource-group $ResourceGroup `
    --image "${ImageName}:latest" `
    "$SourceDir"

$loginServer = "${AcrName}.azurecr.io"
$acrUser = az acr credential show -n $AcrName --query username -o tsv
$acrPass = az acr credential show -n $AcrName --query "passwords[0].value" -o tsv

$bytes = New-Object byte[] 32
[System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
$secretKey = [BitConverter]::ToString($bytes) -replace "-", ""

Write-Host "==> Container App: $AppName"
az containerapp create `
    --name $AppName `
    --resource-group $ResourceGroup `
    --environment $EnvName `
    --image "${loginServer}/${ImageName}:latest" `
    --registry-server $loginServer `
    --registry-username $acrUser `
    --registry-password $acrPass `
    --target-port 5000 `
    --ingress external `
    --cpu 0.5 `
    --memory 1.0Gi `
    --min-replicas 1 `
    --max-replicas 3 `
    --env-vars "FLASK_DEBUG=false" "SECRET_KEY=$secretKey" `
    --output none

$fqdn = az containerapp show --name $AppName --resource-group $ResourceGroup `
    --query "properties.configuration.ingress.fqdn" -o tsv

Write-Host ""
Write-Host "=== Listo ===" -ForegroundColor Green
Write-Host "URL:       https://$fqdn"
Write-Host "Health:    https://$fqdn/health"
Write-Host "ACR_NAME (GitHub):  $AcrName"
Write-Host "AZURE_RESOURCE_GROUP: $ResourceGroup"
Write-Host "CONTAINER_APP_NAME: $AppName"
Write-Host ""
Write-Host "Siguiente: crea la entidad de servicio con .\create-github-sp.ps1 y configura Secrets en GitHub."
