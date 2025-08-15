# Usar imagen base oficial de Python 3.11-slim para mejor rendimiento
FROM python:3.11-slim

# Establecer variables de entorno para optimización
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Instalar dependencias del sistema necesarias
RUN apt-get update && apt-get install -y \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean
  
# Crear directorio de trabajo
WORKDIR /app

# Copiar requirements.txt primero para mejor cache de Docker
COPY requirements.txt .

# Instalar dependencias de Python
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el código de la aplicación
COPY app.py .

# Crear directorio de firmware
RUN mkdir -p firmware

# Exponer puerto para healthcheck (opcional)
EXPOSE 8080

# Comando principal
CMD ["python", "-u", "app.py"]
