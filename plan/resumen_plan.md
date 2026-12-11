# Resumen Ejecutivo y Bitácora del Plan — Proyecto Distribudata (Grupo 9)

> **Documento vivo del equipo:** Cualquier cambio de alcance, arquitectura, convenciones o reparto de tareas se registra acá en la rama del plan para que todo el equipo esté sincronizado antes de arrancar cada jornada.
> **Plan completo de referencia:** [plan.md](plan.md)

---

## 1. Arquitectura Acordada (100% AWS)

- **Región única:** `us-east-1` (Norte de Virginia).
- **AWS S3 (`distribudata-dataset-g9-btcmp`):** Bucket privado donde vive `distribudata_dataset.zip` (y respaldos). **Los datos nunca se suben a Git.**
- **AWS RDS PostgreSQL 18 (`distribudata-db`):** Instancia `db.t4g.micro` / `db.t3.micro`, 20 GiB `gp3`, Single-AZ, **sin acceso público** (`sg-rds-distribudata` solo acepta tráfico `5432` desde `sg-ec2-distribudata`). Base `distribudata` con **3 schemas**:
  1. `sucio`: ~6 millones de filas en 47 tablas cargadas una sola vez con `cargar.sh`. **Inmutable.**
  2. `limpio`: mismo modelo con `ddl_estricto.sql` (`PK`, `FK`, `UNIQUE`, `CHECK`, `NOT NULL`). Escrito por los scripts Python de `src/limpieza/`.
  3. `dw`: Modelo Estrella (5 dimensiones + tablas de hechos, con IPC INDEC en `dim_fecha` para deflactar a pesos reales de dic-2025).
- **AWS EC2 (`distribudata-trabajo`):** Amazon Linux 2023, `t3.small` (2 GB RAM + 2 GB swap), 30 GiB `gp3`, con rol IAM `ec2-distribudata-s3-lectura`. Corre los scripts de Python y **Metabase en Docker Compose** (puerto `3000`, conectado con rol `metabase_ro` únicamente al schema `dw`).

---

## 2. Estrategia en 2 Etapas (Alcance Congelado)

### Etapa 1 — Versión Entregable de Punta a Punta (Prioridad Absoluta)
1. **Fases 0–4:** Cuenta AWS, Security Groups, RDS, EC2, carga de `sucio` desde S3 y snapshot inicial.
2. **Fase 5:** Estructura base del repositorio, `.env` y creación de schemas `limpio`, `dw` y `auditoria`.
3. **Fase 6–8:** Perfilado acotado + **Limpieza Nivel 1** (todo lo que rechaza el DDL estricto o altera un KPI) + conciliación de totales y descartes en `auditoria.descartes`.
4. **Fase 9:** Modelo Estrella en `dw` (`dim_fecha` con IPC, `dim_cliente`, `dim_producto`, `dim_vendedor`, `dim_reparto` + hechos principales).
5. **Fase 10:** Metabase publicado con las **4 pestañas de Etapa 1** (*Ventas*, *Productos*, *Clientes*, *Vendedores*), filtros comunes y usuario de solo lectura para los profesores.
6. **Fase 12:** `docs/informe.md` (puntos 5a–5f), `README.md`, diagrama y capturas de respaldo en `docs/img/`.

### Etapa 2 — Mejoras Incrementales (Solo con Etapa 1 cerrada)
1. Pestañas adicionales en Metabase (*Logística*, *Finanzas*, *Stock y compras*).
2. **Limpieza Nivel 2** (formatos cosméticos que no alteran KPIs).
3. Controles ampliados contra registro de errores.
4. Automatización con `scripts/pipeline.sh`.

---

## 3. Reglas de Oro para que los Números Cierren

- **Montos entre meses:** comparar siempre en **pesos reales (`neto_real` a dic-2025)** usando el IPC en `dim_fecha`.
- **Cantidades físicas:** sumar siempre **`unidades` (`cantidad_unidades` normalizada)**, nunca mezclar bultos con unidades sueltas.
- **Atribución de vendedor:** usar `COALESCE(vendedor_atribuido_id, vendedor_id)`.
- **Clientes compradores:** usar `COUNT(DISTINCT cliente_id)`, nunca cantidad de pedidos.
- **Cuidado de créditos AWS:** apagar (*Stop*) la EC2 y detener temporalmente la RDS al cerrar cada jornada de trabajo (salvo durante el período de corrección docente).

---

## 4. Metodología de Trabajo en Git

- **`main`:** siempre estable y funcionando. **Solo el líder del equipo (Fernando Arce Obregon) aprueba y hace merge de los Pull Requests hacia `main`.**
- **Plan (`plan/`):** vive solo en `main`. Es lo único que se commitea directo a `main`, sin PR, y cada commit toca solo archivos de `plan/`. Las ramas de trabajo nunca lo modifican y lo leen desde `origin/main` (ver `AGENTS.md`). La rama `plan` queda en desuso.
- **Ramas de trabajo (`feature/...`):** cada integrante trabaja su tarea en su propia rama creada desde `main` (ej. `feature/limpieza-maestros`, `feature/limpieza-movimientos`, `feature/modelo-dw`, `feature/dashboard-docs`) y abre PR hacia `main`.

---

## 5. Bitácora de Modificaciones al Plan

| Fecha | Autor | Cambio acordado | Impacto |
| :--- | :--- | :--- | :--- |
| 2026-12-09 | Equipo Grupo 9 | Adopción del Plan Distribudata (`sucio` → `limpio` → `dw` en AWS S3 + RDS + EC2 + Metabase) y estructura oficial del repositorio. | Inicio de Etapa 1 |
| 2026-12-09 | Equipo Grupo 9 | El plan vive solo en `main` y se actualiza con commits directos; se renombra a `plan/plan.md`. Las ramas de trabajo no tocan `plan/`. | Se deja de usar la rama `plan` |
| 2026-12-11 | Equipo Grupo 9 | La RDS quedó creada con PostgreSQL 18: el plan pasa de 16 a 18 y la EC2 instala el cliente `postgresql18`. El dataset es compatible (probado en 16). | Instalar `postgresql18` en la EC2 |
