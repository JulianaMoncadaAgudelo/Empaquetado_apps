#!/usr/bin/env bash
# Primer despliegue: ACR + Container Apps Environment + build + Container App.
# Uso: ./first-deploy.sh  (edita las variables de abajo o pásalas por entorno)

set -euo pipefail

# --- Configuración (obligatorio revisar) ---
LOCATION="${LOCATION:-westeurope}"
RESOURCE_GROUP="${RESOURCE_GROUP:-rg-tareas-entregable5}"
ACR_NAME="${ACR_NAME:-}"                    # Único global, solo letras y números, 5-50 caracteres
APP_NAME="${APP_NAME:-tareas-app}"
ENV_NAME="${ENV_NAME:-cae-tareas}"
LOG_ANALYTICS_NAME="${LOG_ANALYTICS_NAME:-law-tareas}"

# Directorio con Dockerfile (raíz del repo por defecto)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SOURCE_DIR="${SOURCE_DIR:-$REPO_ROOT}"

IMAGE_NAME="tareas-flask-app"
SUBSCRIPTION_ID="${SUBSCRIPTION_ID:-}"

if [[ -z "${ACR_NAME}" ]]; then
  echo "ERROR: Define ACR_NAME (nombre del Azure Container Registry, único global)."
  echo "Ejemplo: export ACR_NAME=mitareasacr123 && ./first-deploy.sh"
  exit 1
fi

if [[ -n "${SUBSCRIPTION_ID}" ]]; then
  az account set --subscription "${SUBSCRIPTION_ID}"
fi

echo "==> Registrando proveedores (idempotente)..."
az provider register -n Microsoft.App --wait 2>/dev/null || true
az provider register -n Microsoft.OperationalInsights --wait 2>/dev/null || true
az provider register -n Microsoft.ContainerRegistry --wait 2>/dev/null || true

echo "==> Grupo de recursos: ${RESOURCE_GROUP}"
az group create --name "${RESOURCE_GROUP}" --location "${LOCATION}" --output none

echo "==> Azure Container Registry: ${ACR_NAME}"
az acr create \
  --resource-group "${RESOURCE_GROUP}" \
  --name "${ACR_NAME}" \
  --sku Basic \
  --admin-enabled true \
  --output none

echo "==> Log Analytics workspace: ${LOG_ANALYTICS_NAME}"
az monitor log-analytics workspace create \
  --resource-group "${RESOURCE_GROUP}" \
  --workspace-name "${LOG_ANALYTICS_NAME}" \
  --location "${LOCATION}" \
  --output none

WORKSPACE_ID="$(az monitor log-analytics workspace show \
  --resource-group "${RESOURCE_GROUP}" \
  --workspace-name "${LOG_ANALYTICS_NAME}" \
  --query customerId -o tsv)"
WORKSPACE_KEY="$(az monitor log-analytics workspace get-shared-keys \
  --resource-group "${RESOURCE_GROUP}" \
  --workspace-name "${LOG_ANALYTICS_NAME}" \
  --query primarySharedKey -o tsv)"

echo "==> Container Apps environment: ${ENV_NAME}"
az containerapp env create \
  --name "${ENV_NAME}" \
  --resource-group "${RESOURCE_GROUP}" \
  --location "${LOCATION}" \
  --logs-workspace-id "${WORKSPACE_ID}" \
  --logs-workspace-key "${WORKSPACE_KEY}" \
  --output none

echo "==> Build de la imagen en ACR (desde ${SOURCE_DIR})..."
az acr build \
  --registry "${ACR_NAME}" \
  --resource-group "${RESOURCE_GROUP}" \
  --image "${IMAGE_NAME}:latest" \
  "${SOURCE_DIR}"

LOGIN_SERVER="${ACR_NAME}.azurecr.io"
ACR_USER="$(az acr credential show -n "${ACR_NAME}" --query username -o tsv)"
ACR_PASS="$(az acr credential show -n "${ACR_NAME}" --query 'passwords[0].value' -o tsv)"
SECRET_KEY="${SECRET_KEY:-$(openssl rand -hex 32)}"

echo "==> Container App: ${APP_NAME}"
az containerapp create \
  --name "${APP_NAME}" \
  --resource-group "${RESOURCE_GROUP}" \
  --environment "${ENV_NAME}" \
  --image "${LOGIN_SERVER}/${IMAGE_NAME}:latest" \
  --registry-server "${LOGIN_SERVER}" \
  --registry-username "${ACR_USER}" \
  --registry-password "${ACR_PASS}" \
  --target-port 5000 \
  --ingress external \
  --cpu 0.5 \
  --memory 1.0Gi \
  --min-replicas 1 \
  --max-replicas 3 \
  --env-vars "FLASK_DEBUG=false" "SECRET_KEY=${SECRET_KEY}" \
  --output none

FQDN="$(az containerapp show \
  --name "${APP_NAME}" \
  --resource-group "${RESOURCE_GROUP}" \
  --query properties.configuration.ingress.fqdn -o tsv)"

echo ""
echo "=== Listo ==="
echo "URL: https://${FQDN}"
echo "Health: https://${FQDN}/health"
echo "ACR_NAME para GitHub: ${ACR_NAME}"
echo "RESOURCE_GROUP: ${RESOURCE_GROUP}"
echo "CONTAINER_APP_NAME para GitHub: ${APP_NAME}"
echo ""
echo "SECRET_KEY generado o reutilizado está en la Container App (revisa en portal si lo necesitas)."
echo "Para MySQL en Azure, actualiza DATABASE_URL con: az containerapp update ... --set-env-vars ..."
