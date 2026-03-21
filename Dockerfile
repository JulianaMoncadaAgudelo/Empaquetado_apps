# Imagen base oficial de Python
FROM python:3.12-slim

# Directorio de trabajo en el contenedor
WORKDIR /app

# Copiar e instalar dependencias
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el código de la aplicación
COPY . .

RUN chmod +x docker-entrypoint.sh

# Exponer el puerto 5000 para Flask
EXPOSE 5000

ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["python", "app.py"]
