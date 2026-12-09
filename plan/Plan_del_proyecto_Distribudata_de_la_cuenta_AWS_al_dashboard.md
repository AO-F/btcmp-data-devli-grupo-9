# Plan del proyecto Distribudata: de la cuenta AWS al dashboard

Dec 7, 2026 · @Juan Roman Zacarias

## Resumen

El proyecto lleva el dataset sucio de Distribudata a un dashboard en Metabase publicado en internet, usando solo AWS. Son tres recursos: una base **RDS PostgreSQL** y una **EC2** de trabajo dentro de la misma VPC, más un bucket **S3** donde se guarda el dataset (los datos no se suben a Git). Todo entra en los créditos del plan gratuito si se apagan los recursos cuando no se usan.

La base tiene tres schemas, uno por etapa del dato:

| Schema | Qué contiene | Quién lo escribe |
| --- | --- | --- |
| `sucio` | Datos sucios, tal como vienen (hace de Chess). No se modifica nunca. | `cargar.sh` (una sola vez) |
| `limpio` | Mismo modelo con todas las restricciones (DDL estricto). Si los datos entran, están limpios. | Scripts de limpieza en Python |
| `dw` | Modelo estrella para el análisis: hechos y dimensiones. | Script de construcción del DW |

Metabase corre con Docker Compose dentro de la EC2, lee solamente el schema `dw` y queda publicado en internet para que los profes entren con su propio usuario.

&#91;embedded content: arquitectura · EC2 + RDS en la VPC, tres schemas\]

El equipo trabaja siempre a través de la EC2. La base nunca queda expuesta a internet: lo único público es Metabase.

## Alcance: primero la versión entregable

El trabajo se hace en dos etapas. La **etapa 1** llega lo antes posible a un TP completo y aprobable de punta a punta. La **etapa 2** mejora lo que ya funciona, en orden de impacto, mientras haya tiempo. El alcance queda congelado: no se suma nada que no esté en este plan.

Así se cubre cada punto de la consigna (lo que se evalúa son las primeras 5 páginas):

| Punto de la consigna | Dónde se cumple |
| --- | --- |
| 1. Base transaccional con varias tablas, relación N:N y miles de registros | Fase 4: schema `sucio`, 47 tablas y unos 6 millones de filas; `pedido_detalle` resuelve la N:N entre pedido y producto |
| 2. Base analítica desnormalizada (modelo estrella) | Fase 9: schema `dw` |
| 3. Herramienta de BI con gráficos con criterio | Fase 10: Metabase |
| 4. Solución desplegada en internet, en la nube | Fases 1 a 3 y 10: AWS, con Metabase público |
| 5. Informe (a–f): base, desnormalización, dashboard, herramientas, diagrama, links y credenciales | Fase 12: `docs/informe.md` y README |

**Etapa 1: versión entregable**

1. Fases 0 a 3: cuenta, red, base y EC2.
2. Fase 4: carga del dataset desde S3.
3. Fase 5: repositorio y conexión.
4. Fase 6: perfilado, acotado a lo que necesita la limpieza.
5. Fase 7: limpieza **nivel 1** (lo que rompe el DDL estricto o cambia un KPI).
6. Fase 8: control con el DDL estricto y conciliación de totales.
7. Fase 9: modelo estrella.
8. Fase 10: Metabase publicado, con las pestañas de etapa 1.
9. Fase 12: informe, README y diagrama.

**Etapa 2: mejoras, en este orden**

1. Pestañas de etapa 2 del dashboard (logística, finanzas, stock y compras).
2. Limpieza **nivel 2** (formatos cosméticos).
3. Controles completos y comparación con el registro de errores.
4. Fase 11: pipeline automatizado.

**Fuera de alcance:** análisis de GPS, modelos predictivos, orquestación con servicios de AWS (EventBridge, Glue, Lambda).

## Fase 0: preparar la cuenta

Antes de crear recursos: fijar una región, poner alertas de gasto y dar acceso a cada integrante del equipo.

- [ ] **Elegir una región y usar siempre esa.** Recomendada: **us-east-1 (Norte de Virginia)**, la más barata y con todos los servicios. São Paulo está más cerca pero cuesta más, y para este proyecto la latencia no importa. Los recursos creados en otra región no se ven desde esta, así que todos tienen que mirar la misma.
- [ ] **Revisar los créditos** en Billing and Cost Management → Credits. La cuenta nueva trae USD 100 y hay USD 100 más para ganar haciendo las tareas de la consola ("Explore AWS"); crear la EC2 y la RDS de este plan ya cuenta para dos de ellas.
- [ ] **Crear un presupuesto con alertas**: Billing → Budgets → Create budget → plantilla *Monthly cost budget*, por ejemplo USD 20, con avisos por mail al 50%, 80% y 100%. En el plan gratuito no se cobra, pero el presupuesto avisa a qué ritmo se consumen los créditos.
- [ ] **Crear un usuario IAM por integrante** (no compartir el usuario raíz ni un usuario único): IAM → User groups → crear el grupo `equipo-distribudata` con la política `PowerUserAccess`, y después IAM → Users → un usuario por persona, con acceso a la consola, dentro de ese grupo. Cada uno activa su propio MFA.
- [ ] **Crear un key pair para SSH**: EC2 → Key pairs → Create, tipo ED25519, formato `.pem`. Se descarga una sola vez: guardarlo en un lugar seguro (por ejemplo un gestor de contraseñas compartido) y nunca subirlo al repo.
- [ ] **Anotar los datos del proyecto** en un documento del equipo: región, nombre del key pair, endpoint de la base (cuando exista), IP de la EC2 y usuario/contraseña de la base (en el gestor de contraseñas, no en el documento).

## Fase 1: red y seguridad

Se usa la **VPC por defecto** que ya trae la cuenta: alcanza y no tiene costo. No crear VPC nuevas, NAT Gateways ni VPN: un NAT Gateway solo gasta varios dólares por día.

Lo que sí hay que crear son dos *security groups* (firewalls) en EC2 → Security Groups:

| Security group | Regla de entrada | Para qué |
| --- | --- | --- |
| `sg-ec2-distribudata` | SSH (22) desde la IP pública de cada integrante (opción *My IP*) | Entrar a la EC2 por SSH o con VS Code Remote |
| `sg-ec2-distribudata` | TCP 3000 desde las IPs del equipo mientras se arma; **desde cualquier IP (`0.0.0.0/0`) para la entrega** | Que los profes abran Metabase en el navegador |
| `sg-rds-distribudata` | PostgreSQL (5432) con origen = el security group `sg-ec2-distribudata` | Que solo la EC2 pueda hablar con la base |

- La base **no tiene acceso público**: nadie entra a ella directo desde internet, solo a través de la EC2.
- El puerto 3000 se abre a todo internet recién cuando Metabase tiene usuarios con contraseñas fuertes (generadas, no inventadas). Hay bots que escanean servidores públicos todo el tiempo.
- Si la IP de alguien cambia (pasa con internet hogareño), hay que editar la regla de SSH y volver a poner *My IP*.
- Nunca abrir 22 ni 5432 a `0.0.0.0/0`.

## Fase 2: crear la base RDS

Aurora and RDS → Databases → Create database → \*\*Full configuration\*\* (no la express, que arma Aurora). En el motor elegir \*\*PostgreSQL\*\*, no "Aurora (PostgreSQL Compatible)". Usar RDS PostgreSQL común, **no Aurora**: en el plan gratuito Aurora está limitado a 1 GiB de almacenamiento y el dataset no entra.

| Opción de la consola | Valor |
| --- | --- |
| Creation method | Full configuration (en consolas viejas: Standard create) |
| Engine | PostgreSQL, versión 16.x |
| Templates | Free tier (si aparece) |
| Availability | Single-AZ |
| DB instance identifier | `distribudata-db` |
| Master username | `postgres` (o `admin_distribudata`) |
| Credentials management | Self managed, contraseña larga guardada en el gestor de contraseñas (Secrets Manager cobra aparte) |
| Instance class | `db.t4g.micro` (o `db.t3.micro`) |
| Storage | gp3, 20 GiB, *storage autoscaling* desactivado |
| Compute resource | Don't connect to an EC2 (la regla ya está en el security group) |
| VPC | Default VPC |
| Public access | **No** |
| Security group | `sg-rds-distribudata` (sacar el *default*) |
| Initial database name (en *Additional configuration*) | `distribudata` |
| Backups | Retención 1 día |
| Performance Insights, Enhanced monitoring | Desactivados |

- Tarda entre 5 y 15 minutos. Cuando el estado diga *Available*, copiar el **Endpoint** (pestaña *Connectivity & security*) al documento del equipo.
- La base se llama `distribudata` y adentro van a vivir los tres schemas (`sucio`, `limpio`, `dw`).

## Fase 3: crear la EC2 de trabajo

La EC2 es la máquina del equipo en la nube: desde ahí se carga el dataset, se corren los scripts de Python y se levanta Metabase.

**Crear la instancia** (EC2 → Launch instance):

| Opción | Valor |
| --- | --- |
| Name | `distribudata-trabajo` |
| AMI | Amazon Linux 2023 |
| Instance type | `t3.small` (2 GB de RAM, el mínimo que necesita Metabase) si la consola la marca como elegible para el plan gratuito; si no, `t3.micro` más el *swap* de abajo |
| Key pair | El creado en la Fase 0 |
| Network | Default VPC, *Auto-assign public IP* habilitado |
| Security group | `sg-ec2-distribudata` |
| Storage | 30 GiB gp3 |
| IAM instance profile (en *Advanced details*) | `ec2-distribudata-s3-lectura`: rol para leer el dataset de S3 sin guardar claves en la máquina (se crea en la Fase 4; si la EC2 ya existe, se asigna después con Actions → Security → Modify IAM role) |

**Conectarse:** `ssh -i distribudata.pem ec2-user@IP_PUBLICA`. Para escribir los scripts cómodos, cada integrante puede usar VS Code con la extensión *Remote - SSH* apuntando a esa máquina.

**Instalar las herramientas** (una sola vez):

```bash
sudo dnf update -y
sudo dnf install -y postgresql16 git unzip python3-pip docker
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user   # salir y volver a entrar para que tome efecto

# Docker Compose (plugin): Amazon Linux no lo trae en dnf
sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
docker compose version

# swap de 2 GB: evita que se quede sin memoria con pandas o Metabase
sudo dd if=/dev/zero of=/swapfile bs=1M count=2048
sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile swap swap defaults 0 0' | sudo tee -a /etc/fstab
```

**Probar la conexión a la base:**

```bash
psql "host=ENDPOINT_RDS port=5432 dbname=distribudata user=postgres sslmode=require" -c "select version();"
```

Si devuelve la versión de PostgreSQL, la red está bien. Si se queda colgado, revisar la regla 5432 del `sg-rds-distribudata`.

Cada IP pública consume un poco de crédito por hora mientras la instancia está prendida. Cuando la EC2 se apaga y se vuelve a prender, **la IP cambia**: hay que actualizarla en el documento del equipo.

## Fase 4: cargar el dataset sucio

Se hace una sola vez y deja el schema `sucio` con unos 6 millones de filas.

Los datos no van a Git: los profes lo marcan como mala práctica y sugieren S3. El zip vive en un bucket privado y la EC2 lo baja con un rol de IAM.

1. **Crear el bucket:** S3 → Create bucket → nombre único, por ejemplo `distribudata-dataset-NOMBRE-DEL-EQUIPO`, misma región, *Block all public access* activado. Subir `distribudata_dataset.zip` desde la consola (Upload).
2. **Crear el rol:** IAM → Roles → Create role → *AWS service* → EC2 → política `AmazonS3ReadOnlyAccess` → nombre `ec2-distribudata-s3-lectura`. Asignarlo a la EC2 (Actions → Security → Modify IAM role).
3. **Bajar y cargar desde la EC2** (Amazon Linux ya trae la CLI de AWS):

```bash
aws s3 cp s3://distribudata-dataset-NOMBRE-DEL-EQUIPO/distribudata_dataset.zip ~/
cd ~ && unzip distribudata_dataset.zip && cd distribudata_dataset
export PGPASSWORD='la_contraseña'          # evita que psql la pida en cada archivo
./cargar.sh "host=ENDPOINT_RDS port=5432 dbname=distribudata user=postgres sslmode=require"
```

Estos comandos quedan también en el repo como `scripts/cargar_dataset.sh`, para que cualquiera pueda reproducir la carga.

**Verificar:**

```sql
select count(*) from sucio.pedido;          -- 243.860
select count(*) from sucio.pedido_detalle;  -- 1.521.419
select count(*) from sucio.cliente;         -- 4.318
```

- `cargar.sh` empieza con `DROP SCHEMA sucio CASCADE`: **no volver a correrlo** salvo que se quiera empezar de cero.
- Con la carga hecha conviene sacar un *snapshot* manual de la RDS (Actions → Take snapshot) como respaldo del punto de partida.

## Fase 5: repositorio y conexión

Hay **un solo repo**: el mismo que se entrega en el bootcamp. La limpieza, los controles y el pipeline son parte del recorrido para llegar al modelo analítico, así que van ahí. El repo se clona en la EC2 y en la compu de cada uno. Se ordena por lo que se evalúa: el README responde primero los puntos de la consigna y después cuenta el paso a paso. Por indicación del profe, todo va en el README principal con un nivel de detalle moderado; \`docs/\` guarda solo material de apoyo.

`main` siempre tiene una versión que funciona; cada cambio entra por una rama y un pull request.

```text
tp-final/
├── README.md               # qué es, diagrama, link y credenciales, índice por punto de la consigna
├── docs/
│   ├── informe.md          # el informe del punto 5 (a–f)
│   ├── decisiones_limpieza.md
│   └── img/                # diagrama y capturas del dashboard
├── docker-compose.yml      # Metabase
├── .env.example            # variables sin valores reales
├── .gitignore              # .env, *.pem, venv/, datos descargados
├── requirements.txt        # pandas, sqlalchemy, psycopg[binary], python-dotenv
├── sql/
│   ├── 00_schemas.sql      # schemas limpio, dw y auditoria; rol de solo lectura
│   ├── transaccional/      # DDL del modelo (ddl_limpio.sql) y DBML
│   └── dw/                 # un .sql por dimensión y por hecho
├── src/
│   ├── db.py               # conexión a RDS leyendo .env
│   ├── utils.py            # parsers de fechas y montos, normalización de texto
│   ├── perfilado.py        # informe de calidad de los datos sucios
│   ├── limpieza/           # maestros.py, pedidos.py, financiero.py, operaciones.py
│   ├── run_limpieza.py     # orquesta la limpieza completa, en orden
│   ├── controles.py        # controles de calidad y conciliación
│   └── build_dw.py         # corre los SQL de sql/dw/
├── scripts/
│   ├── cargar_dataset.sh   # baja el zip de S3 y lo carga en RDS
│   └── pipeline.sh         # limpieza + controles + DW (etapa 2)
└── reportes/               # salidas del perfilado y de los controles
```

**Entorno de Python en la EC2:**

```bash
git clone https://github.com/EQUIPO/tp-final.git && cd tp-final
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env && nano .env     # completar los valores reales
```

**`.env`** (nunca se sube al repo):

```text
PGHOST=ENDPOINT_RDS
PGPORT=5432
PGDATABASE=distribudata
PGUSER=postgres
PGPASSWORD=la_contraseña
```

**`src/db.py`**, la única conexión que usan todos los scripts:

```python
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

def engine():
    url = (f"postgresql+psycopg://{os.environ['PGUSER']}:{os.environ['PGPASSWORD']}"
           f"@{os.environ['PGHOST']}:{os.environ['PGPORT']}/{os.environ['PGDATABASE']}")
    return create_engine(url, connect_args={"sslmode": "require"})
```

**Crear los schemas `limpio`, `dw` y `auditoria` sin tocar el sucio.** El `ddl_estricto.sql` del dataset ya crea el schema `limpio` con todas las restricciones, así que se copia al repo tal cual y se corre:

```bash
cp ~/distribudata_dataset/ddl/ddl_estricto.sql sql/transaccional/ddl_limpio.sql
set -a && source .env && set +a      # exporta las variables PG* para psql
psql -f sql/00_schemas.sql           # dw, auditoria y el rol de solo lectura
psql -f sql/transaccional/ddl_limpio.sql
```

## Fase 6: perfilar los datos sucios

Antes de limpiar hay que saber qué está mal. `src/perfilado.py` recorre las 47 tablas de `sucio` y escribe un informe en `reportes/perfilado.md`. Cada problema encontrado se anota después en `docs/decisiones_limpieza.md` con la decisión que se tomó.

Qué tiene que medir, tabla por tabla:

| Chequeo | Cómo |
| --- | --- |
| Filas y nulos por columna | `count(*)` y `count(*) filter (where col is null)` |
| Valores distintos en columnas categóricas | `group by col order by count(*) desc` (estados, motivos, condiciones, unidades de medida) |
| Duplicados por clave natural | Pedido por `numero`; comprobante por tipo + letra + punto de venta + número; cliente por razón social normalizada + dirección; producto por descripción normalizada |
| Huérfanos | Cada columna `_id` contra su tabla padre con `left join ... where padre.id is null` |
| Formatos en columnas de texto | Fechas y montos contra expresiones regulares, contados **por mes** para ver si el formato cambia en algún momento |
| Rangos imposibles | Cantidades y precios ≤ 0, porcentajes fuera de 0–100, coordenadas fuera de la zona, fechas fuera de 2024–2025 |
| Coherencia entre tablas | Cabecera del pedido contra suma del detalle; `cantidad_unidades` contra `cantidad × unidades_por_bulto` |

Ejemplo de chequeo de formato por mes (en SQL, se puede correr desde Python con `pd.read_sql`):

```sql
select substring(fecha_hora from '\d{4}') as anio_aprox,
       case when fecha_hora ~ '^\d{4}-\d{2}-\d{2}' then 'AAAA-MM-DD'
            when fecha_hora ~ '^\d{2}/\d{2}/\d{4}' then 'DD/MM/AAAA'
            else 'otro' end as formato,
       count(*)
from sucio.pedido
group by 1, 2
order by 1, 2;
```

El informe de perfilado sirve también para la presentación final: muestra cuántos problemas había antes de limpiar.

## Fase 7: limpieza con Python

Los scripts leen de `sucio`, corrigen en memoria y escriben en `limpio`. **Nunca modifican `sucio`.** `run_limpieza.py` tiene que poder correrse de nuevo desde cero cuantas veces haga falta: empieza vaciando `limpio` y lo vuelve a llenar.

**Dos niveles de limpieza.** La etapa 1 hace solo el nivel 1; el nivel 2 queda para la etapa 2.

| Nivel | Criterio | Ejemplos |
| --- | --- | --- |
| **1: indispensable (etapa 1)** | Lo que el DDL estricto rechaza o lo que cambia un KPI del dashboard | Convertir fechas y montos de texto; duplicados de clientes, productos, pedidos, comprobantes y cobranzas; registros de prueba; huérfanos; unidades sin normalizar; cantidades, precios y bonificaciones imposibles; variantes de valores en columnas con CHECK (condición de venta, estado, unidad de medida, tipo de comprobante, tipo de movimiento); familias y marcas duplicadas |
| **2: cosmético (etapa 2)** | Lo que no rompe restricciones ni mueve los números | Formatos de CUIT y teléfono, coordenadas, mayúsculas y espacios en nombres y direcciones, encoding de caracteres, variantes de texto en campos que no se grafican |

Si un problema no se sabe en qué nivel va, la pregunta es: ¿cambia algún número del dashboard? Si cambia, es nivel 1.

**El patrón de cada tabla**

1. Leer de `sucio` con `pd.read_sql` (las tablas grandes, por partes).
2. Normalizar: tipos (texto → fecha y número), mayúsculas, espacios, encoding, variantes de un mismo valor.
3. Resolver duplicados y guardar un **mapa** `id_viejo → id_bueno` (por ejemplo `mapa_cliente`).
4. Aplicar los mapas a las claves foráneas de las tablas hijas (los pedidos del cliente duplicado pasan al bueno).
5. Separar lo que no se puede arreglar y guardarlo en `auditoria.descartes` con tabla, id y motivo. No se tira nada sin dejar rastro.
6. Escribir en `limpio` con `COPY`, que es mucho más rápido que `to_sql` para millones de filas.

**Orden de ejecución:** el mismo en que el DDL crea las tablas. Primero los maestros (sucursal, zona, vendedor, chofer, listas, cliente, proveedor, familias, marcas, producto, precios, usuarios), después reparto y carga, visitas y GPS, pedido y su detalle, autorizaciones, descargas, stock y compras, y al final comprobantes, rechazos, devoluciones, liquidaciones, cobranzas e imputaciones. Si una tabla hija se carga antes que su padre, la clave foránea la rechaza.

**`src/utils.py`: los conversores que usan todos**

```python
import re
import numpy as np
import pandas as pd

BASURA = {"", "N/A", "NULL", "-", "S/D"}

def parse_monto(x):
    """'1234.56', '1234,56', '1.234,56', '$ 1234.56' -> float. Lo irrecuperable -> NaN."""
    if x is None:
        return np.nan
    s = str(x).strip().upper().replace("$", "").replace(" ", "")
    if s in BASURA:
        return np.nan
    if "," in s and "." in s:          # formato 1.234,56
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:                     # formato 1234,56
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return np.nan

FORMATOS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y %H:%M", "%d/%m/%Y",
            "%d-%m-%Y %H:%M", "%d-%m-%Y", "%Y/%m/%d %H:%M", "%Y/%m/%d", "%Y%m%d"]

def parse_fecha(serie):
    """Prueba cada formato y se queda con el primero que funciona para cada fila."""
    out = pd.Series(pd.NaT, index=serie.index)
    for f in FORMATOS:
        falta = out.isna()
        out[falta] = pd.to_datetime(serie[falta], format=f, errors="coerce")
    fuera = (out < "2023-01-01") | (out > "2026-12-31")
    out[fuera] = pd.NaT                # años imposibles -> revisar o descartar
    return out

def norm_texto(s):
    return (s.astype("string").str.normalize("NFKC").str.upper()
             .str.replace(r"\s+", " ", regex=True).str.strip())
```

**`COPY` hacia `limpio`** (en `db.py`):

```python
import io, psycopg

def copy_df(df, tabla, conn_str):
    buf = io.StringIO()
    df.to_csv(buf, index=False, header=False, sep="\t", na_rep="\\N")
    buf.seek(0)
    with psycopg.connect(conn_str) as con, con.cursor() as cur:
        cols = ", ".join(df.columns)
        with cur.copy(f"COPY limpio.{tabla} ({cols}) FROM STDIN") as cp:
            cp.write(buf.read())
```

**Tablas grandes** (`pedido_detalle`, `movimiento_stock`, `carga_detalle`, `visita`): leer por rangos de id, por ejemplo de a 200.000 filas (`where id between X and Y`), limpiar ese bloque y escribirlo antes de leer el siguiente. Así el script entra en los 2 GB de la EC2.

**Reglas de decisión** (anotar cada una en `docs/decisiones_limpieza.md`):

- Si un dato se puede **reconstruir** a partir de otro (un vendedor a partir de la zona, un importe a partir del detalle, una unidad a partir del producto), se reconstruye.
- Si un registro es **duplicado**, queda uno solo y todo lo que apuntaba al otro se reasigna.
- Si un registro de prueba o una referencia huérfana no tiene arreglo, va a `auditoria.descartes`.
- Si una regla cambia los totales, se documenta cuánto cambiaron.

## Fase 8: control de calidad

La limpieza está terminada cuando pasa tres controles.

**1. Entra completa en `limpio`.** Las claves foráneas, los CHECK, los UNIQUE y los NOT NULL del DDL estricto son el primer control. Si `COPY` falla, Postgres dice la tabla, la restricción y la fila: se corrige el script y se vuelve a correr `run_limpieza.py`.

**2. Los números cierran.** `src/controles.py` compara sucio contra limpio y guarda el resultado en `reportes/controles.md`:

| Control | Qué se espera |
| --- | --- |
| Filas por tabla: `sucio` − descartes − duplicados = `limpio` | La diferencia se explica completa con `auditoria.descartes` y los mapas de duplicados |
| Venta neta por mes: suma del detalle en `sucio` (convertida) vs `limpio` | Diferencias chicas y cada una explicada (duplicados, outliers, huérfanos) |
| Cabecera del pedido = suma de su detalle | 100% de los pedidos en `limpio` |
| Liquidación: original = rechazos + devoluciones + cuenta corriente + gastos + cobrado − diferencia | Se cumple en todas |
| Formatos | Ninguna fecha o monto quedó nulo por no poder convertirse sin estar en descartes |

**3. Revisión humana.** Mirar a mano una muestra de 20 clientes, 20 pedidos y 10 liquidaciones en `sucio` y en `limpio`, uno al lado del otro.

**Registro de errores (etapa 2, solo para quien coordina):** cuando el equipo dé por terminada la limpieza, comparar `auditoria.descartes` y los mapas de duplicados contra el archivo `errores_detalle.csv.gz`. Por cada código de error se ve si se encontró y cuántas filas. Lo que falte se devuelve como pista, sin mostrar el archivo.

## Fase 9: modelo estrella en `dw`

El modelo operativo (47 tablas) está pensado para registrar operaciones; el dashboard necesita pocas tablas anchas y fáciles de agrupar. `build_dw.py` corre en orden los `.sql` de `sql/dw/`, y cada uno hace `DROP TABLE` + `CREATE TABLE ... AS SELECT ... FROM limpio...`. Se puede reconstruir entero cada vez que cambia la limpieza.

**Dimensiones**

| Tabla | Una fila por | Columnas principales |
| --- | --- | --- |
| `dim_fecha` | Día 2024–2025 | fecha, año, trimestre, mes, nombre del mes, día de la semana, es\_habil, **ipc\_indice** del mes |
| `dim_cliente` | Cliente | código, razón social, localidad, zona, sucursal, condición fiscal y de venta, lista de precios, fecha de alta, activo |
| `dim_producto` | Producto | código, descripción, familia, marca, proveedor, unidades por bulto |
| `dim_vendedor` | Vendedor | código, nombre, zona, sucursal, activo |
| `dim_reparto` | Reparto | fecha, chofer, vehículo, sucursal |

**Hechos**

| Tabla | Una fila por | Medidas |
| --- | --- | --- |
| `fact_ventas` | Línea de pedido | unidades, bruto, bonificación, neto, **neto\_real** (deflactado), unidades y neto rechazados; vendedor atribuido |
| `fact_pedidos` | Pedido | neto, líneas, origen, estado, rechazado sí/no, tenía visita sí/no |
| `fact_visitas` | Visita | resultado, motivo, duración, si terminó en pedido |
| `fact_liquidaciones` | Liquidación | original, rechazos, devoluciones, cuenta corriente, gastos, cobrado, diferencia |
| `fact_cobranzas` | Imputación de cobranza | importe, medio de pago, días entre vencimiento y pago |
| `fact_stock_mensual` | Producto × depósito × mes | stock al cierre, unidades vendidas, compradas, días de stock |
| `fact_autorizaciones` | Autorización (bonificación o crédito) | tipo, motivo, estado, minutos hasta resolverse |

**El IPC entra por la dimensión fecha.** Se carga `extras/ipc_indec_2024_2025.csv` en `dw.ipc` y se lleva todo a pesos de diciembre 2025:

```sql
-- sql/dw/01_dim_fecha.sql
drop table if exists dw.dim_fecha;
create table dw.dim_fecha as
select d::date                                   as fecha,
       extract(year from d)::int                 as anio,
       extract(month from d)::int                as mes,
       to_char(d, 'YYYY-MM')                     as anio_mes,
       extract(isodow from d)::int               as dia_semana,
       i.indice_base_dic2023_100                 as ipc_indice,
       (select indice_base_dic2023_100 from dw.ipc where mes = '2025-12')
         / i.indice_base_dic2023_100             as factor_a_dic2025
from generate_series('2024-01-01'::date, '2025-12-31', '1 day') d
join dw.ipc i on i.mes = to_char(d, 'YYYY-MM');

-- sql/dw/10_fact_ventas.sql (resumido)
create table dw.fact_ventas as
select d.id as linea_id, p.id as pedido_id, p.fecha_hora::date as fecha,
       p.cliente_id, coalesce(p.vendedor_atribuido_id, p.vendedor_id) as vendedor_id,
       d.producto_id, d.cantidad_unidades as unidades, d.subtotal as neto,
       d.subtotal * f.factor_a_dic2025 as neto_real, p.estado
from limpio.pedido_detalle d
join limpio.pedido p   on p.id = d.pedido_id
join dw.dim_fecha f     on f.fecha = p.fecha_hora::date
where p.estado <> 'cancelado';
```

Al final del script: índices sobre las columnas de fecha y de dimensión de cada hecho, y `ANALYZE` del schema.

## Fase 10: Metabase y dashboard

**1. Usuario de solo lectura para Metabase** (en `sql/00_schemas.sql`):

```sql
create role metabase_ro login password 'otra_contraseña_larga';
grant connect on database distribudata to metabase_ro;
grant usage on schema dw to metabase_ro;
grant select on all tables in schema dw to metabase_ro;
alter default privileges in schema dw grant select on tables to metabase_ro;
```

Así Metabase solo ve el modelo estrella y no puede romper nada.

**2. Levantar Metabase con Docker Compose.** `docker-compose.yml` en la raíz del repo:

```yaml
services:
  metabase:
    image: metabase/metabase:latest
    container_name: metabase
    restart: unless-stopped
    ports:
      - "3000:3000"
    environment:
      MB_DB_FILE: /metabase-data/metabase.db
      JAVA_OPTS: "-Xmx1g"
    volumes:
      - ./metabase-data:/metabase-data
```

```bash
docker compose up -d          # levantar
docker compose logs -f        # ver cómo arranca
```

`metabase-data/` va al `.gitignore`: ahí se guardan las preguntas y los dashboards, no es código.

Tarda 2 o 3 minutos en arrancar. Después se abre `http://IP_PUBLICA:3000` desde el navegador. Si se borra la carpeta `metabase-data`, se pierde el trabajo del dashboard: conviene copiarla al bucket de S3 de vez en cuando.

**3. Conectar la base y crear usuarios:** Admin → Databases → Add database → PostgreSQL. Host = endpoint de RDS, puerto 5432, base `distribudata`, usuario `metabase_ro`, SSL activado, y en *Schemas* elegir solo `dw`. En Admin → People, un usuario por integrante y **un usuario para los profes** con permiso de solo ver, con contraseña generada. Esas son las credenciales que van en el informe (punto 5f).

**Publicar:** con los usuarios creados, abrir el puerto 3000 a `0.0.0.0/0` (Fase 1) y probar el link desde un celular con datos móviles, fuera de la red del equipo. Para que el link no cambie, la EC2 tiene que quedar prendida durante la corrección: si se apaga y se prende, la IP pública cambia.

**4. El dashboard.** Una pestaña por área, con filtros comunes de período, sucursal, vendedor y familia. Cada gráfico parte de una pregunta de negocio y el informe explica por qué se eligió esa visualización (punto 5c). Las cuatro primeras pestañas son la etapa 1:

| Pestaña | Etapa | Indicadores |
| --- | --- | --- |
| Ventas | 1 | Venta neta nominal y real por mes, unidades, pedidos, clientes compradores, ticket promedio real, variación mensual e interanual |
| Productos | 1 | Venta y unidades por familia, marca y proveedor; estacionalidad por familia; participación de cada proveedor |
| Clientes | 1 | Activos, nuevos y perdidos por mes; frecuencia de compra; top 20 en pesos reales; clientes que dejaron de comprar |
| Vendedores | 1 | Cobertura (visitados / asignados), conversión (visitas con pedido / visitas), venta válida, pedidos sin visita, duración de visitas |
| Logística | 2 | Tasa de rechazo y motivos, rechazos por camión y zona, kilos y pedidos por reparto, faltantes y sobrantes por chofer |
| Finanzas | 2 | Saldo de cuenta corriente, deuda vencida, días de atraso en cobranzas, autorizaciones de crédito y resultado |
| Stock y compras | 2 | Días de stock por producto, quiebres (rechazos por falta de stock), compras contra recepciones por proveedor |

**Reglas para que los números no mientan:**

- Montos comparados entre meses: siempre en pesos reales (`neto_real`); el nominal solo al lado, como referencia.
- Cantidades: siempre en `unidades`, nunca en bultos mezclados con unidades.
- Vendedor: el atribuido (`coalesce(vendedor_atribuido_id, vendedor_id)`).
- Clientes compradores: `count(distinct cliente_id)`, no cantidad de pedidos.

## Fase 11 (etapa 2): automatizar el pipeline

Con todo funcionando, un solo script corre las etapas en orden y corta si alguna falla. Para la presentación queda muy bien mostrarlo de punta a punta.

```bash
#!/usr/bin/env bash
# pipeline.sh: limpieza + controles + DW, con log
set -euo pipefail
cd ~/tp-final && source venv/bin/activate
mkdir -p logs
LOG=logs/pipeline_$(date +%Y%m%d_%H%M).log
{
  python src/run_limpieza.py
  python src/controles.py
  python src/build_dw.py
} 2>&1 | tee "$LOG"
```

Si se quiere que corra solo, por ejemplo todas las noches, se agrega a `crontab -e` en la EC2: `0 3 * * * /home/ec2-user/tp-final/pipeline.sh`. Solo funciona mientras la EC2 esté prendida. Si quieren profundizar en servicios de AWS, el paso siguiente es disparar el script con EventBridge Scheduler y Systems Manager, pero no hace falta para el bootcamp.

## Fase 12: informe y README

Es lo primero que leen los profes, así que se escribe con el mismo cuidado que el código. Se va completando a medida que avanzan las fases, no al final.

**`docs/informe.md`** sigue el punto 5 de la consigna, en el mismo orden:

| Punto | Qué va |
| --- | --- |
| 5a. La base transaccional | El negocio (distribuidora mayorista del NEA con Chess ERP), las 47 tablas por área, las relaciones N:N y el volumen. **El origen del dataset, contado tal cual:** el modelo sale del relevamiento de una distribuidora real; febrero 2024 son ventas reales de Chess; el resto se simuló con ayuda de IA para tener 24 meses y datos sucios para practicar |
| 5b. Criterios de desnormalización | Las preguntas de negocio, el grano de cada hecho, por qué cada dimensión, el IPC en la dimensión fecha, qué se dejó fuera de los hechos y por qué |
| 5c. Criterios del dashboard | Por cada gráfico, la pregunta que responde y por qué esa visualización; por qué pesos reales y no nominales |
| 5d. Herramientas | PostgreSQL y SQL, Python (pandas, SQLAlchemy), Metabase, Docker Compose, Git y GitHub, AWS (EC2, RDS, S3, IAM, security groups), dbdiagram |
| 5e. Diagrama | La arquitectura: GitHub, S3, EC2, RDS con sus tres schemas, Metabase y los usuarios |
| 5f. Links y credenciales | `http://IP_PUBLICA:3000` y el usuario de solo ver para los profes |

**README:** arriba, en pocas líneas, qué es el proyecto, el diagrama y el link al dashboard con un índice a cada punto de la consigna. Abajo, el paso a paso de cómo se hizo y cómo reproducirlo desde cero (carga, limpieza, controles, modelo estrella, Metabase). Por indicación del profe, el paso a paso va completo en el README, con detalle moderado: qué se hizo y por qué, en pocas líneas por tema. La fuente para escribirlo es \`docs/resumen\_proyecto.md\`, que se va completando a medida que avanzan las fases.

**Capturas:** guardar en `docs/img/` capturas de cada pestaña del dashboard. Si el link deja de andar durante la corrección, el trabajo igual se puede ver.

## Costos y cuidados

La cuenta está en el plan gratuito: no se cobra nada, pero cada recurso prendido gasta créditos, y cuando los créditos se terminan (o pasan 6 meses) la cuenta se cierra. El objetivo es que los USD 100–200 alcancen para todo el proyecto.

**Lo que gasta créditos y cómo cuidarlo:**

| Recurso | Cuándo gasta | Cuidado |
| --- | --- | --- |
| EC2 | Por hora mientras está *Running* | Apagarla (*Stop*) al terminar cada jornada. El disco sigue gastando un poco, pero mucho menos. Durante la corrección queda prendida |
| IP pública de la EC2 | Por hora mientras la EC2 está prendida | No crear Elastic IPs; si se crea una y no se usa, también cobra |
| RDS | Por hora mientras está *Available* | Detenerla (Actions → Stop temporarily) cuando no se usa. **Se vuelve a prender sola a los 7 días**: hay que detenerla otra vez |
| Disco y snapshots de RDS | Por GB por mes | Dejar 20 GB y borrar los snapshots viejos |
| S3 | Por GB guardado por mes | Es muy poco (el zip pesa 80 MB); borrar archivos que no se usen |

**Lo que no hay que crear nunca en este proyecto:** NAT Gateway, Multi-AZ, instancias que no sean micro o small, Aurora, Redshift, Glue, SageMaker, Secrets Manager (con un gestor de contraseñas alcanza) y recursos en otra región.

**Rutina semanal:** revisar Billing → Credits para ver cuánto queda y Cost Explorer para ver qué consumió.

**Al terminar el bootcamp:** exportar los dashboards de Metabase (o sacar capturas), hacer un dump con `pg_dump` del schema `dw` si se quiere guardar, y después borrar la RDS (sin *final snapshot* si no se necesita), la EC2, los snapshots y los security groups.

## Checklist y reparto de tareas

Con un equipo de cuatro se puede trabajar en paralelo desde la Fase 6: mientras unos limpian maestros, otros limpian movimientos y otro diseña el modelo estrella sobre `limpio` a medida que se llena.

| Etapa | Fase | Rol sugerido | Entregable que la da por cerrada |
| --- | --- | --- | --- |
| 1 | 0. Cuenta | Infraestructura | Usuarios IAM con MFA, presupuesto con alertas, key pair guardado |
| 1 | 1–3. Red, RDS y EC2 | Infraestructura | `psql` desde la EC2 conecta a la RDS; Docker Compose instalado |
| 1 | 4. Carga desde S3 | Infraestructura | Bucket y rol creados, conteos de `sucio` correctos, snapshot tomado |
| 1 | 5. Repo | Todos | Repo clonado en la EC2, `.env` funcionando, schemas `limpio`, `dw` y `auditoria` creados |
| 1 | 6. Perfilado | Datos | `reportes/perfilado.md` con los problemas que afectan al nivel 1 |
| 1 | 7. Limpieza nivel 1 | Datos (dos personas: maestros y movimientos) | Todo `limpio` cargado y mapas de duplicados guardados |
| 1 | 8. Control | Datos | Entra completo en el DDL estricto y los totales cierran |
| 1 | 9. Modelo estrella | Analítica | Schema `dw` construido por `build_dw.py` |
| 1 | 10. Dashboard | Analítica + todos | Pestañas de etapa 1 publicadas, usuario de los profes creado, link probado desde afuera |
| 1 | 12. Informe y README | Todos | Puntos 5a a 5f completos, diagrama y capturas |
| 2 | 10. Dashboard | Analítica | Pestañas de logística, finanzas y stock |
| 2 | 7. Limpieza nivel 2 | Datos | Formatos cosméticos normalizados |
| 2 | 8. Control completo | Datos | Comparación contra el registro de errores |
| 2 | 11. Pipeline | Infraestructura | `scripts/pipeline.sh` corre de punta a punta |

- [ ] Etapa 1 completa antes de empezar cualquier cosa de la etapa 2.
- [ ] `docs/decisiones_limpieza.md` completo: cada problema, la decisión y cuántas filas afectó.
- [ ] El README explica cómo reproducir todo desde cero.
- [ ] Link del dashboard probado desde fuera de la red del equipo antes de entregar.
- [ ] Recursos de AWS apagados al terminar cada jornada (salvo durante la corrección).
