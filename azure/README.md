# Primer despliegue en Azure (Container Registry + Container Apps)

Guía para el entregable 5: crear recursos, construir la imagen en ACR y publicar la app. Requisitos: [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) instalado y sesión iniciada (`az login`).

## Orden recomendado

1. Ejecutar **`first-deploy.ps1`** (Windows) o **`first-deploy.sh`** (Linux/macOS/WSL) desde esta carpeta, ajustando parámetros.
2. Anotar la **URL** de la aplicación y probar `GET /health`.
3. Configurar **MySQL en Azure** (Flexible Server) o actualizar variables de la app con tu `DATABASE_URL` (ver más abajo).
4. Crear la **entidad de servicio** para GitHub Actions con **`create-github-sp.ps1`** / **`.sh`** y copiar valores a **Secrets** del repositorio.

## Scripts

| Script | Uso |
|--------|-----|
| `first-deploy.ps1` | PowerShell: RG, ACR, Log Analytics, Container Apps Environment, build en ACR, Container App |
| `first-deploy.sh` | Bash: mismo flujo |
| `create-github-sp.ps1` | Crea SP con rol **Contributor** en el grupo de recursos (push ACR + `containerapp update`) |
| `create-github-sp.sh` | Igual en Bash |

**Convención de imagen** (alineada con GitHub Actions): `NOMBRE_ACR.azurecr.io/tareas-flask-app:latest`.

## Variables de la Container App

Tras el primer despliegue, la app puede arrancar con **SQLite** dentro del contenedor (datos no persistentes). Para el entregable con BD gestionada:

```bash
az containerapp update \
  --name TU_APP \
  --resource-group TU_RG \
  --set-env-vars \
    "DATABASE_URL=mysql+pymysql://USUARIO:PASSWORD@SERVIDOR.mysql.database.azure.com:3306/NOMBRE_BD?ssl_ca=/etc/ssl/certs/ca-certificates.crt" \
    "SECRET_KEY=tu-clave-secreta-larga"
```

(Ajusta SSL según tu imagen; en `python:slim` suele existir el bundle de CA. Si MySQL Azure exige SSL, PyMySQL lo usa con parámetros en la URL o opciones adicionales según tu configuración.)

También puedes editar variables en **Portal Azure** → tu Container App → **Containers** → **Environment variables**.

## Permisos (IAM) resumidos

| Identidad | Rol sugerido | Ámbito |
|-----------|----------------|--------|
| Tu usuario (portal/CLI) | Propietario o Colaborador en el RG | Grupo de recursos |
| Entidad de servicio (GitHub) | **Contributor** | Grupo de recursos donde están ACR y Container App |

Con **Contributor** en el RG, el workflow puede hacer `az acr login`, `docker push` y `az containerapp update`. En producción se pueden acotar roles (p. ej. solo **AcrPush** en ACR y permisos mínimos sobre la app).

## Conectar GitHub Actions

En el repositorio: **Settings → Secrets and variables → Actions**.

**Secrets:** `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_CLIENT_SECRET` (salida del script `create-github-sp`).

**Variables:** `ACR_PUSH_ENABLED` = `true`, `ACR_NAME`, y si despliegas automáticamente: `CONTAINER_APP_DEPLOY_ENABLED` = `true`, `CONTAINER_APP_NAME`, `AZURE_RESOURCE_GROUP`.

## Solución de problemas

- **Nombre de ACR no disponible:** debe ser único global; prueba otro `AcrName`.
- **Error al hacer pull de la imagen:** comprueba credenciales del registro en la Container App o usa identidad administrada + **AcrPull** (configuración avanzada).
- **502 / app no arranca:** revisa **Log stream** en la Container App y que el **puerto de destino** sea **5000** y **ingress** externo HTTP.
