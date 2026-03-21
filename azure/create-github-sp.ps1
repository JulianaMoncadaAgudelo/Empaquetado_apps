#Requires -Version 5.1
<#
.SYNOPSIS
    Crea una entidad de servicio (Contributor en el RG) para GitHub Actions.
.EXAMPLE
    .\create-github-sp.ps1 -ResourceGroup "rg-tareas-entregable5"
#>
param(
    [Parameter(Mandatory = $true)]
    [string] $ResourceGroup,

    [string] $SpName = "github-actions-tareas"
)

$ErrorActionPreference = "Stop"
if (-not (Get-Command az -ErrorAction SilentlyContinue)) {
    Write-Error "Azure CLI (az) no encontrado."
}

$rgId = az group show --name $ResourceGroup --query id -o tsv
if (-not $rgId) {
    Write-Error "No se encontró el grupo de recursos: $ResourceGroup"
}

$outFile = Join-Path $PSScriptRoot "sp-github-actions.json"
Write-Host "==> Creando SP '$SpName' con rol Contributor en:"
Write-Host "    $rgId"

az ad sp create-for-rbac `
    --name $SpName `
    --role Contributor `
    --scopes $rgId `
    --json-auth | Set-Content -Path $outFile -Encoding UTF8

Write-Host ""
Write-Host "Credenciales guardadas en: $outFile" -ForegroundColor Yellow
Write-Host "NO subas ese archivo a git. Cópialo a GitHub Secrets y bórralo o guárdalo fuera del repo."
Write-Host ""
$json = Get-Content $outFile -Raw | ConvertFrom-Json
Write-Host "GitHub → Settings → Secrets and variables → Actions → Secrets:"
Write-Host "  AZURE_CLIENT_ID       = $($json.clientId)"
Write-Host "  AZURE_TENANT_ID       = $($json.tenantId)"
Write-Host "  AZURE_SUBSCRIPTION_ID = $($json.subscriptionId)"
Write-Host "  AZURE_CLIENT_SECRET   = $($json.clientSecret)"
Write-Host ""
Write-Host "Variables del repositorio:"
Write-Host "  ACR_PUSH_ENABLED = true"
Write-Host "  ACR_NAME = <nombre del registro>"
Write-Host "  CONTAINER_APP_DEPLOY_ENABLED = true"
Write-Host "  CONTAINER_APP_NAME = <nombre container app>"
Write-Host "  AZURE_RESOURCE_GROUP = $ResourceGroup"
