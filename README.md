# Bootcamp 5.0 Devlights · Data & Cloud · Grupo 9

# Distribudata — Inteligencia Comercial para Distribuidoras del NEA

Pipeline end-to-end de ingeniería y análisis de datos en **AWS (S3 + RDS PostgreSQL + EC2)** y **Metabase**, partiendo de una base transaccional sucia inspirada en **Chess ERP** (~6 millones de registros en 47 tablas) hasta un **Data Warehouse en Modelo Estrella** deflactado por inflación (IPC INDEC) y un dashboard gerencial publicado en internet.

## Integrantes del Equipo (Checkpoint 1)

- **Fernando Arce Obregon** — [fernandoarceobregon52@gmail.com](mailto:fernandoarceobregon52@gmail.com) — **Líder**
- **Geraldine Janet Rodriguez** — [rodriguez43208@gmail.com](mailto:rodriguez43208@gmail.com)
- **Juan Cruz San Lorenzo Diaz** — [sanlorenzojuancruz@gmail.com](mailto:sanlorenzojuancruz@gmail.com)
- **Juan Roman Zacarías** — [zacariasjuanro@gmail.com](mailto:zacariasjuanro@gmail.com)
- **Miguel Gustavo Garavaglia** — [garavagliamiguel23@gmail.com](mailto:garavagliamiguel23@gmail.com)

---

## Índice por Punto de la Consigna

1. **Base de datos transaccional (OLTP):** 47 tablas relacionales (con relaciones `1:N` y `N:N` como `pedido_detalle`, `stock` e `imputacion_cobranza`) y ~6M de registros → ver [docs/informe.md](docs/informe.md) y `sql/transaccional/`.
2. **Desnormalización y Modelo Estrella (OLAP):** Schema `dw` con dimensiones (`dim_fecha` + IPC, `dim_cliente`, `dim_producto`, `dim_vendedor`, `dim_reparto`) y hechos (`fact_ventas`, `fact_pedidos`, `fact_visitas`, `fact_liquidaciones`) → ver [docs/informe.md](docs/informe.md) y `sql/dw/`.
3. **Business Intelligence (Metabase):** Dashboard parametrizado conectado con usuario de solo lectura (`metabase_ro`) exclusivamente al schema `dw` → ver capturas en `docs/img/`.
4. **Despliegue Cloud en AWS:** Bucket privado en **S3** + **RDS PostgreSQL 18** privada + **EC2 Amazon Linux 2023** con Docker Compose → ver `docker-compose.yml` y `scripts/`.
5. **Informe completo, links y credenciales de acceso docente:** ver [docs/informe.md](docs/informe.md).

---

## Arquitectura de Datos (3 Schemas en RDS)

| Schema | Rol en el Pipeline | Quién lo escribe |
| :--- | :--- | :--- |
| `sucio` | Datos crudos descargados de AWS S3 (simula extracción de Chess ERP). Inmutable. | `scripts/cargar_dataset.sh` |
| `limpio` | Mismo modelo relacional con DDL estricto (`PK`, `FK`, `UNIQUE`, `CHECK`, `NOT NULL`). | `src/run_limpieza.py` |
| `dw` | Modelo Estrella optimizado para consultas analíticas en pesos constantes. | `src/build_dw.py` |

*(Las filas irrecuperables y mapas de deduplicación quedan auditados en el schema `auditoria`).*

---

## Estructura del Repositorio

El detalle de cada archivo y qué hay que actualizar en cada tarea está en [docs/guia_repo.md](docs/guia_repo.md).

```text
btcmp-data-devli-grupo-9/
├── README.md               # Presentación, arquitectura, índice de consigna y guía de reproducción
├── AGENTS.md               # Reglas de trabajo para el equipo y sus agentes de IA (CLAUDE.md lo importa)
├── .github/                # Plantilla de pull request
├── plan/                   # Plan maestro del proyecto y bitácora de acuerdos del equipo
│   ├── plan.md             # Plan completo (fuente de verdad, vive en main)
│   └── resumen_plan.md
├── docs/
│   ├── informe.md          # Informe oficial del TP Final (puntos 5a a 5f)
│   ├── creacion_dataset.md # Cómo se creó la base transaccional
│   ├── decisiones_limpieza.md
│   ├── resumen_proyecto.md # Qué se hizo y por qué (fuente de este README)
│   ├── guia_repo.md        # Mapa archivo por archivo y qué actualizar en cada tarea
│   └── img/                # Diagrama de arquitectura y capturas del dashboard
├── docker-compose.yml      # Contenedor de Metabase (puerto 3000)
├── .env.example            # Plantilla de variables de entorno (sin secretos)
├── .gitignore              # Protección de .env, *.pem, venv/, metabase-data/ y datasets
├── requirements.txt        # Dependencias Python (pandas, sqlalchemy, psycopg, dotenv)
├── sql/
│   ├── 00_schemas.sql      # Schemas dw y auditoria y rol metabase_ro (limpio lo crea ddl_limpio.sql)
│   ├── transaccional/      # ddl_limpio.sql, ddl_sucio.sql y distribudata.dbml
│   └── dw/                 # Scripts SQL del Modelo Estrella (dimensiones y hechos) + IPC INDEC
├── src/
│   ├── db.py               # Conexión centralizada a RDS y carga rápida por COPY
│   ├── utils.py            # Parsers de fechas, montos y normalización de texto
│   ├── perfilado.py        # Diagnóstico de datos sucios -> reportes/perfilado.md
│   ├── limpieza/           # Módulos de limpieza de las 12 tablas asignadas
│   │   ├── familia_producto.py
│   │   ├── marca.py
│   │   ├── producto.py
│   │   ├── bonificacion.py
│   │   ├── deposito.py
│   │   ├── compra.py
│   │   ├── compra_detalle.py
│   │   ├── remito_ingreso.py
│   │   ├── remito_detalle.py
│   │   ├── pago_proveedor.py
│   │   ├── proveedor.py
│   │   └── precio_producto.py
│   ├── run_limpieza.py     # Orquestador completo de limpieza (sucio -> limpio)
│   ├── controles.py        # Conciliación y control de calidad -> reportes/controles.md
│   └── build_dw.py         # Construcción del Modelo Estrella (limpio -> dw)
├── scripts/
│   ├── cargar_dataset.sh   # Descarga el dataset desde AWS S3 y lo carga en RDS (sucio)
│   └── pipeline.sh         # Ejecución automatizada: limpieza + controles + DW
└── reportes/               # Reportes generados por perfilado.py y controles.py
```

---

## Cómo Reproducir desde Cero (en la EC2)

```bash
# 1. Configurar entorno Python y variables de conexión
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # completar credenciales reales de RDS y bucket S3

# 2. Descargar dataset desde S3 y poblar el schema sucio (una sola vez)
set -a && source .env && set +a   # exporta las variables PG* para psql y los scripts
./scripts/cargar_dataset.sh

# 3. Crear los schemas limpio, dw y auditoria (una sola vez)
psql -f sql/00_schemas.sql
psql -f sql/transaccional/ddl_limpio.sql

# 4. Perfilar, limpiar, validar y construir el DW
python src/perfilado.py           # -> reportes/perfilado.md
python src/run_limpieza.py
python src/controles.py
python src/build_dw.py

# 5. Levantar Metabase en http://IP_PUBLICA_EC2:3000
docker compose up -d
```
