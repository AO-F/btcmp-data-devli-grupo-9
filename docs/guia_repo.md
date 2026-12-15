# Guía del repositorio

Qué hay en cada carpeta y en cada archivo, para qué sirve, quién lo escribe y cuándo se actualiza. La leen el
equipo y sus agentes de IA **al empezar cada tarea y antes de abrir cada PR**, siempre la versión de `main`:

```bash
git fetch origin && git show origin/main:docs/guia_repo.md
```

## 1. Reglas para que todo quede al día

- **Lo vigente es lo que está en `main`.** Lo que está en una rama es una propuesta hasta que se mergea.
- **Cada cosa se anota en un solo lugar.** Esta guía dice cuál. No se copia la misma información en dos archivos:
  si hace falta en otro lado, se pone un link.
- **La documentación se actualiza en el mismo PR que el cambio.** Un PR que cambia código o datos y no toca los
  documentos que la sección 3 indica está incompleto. La plantilla de PR (`.github/pull_request_template.md`)
  trae esa lista para tildar.
- **El plan es la excepción:** `plan/` se cambia con commits directos a `main` y las ramas nunca lo tocan (ver `AGENTS.md`).
- **Si agregás, movés o borrás un archivo**, se actualiza esta guía en el mismo PR.

## 2. Mapa del repositorio

### Raíz

| Archivo | Qué es | Cuándo se actualiza |
| --- | --- | --- |
| `README.md` | Presentación del TP: integrantes, índice por punto de la consigna, arquitectura, estructura resumida y cómo reproducir todo desde cero. Es lo primero que leen los profes | Cuando cambia lo que muestra: comandos para reproducir, estructura, estado de las fases. Su texto final sale de `docs/resumen_proyecto.md` |
| `AGENTS.md` | Reglas de trabajo para el equipo y sus agentes: fuentes de verdad, flujo de Git, reglas del proyecto, convenciones | Solo si cambia una regla de trabajo, por PR y avisando al equipo |
| `CLAUDE.md` | Una sola línea (`@AGENTS.md`) para que Claude Code cargue `AGENTS.md` | No se toca |
| `.env.example` | Plantilla de las variables de conexión (base y S3), sin valores reales. Se copia a `.env` y se completa | Cuando un script necesita una variable nueva |
| `.gitignore` | Lo que nunca se sube: `.env`, claves, entornos de Python, datos de Metabase, datasets | Cuando aparece un tipo de archivo nuevo que no debe subirse |
| `requirements.txt` | Librerías de Python (pandas, SQLAlchemy, psycopg, python-dotenv, tabulate) | Cuando un script necesita una librería nueva |
| `docker-compose.yml` | Metabase en Docker, puerto 3000. Guarda sus datos en `metabase-data/`, que no se sube | Fase 10, si cambia la configuración de Metabase |

### `plan/` — el plan del proyecto (solo en `main`, commits directos)

| Archivo | Qué es | Cuándo se actualiza |
| --- | --- | --- |
| `plan.md` | El plan completo: arquitectura, alcance en dos etapas, las fases 0 a 12 paso a paso, costos y reparto de tareas | Cuando el equipo acuerda un cambio de alcance, de arquitectura o de cómo se hace una fase |
| `resumen_plan.md` | Resumen ejecutivo del plan, reglas para que los números cierren, metodología de Git y la **bitácora** de cambios al plan | Cada cambio a `plan.md` suma una fila a la bitácora, en el mismo commit |

### `docs/` — documentación del proceso y entregables

| Archivo | Qué es | Cuándo se actualiza |
| --- | --- | --- |
| `resumen_proyecto.md` | **Fuente del README final.** Qué se hizo en cada fase y por qué, en pocas líneas por tema | Al cerrar cada tarea o fase, en su PR |
| `decisiones_limpieza.md` | Registro de la limpieza: cada problema encontrado, su nivel (1 o 2), la decisión y cuántas filas afectó | En cada PR de limpieza; las filas afectadas salen de lo que dan los scripts |
| `informe.md` | El informe del punto 5 de la consigna (5a a 5f), que se entrega | Al cerrar la fase que alimenta cada punto (ver sección 3) |
| `creacion_dataset.md` | Cómo se creó el dataset de Distribudata | Cerrado |
| `guia_repo.md` | Esta guía | Cuando se agrega, mueve o borra un archivo, o cambia dónde se anota algo |
| `img/` | Diagrama de arquitectura (punto 5e) y capturas del dashboard | Fases 10 y 12 |

### `sql/` — base de datos

| Archivo | Qué es | Cuándo se actualiza |
| --- | --- | --- |
| `00_schemas.sql` | Crea los schemas `dw` y `auditoria`, las tablas `auditoria.descartes` y `auditoria.mapa_duplicados`, y (comentado) el rol de solo lectura `metabase_ro`. Se corre una sola vez | Fase 10, para activar el rol. La contraseña se escribe al ejecutarlo, nunca en el archivo |
| `transaccional/ddl_limpio.sql` | El DDL estricto: crea el schema `limpio` con todas las reglas (claves, NOT NULL, UNIQUE, CHECK) y dos vistas. Es el control de calidad de la limpieza | No se aflojan sus reglas para que algo entre |
| `transaccional/ddl_sucio.sql` | El DDL del schema `sucio`: el mismo modelo sin reglas y con fechas y montos en texto. Es copia del que trae el dataset; la carga usa el del zip | No se toca |
| `transaccional/distribudata.dbml` | El diagrama del modelo (DER) para pegar en dbdiagram.io | No se toca |
| `dw/ipc_indec_2024_2025.csv` | IPC mensual del INDEC 2024–2025, para llevar los montos a pesos de diciembre de 2025 | No se toca; lo carga `src/build_dw.py` en `dw.ipc` |
| `dw/propuestas_esquema/02_estrella_optimizada_metabase.dbml` | Diagrama DER del Modelo Estrella elegido (5 dimensiones + 4 hechos) para dbdiagram.io | Si cambia la estructura del schema `dw` |
| `dw/00_ipc.sql` .. `13_fact_cartera_mensual.sql` | Un archivo SQL por tabla del `dw` (`ipc`, `dim_fecha`, `dim_territorio`, `dim_cliente`, `dim_producto`, `dim_vendedor`, `fact_ventas_detalle`, `fact_pedidos`, `fact_visitas`, `fact_cartera_mensual`), con PKs, 17 FKs e índices | Fase 9, si cambia una regla del modelo estrella |
| `dashboard/{ventas,productos,clientes,vendedores}/` | Las 43 consultas SQL parametrizadas para Metabase (con Field Filters `[[AND {{...}}]]`) y el archivo `decisiones.md` de cada pestaña | Fase 10, al ajustar consultas o criterios del dashboard |

### `src/` — Python

| Archivo | Qué es | Cuándo se actualiza |
| --- | --- | --- |
| `db.py` | La única conexión a la base (lee el `.env`), lectura por bloques, escritura con `COPY`, `reiniciar_limpieza()` y `simulacro_transaccional()` (transacción única con `ROLLBACK` para `--dry-run`) | Si cambia cómo se conecta o se escribe |
| `utils.py` | Herramientas de limpieza: montos y fechas en texto (incl. `%d%m%Y`), normalización de texto, filas para `auditoria.descartes` | Cuando la limpieza necesita una herramienta común nueva |
| `perfilado.py` | Ficha de cada columna de `sucio` y control contra las reglas de `limpio`. Escribe `reportes/perfilado.md` | Fase 6 |
| `limpieza/` | Módulos de limpieza de las 47 tablas por bloque: `maestros_comerciales.py`, `productos_compras.py` (y sus 12 submódulos: `familia_producto.py`, `marca.py`, `proveedor.py`, `producto.py`, `precio_producto.py`, `bonificacion.py`, `deposito.py`, `compra.py`, `compra_detalle.py`, `remito_ingreso.py`, `remito_detalle.py`, `pago_proveedor.py`), `logistica.py`, `preventa_pedidos.py` y `financiero.py` | Fase 7 |
| `run_limpieza.py` | Orquestador completo de limpieza (`sucio` → `limpio`): ejecuta los 5 bloques en orden topológico y concilia las 47 tablas (soporta `--dry-run`) | Fase 7 |
| `controles.py` | Controles de calidad y conciliación (`sucio` vs `limpio` + `auditoria`). Escribe `reportes/controles.md` | Fase 8 |
| `build_dw.py` | Orquestador idempotente del Modelo Estrella (`limpio` → `dw`): carga `dw.ipc`, corre `sql/dw/NN_*.sql` en orden, aplica `GRANT` a `metabase_ro` y `ANALYZE`, concilia los hechos y valida las consultas de `sql/dashboard/` (soporta `--dry-run`) | Fase 9 |

### `scripts/` — Bash

| Archivo | Qué es | Cuándo se actualiza |
| --- | --- | --- |
| `cargar_dataset.sh` | Baja el dataset de S3 y lo carga en `sucio`. **Borra y vuelve a crear `sucio`**: no se corre de nuevo salvo para empezar de cero | No se toca |
| `pipeline.sh` | *(Fase 11, etapa 2, todavía no existe)* Limpieza, controles y DW de punta a punta | Fase 11 |

### `reportes/` — salidas de los scripts

| Archivo | Qué es | Cuándo se actualiza |
| --- | --- | --- |
| `perfilado.md` | *(Se genera en la Fase 6)* El informe de `src/perfilado.py` | Cada vez que se vuelve a correr el perfilado, sobre la RDS |
| `controles.md` | *(Se genera en la Fase 8)* El informe de `src/controles.py` | Cada vez que se corren los controles |

Los reportes se generan siempre sobre la RDS y se suben tal cual salen. No se editan a mano.

### `.github/`

| Archivo | Qué es | Cuándo se actualiza |
| --- | --- | --- |
| `pull_request_template.md` | La plantilla que GitHub carga al abrir un PR, con la lista de documentos a revisar | Si cambia la sección 3 de esta guía |

## 3. Qué actualizar según lo que cambiaste

Antes de abrir el PR, recorrer esta tabla. Todo lo que aplique va en el mismo PR (salvo el plan, que va directo a `main`).

| Si en la tarea… | Actualizar |
| --- | --- |
| Cerraste una tarea o una fase del plan | `docs/resumen_proyecto.md`, en la sección de esa fase |
| Creaste o cambiaste algo en AWS | `docs/resumen_proyecto.md`, con los nombres reales de los recursos. Si cambia lo acordado en el plan, `plan/` directo a `main` con su fila en la bitácora |
| Limpiaste una tabla o cambiaste una regla de limpieza | `docs/decisiones_limpieza.md`, con las filas afectadas que dio el script |
| Corriste el perfilado o los controles | `reportes/perfilado.md` o `reportes/controles.md`, generados sobre la RDS |
| Cambiaste comandos o el orden para reproducir algo | `README.md`, sección "Cómo reproducir" |
| Agregaste, moviste o borraste un archivo | `docs/guia_repo.md` (esta guía) y el árbol de "Estructura del repositorio" del `README.md` |
| Necesitaste una variable de entorno nueva | `.env.example`, sin el valor real |
| Necesitaste una librería de Python nueva | `requirements.txt` |
| Armaste o cambiaste el modelo estrella | `docs/informe.md`, punto 5b |
| Armaste o cambiaste el dashboard | `docs/informe.md`, punto 5c, y capturas en `docs/img/` |
| Empezaste a usar una herramienta o servicio nuevo | `docs/informe.md`, punto 5d |
| Cambió la arquitectura | `docs/informe.md`, punto 5e, y el diagrama en `docs/img/` |
| Publicaste Metabase o cambiaron el link o los usuarios | `docs/informe.md`, punto 5f. Las contraseñas van solo en el informe de entrega, nunca en un commit intermedio |
| Cambió el alcance o un acuerdo del equipo | `plan/plan.md` y una fila en la bitácora de `plan/resumen_plan.md`, directo a `main` |
| Cambió una regla de trabajo | `AGENTS.md`, por PR, avisando al equipo |

## 4. Lo que no está en el repo

| Qué | Dónde vive |
| --- | --- |
| El dataset (`distribudata_dataset.zip`) | Bucket S3 `distribudata-dataset-g9-btcmp` |
| Contraseñas, endpoint de la base, claves `.pem` | En el `.env` de cada máquina y en el gestor de contraseñas del equipo |
| Datos de Metabase (preguntas y dashboards) | `metabase-data/` en la EC2; se respalda en el bucket de S3 cada tanto |
| Entorno de Python | `venv/` en cada máquina, se arma con `requirements.txt` |
| El registro privado de errores inyectados | Lo maneja quien coordina. No se pide, no se busca y no se usa para limpiar |
