#!/usr/bin/env bash
# Crea una entidad de servicio con rol Contributor en el grupo de recursos (GitHub Actions).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_FILE="${SCRIPT_DIR}/sp-github-actions.json"

RESOURCE_GROUP="${1:-}"
SP_NAME="${2:-github-actions-tareas}"

if [[ -z "${RESOURCE_GROUP}" ]]; then
  echo "Uso: ./create-github-sp.sh <RESOURCE_GROUP> [NOMBRE_SP]"
  exit 1
fi

RG_ID="$(az group show --name "${RESOURCE_GROUP}" --query id -o tsv)"

echo "==> Creando entidad de servicio '${SP_NAME}' con Contributor en:"
echo "    ${RG_ID}"

# Requiere Azure CLI reciente. Salida JSON (clientSecret solo se muestra una vez).
az ad sp create-for-rbac \
  --name "${SP_NAME}" \
  --role Contributor \
  --scopes "${RG_ID}" \
  --json-auth > "${OUT_FILE}"

echo ""
echo "Se ha creado ${OUT_FILE}"
echo "NO subas ese archivo al repositorio."
echo ""
echo "Configura en GitHub → Settings → Secrets → Actions:"
echo "  AZURE_CLIENT_ID    = (campo clientId del JSON)"
echo "  AZURE_TENANT_ID    = (campo tenantId del JSON)"
echo "  AZURE_SUBSCRIPTION_ID = (campo subscriptionId del JSON)"
echo "  AZURE_CLIENT_SECRET = (campo clientSecret del JSON)"
echo ""
echo "Variables del repositorio:"
echo "  ACR_PUSH_ENABLED = true"
echo "  ACR_NAME = <tu registro sin .azurecr.io>"
echo "  CONTAINER_APP_DEPLOY_ENABLED = true   (opcional)"
echo "  CONTAINER_APP_NAME = <nombre de la app>"
echo "  AZURE_RESOURCE_GROUP = ${RESOURCE_GROUP}"
