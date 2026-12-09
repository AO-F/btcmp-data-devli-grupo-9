# Cómo trabajar en este repo (para el equipo y sus agentes de IA)

Este archivo es la guía de trabajo para cualquier integrante del Grupo 9 y para los agentes de IA que usen
(Claude, Copilot, Cursor, etc.). `CLAUDE.md` lo importa. Si una instrucción de acá choca con un pedido
puntual de un integrante, se pregunta antes de actuar.

## 1. El proyecto en dos líneas

TP final del Bootcamp 5.0 Data & Cloud: llevar la base transaccional sucia de **Distribudata** (distribuidora
mayorista ficticia del NEA, 47 tablas, ~6,5 M filas, 2024–2025) a un modelo estrella y un dashboard en Metabase,
todo desplegado en AWS. Lo que se evalúa son los puntos 1 a 5 de la consigna; el índice está en el `README.md`.

## 2. Dónde está la verdad

| Qué | Dónde | Cómo se actualiza |
| --- | --- | --- |
| Plan completo (fases, arquitectura, alcance) | `plan/plan.md` **en `main`** | Commit directo a `main` |
| Acuerdos y cambios del plan | `plan/resumen_plan.md` (bitácora) **en `main`** | Commit directo a `main` |
| Qué se hizo y por qué (fuente del README) | `docs/resumen_proyecto.md` | En el PR de cada tarea |
| Decisiones de limpieza | `docs/decisiones_limpieza.md` | En el PR de limpieza |
| Cómo se creó el dataset | `docs/creacion_dataset.md` | Ya cerrado |
| Informe de la consigna (5a–5f) | `docs/informe.md` | Al cerrar cada fase |

**Leer el plan siempre desde `main`, aunque se esté trabajando en otra rama.** La copia del plan dentro de una
rama de trabajo puede estar vieja; la de `origin/main` no:

```bash
git fetch origin
git show origin/main:plan/plan.md          # el plan vigente
git show origin/main:plan/resumen_plan.md  # los últimos acuerdos
```

Un agente que necesite el plan para decidir algo usa esos comandos, no el archivo de su rama.

## 3. Flujo de Git

- **`main` siempre funciona.** Nada se rompe en `main`.
- **Excepción, el plan:** los cambios que tocan **solo** archivos de `plan/` se commitean directo a `main`, con
  mensaje `docs(plan): <qué cambió>` y una línea nueva en la bitácora de `plan/resumen_plan.md`. Un commit del
  plan nunca mezcla otros archivos.
- **Todo lo demás va por rama y pull request:**
  1. Partir de `main` actualizado: `git fetch origin && git switch -c feature/<tema> origin/main`.
     Nombres: `feature/...` (algo nuevo), `fix/...` (arreglo), `docs/...` (documentación), `chore/...` (orden, configuración).
  2. Mantener la rama al día mientras dura: `git fetch origin && git rebase origin/main`. Como el plan solo se toca en
     `plan/` y las ramas no lo tocan, este rebase no genera conflictos por el plan.
  3. Abrir el PR hacia `main`. **Solo Fernando aprueba y mergea.**
- **Las ramas de trabajo nunca modifican `plan/`.** Si una tarea obliga a cambiar el plan, ese cambio se hace aparte,
  directo en `main`, y se avisa al equipo.
- **Commits** en español y con prefijo: `feat`, `fix`, `docs`, `chore`, `refactor`, `test`. Ejemplo:
  `feat(limpieza): normaliza unidades de medida en pedido_detalle`.
- Nunca `push --force` a `main`, ni reescribir historia ya compartida.

## 4. Reglas del proyecto

- **Alcance congelado:** primero la etapa 1 completa (versión entregable de punta a punta), después la etapa 2.
  No se suman tareas que no estén en el plan sin acordarlo y registrarlo en la bitácora.
- **Anonimato:** el proyecto se llama Distribudata. No se nombra en ningún archivo, commit, dashboard ni mensaje a la
  empresa real de la que salió el dataset, ni a sus empleados, ni a las apps de su ERP. Si aparece algo así, se avisa
  y se saca.
- **Datos fuera de Git:** el dataset vive en S3 (`distribudata-dataset-g9-btcmp`) y se carga con
  `scripts/cargar_dataset.sh`. Nunca commitear `.zip`, `.sql.gz`, dumps, CSV de datos ni salidas con datos reales.
- **Secretos fuera de Git:** contraseñas y endpoints solo en `.env` (ignorado). Nunca `.pem`, claves de AWS ni contraseñas en
  código, commits o mensajes.
- **Los tres schemas:**
  - `sucio`: los datos de origen. **No se modifica nunca**; solo se lee.
  - `limpio`: lo escriben los scripts de limpieza. Su DDL estricto (`sql/transaccional/ddl_limpio.sql`) es el control de
    calidad: si los datos entran, están limpios. No se aflojan sus restricciones para que algo entre.
  - `dw`: se reconstruye entero desde `limpio` con `src/build_dw.py`.
- **Todo descarte queda registrado** en `auditoria.descartes` (tabla, id, motivo) y toda deduplicación en
  `auditoria.mapa_duplicados`. No se borra nada sin dejar rastro.
- **Los números no se inventan.** Un agente no escribe en documentos cifras que no salieron de una consulta o un
  script del repo. Si falta un dato, deja `*(Completar)*`.
- **Existe un registro privado de los errores inyectados** que maneja quien coordina. No se pide, no se busca y no se
  usa para limpiar: la limpieza se hace descubriendo los problemas en los datos.

## 5. Qué va en cada carpeta

| Carpeta | Contenido |
| --- | --- |
| `plan/` | Plan y bitácora (solo en `main`, commits directos) |
| `docs/` | Documentación del proceso e informe; `docs/img/` para diagramas y capturas |
| `sql/00_schemas.sql` | Schemas `dw` y `auditoria` y rol `metabase_ro` |
| `sql/transaccional/` | DER (`.dbml`), DDL sucio y DDL limpio |
| `sql/dw/` | Un `.sql` por dimensión y por hecho, con prefijo numérico que indica el orden de ejecución; el CSV del IPC |
| `src/` | Python: conexión (`db.py`), utilidades, perfilado, limpieza, controles y armado del DW |
| `scripts/` | Bash: carga del dataset y pipeline |
| `reportes/` | Salidas generadas por perfilado y controles (en markdown, sin datos sensibles) |

## 6. Convenciones de código

- **Python:** pandas + SQLAlchemy/psycopg. La conexión siempre sale de `src/db.py`, que lee el `.env`. Las escrituras
  masivas a `limpio` van con `COPY`, no con `to_sql`. Las tablas grandes se procesan por bloques (la EC2 tiene 2 GB de RAM).
  Los scripts tienen que poder correrse de nuevo desde cero (idempotentes).
- **SQL:** `snake_case`, palabras clave en minúscula, un objeto por archivo. Los archivos que se ejecutan en orden
  llevan prefijo `NN_`.
- **Idioma:** documentación, comentarios y commits en español.

## 7. AWS

- **Región única:** `us-east-1`. Los recursos llevan el prefijo `distribudata`.
- **La base no tiene acceso público.** Solo la EC2 llega a ella; solo Metabase (puerto 3000) se expone.
- **Al terminar cada jornada** se apagan la EC2 y la RDS (salvo durante la corrección).
- **No crear recursos fuera del plan** (NAT Gateway, Multi-AZ, Aurora, Glue, Redshift, etc.): consumen los créditos.

## 8. Al terminar una tarea

1. Actualizar `docs/resumen_proyecto.md` con qué se hizo y por qué, en pocas líneas.
2. Si es limpieza, completar `docs/decisiones_limpieza.md` con las filas afectadas.
3. Si cambió algo que el README muestra, actualizar el estado en el README.
4. Abrir el PR con una descripción de qué cambia y cómo se probó.
