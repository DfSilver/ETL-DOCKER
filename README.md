# ETL Project - NFL Play by Play Analysis

Este proyecto procesa datos de jugadas de la NFL (play-by-play) para calcular estadísticas de equipos, incluyendo victorias y yardas totales.

## Estructura del Proyecto

```
ETL PROJECT/
├── ETL.py              # Script principal de ETL
├── pbp-2024.csv       # Datos de entrada (play by play data)
├── Dockerfile         # Configuración del contenedor
├── requirements.txt   # Dependencias del proyecto
└── requirements_docker.txt  # Dependencias específicas para Docker
```

## Requisitos Previos

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) instalado y en ejecución
- ~500MB de espacio libre para la imagen Docker

## Instalación y Ejecución

### 1. Construir la Imagen Docker

Desde la terminal, en el directorio del proyecto, ejecutar:

```bash
docker build -t nfl-etl .
```

### 2. Ejecutar el Contenedor

Hay dos formas de ejecutar el contenedor:

#### Opción 1: Ejecución Simple
```bash
docker run --rm nfl-etl
```

#### Opción 2: Guardar Resultados Localmente
```bash
# En PowerShell
docker run --rm -v "${PWD}/etl_output:/app/etl_output" nfl-etl

# En CMD
docker run --rm -v "%cd%/etl_output:/app/etl_output" nfl-etl

# En Bash/Linux
docker run --rm -v "$(pwd)/etl_output:/app/etl_output" nfl-etl
```

## Resultados

El script generará dos archivos en el directorio `etl_output/`:

1. `team_summary.csv`: Resumen completo por equipo
2. `top_10_teams.csv`: Top 10 equipos por victorias

## Desarrollo Local

Si prefieres ejecutar el script localmente sin Docker:

1. Crear un entorno virtual:
```bash
python -m venv venv
```

2. Activar el entorno:
```bash
# En Windows PowerShell
.\venv\Scripts\Activate.ps1

# En Windows CMD
.\venv\Scripts\activate.bat

# En Linux/Mac
source venv/bin/activate
```

3. Instalar dependencias:
```bash
pip install -r requirements.txt
```

4. Ejecutar el script:
```bash
python ETL.py
```

## Troubleshooting

### Problemas Comunes

1. Si Docker no puede acceder al directorio local:
   - Asegúrate de que Docker Desktop tiene permiso para acceder a tus archivos locales
   - Verifica que estás en el directorio correcto al ejecutar los comandos

2. Si la construcción falla:
   ```bash
   # Limpiar caché de Docker e intentar nuevamente
   docker builder prune
   docker build --no-cache -t nfl-etl .
   ```

3. Para ver los logs del contenedor:
   ```bash
   docker run --rm nfl-etl 2>&1 | tee etl.log
   ```

## Licencia

Este proyecto está disponible bajo la licencia MIT.
