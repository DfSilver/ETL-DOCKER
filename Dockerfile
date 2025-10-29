# Usar Python 3.13 (misma versión que el venv local)
FROM python:3.13-slim

# Configurar variables de entorno
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# Copiar solo requirements_docker.txt primero para aprovechar la caché de Docker
COPY requirements_docker.txt /app/requirements.txt

# Instalar dependencias Python (pandas y sqlalchemy)
RUN pip install --no-cache-dir -r requirements.txt

# Copiar archivos del proyecto en orden de menos a más cambiantes
COPY pbp-2024.csv /app/
COPY ETL.py /app/

# Crear usuario no-root para seguridad
RUN useradd --create-home --shell /bin/bash appuser \
    && chown -R appuser:appuser /app

USER appuser

# Comando para ejecutar el ETL
ENTRYPOINT ["python", "ETL.py"]