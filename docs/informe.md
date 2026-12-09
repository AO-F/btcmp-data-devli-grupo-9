# Informe Técnico — TP Final Bootcamp Data & Cloud (Grupo 9 · Distribudata)

> Estructura alineada con el **Punto 5 (a–f)** de la consigna del Trabajo Práctico Final.

---

## 5a. Base de datos transaccional

- **Contexto del negocio:** Distribuidora mayorista del NEA (sucursales Corrientes y Resistencia) que opera con un ERP comercial de distribución (Chess ERP), con preventa desde una app móvil y seguimiento de vendedores por GPS.
- **Estructura del modelo:** 47 tablas agrupadas en 4 dominios (*Maestros*, *Comercial*, *Logística y Stock*, *Financiero y Administrativo*).
- **Relaciones N:N destacadas:** `pedido_detalle` (`pedido` ↔ `producto`), `stock` (`producto` ↔ `deposito`), `imputacion_cobranza` (`cobranza` ↔ `comprobante`), `precio_producto`, `carga_detalle`, `descarga_detalle`, `compra_detalle`, `remito_detalle`.
- **Volumen y origen del dataset:** ~6 millones de registros totales (2024–2025). *(Completar detalle del origen real de feb-2024 + simulación de 24 meses con suciedad controlada).*

---

## 5b. Criterios de desnormalización (Modelo Estrella en `dw`)

- **Preguntas de negocio a responder:** *(Completar)*
- **Granularidad de las tablas de hechos:**
  - `fact_ventas`: 1 fila por línea de pedido (`pedido_detalle`).
  - `fact_pedidos`: 1 fila por cabecera de pedido.
  - `fact_visitas`: 1 fila por visita comercial.
  - `fact_liquidaciones`: 1 fila por liquidación de reparto.
- **Dimensiones desnormalizadas:** `dim_fecha` (incluye índice IPC INDEC para deflactar a pesos reales de diciembre 2025), `dim_cliente`, `dim_producto`, `dim_vendedor`, `dim_reparto`.
- **Qué métricas se excluyeron o separaron por granularidad y por qué:** *(Completar)*

---

## 5c. Criterios de creación del dashboard (Metabase)

- **Reglas analíticas:** comparación intermensual en **pesos reales (`neto_real`)**, cantidades en **`unidades` normalizadas**, vendedor atribuido (`COALESCE(vendedor_atribuido_id, vendedor_id)`) y clientes compradores con `COUNT(DISTINCT cliente_id)`.
- **Pestañas y justificación de cada visualización (Pregunta → Gráfico):**
  1. **Ventas:** *(Completar)*
  2. **Productos:** *(Completar)*
  3. **Clientes:** *(Completar)*
  4. **Vendedores:** *(Completar)*
  5. *(Etapa 2: Logística / Finanzas / Stock y compras)*

---

## 5d. Herramientas, servicios y lenguajes utilizados

- **PostgreSQL 16 & SQL:** Base transaccional (`sucio` / `limpio`) y Data Warehouse (`dw`).
- **Python (`pandas`, `SQLAlchemy`, `psycopg`):** Perfilado, limpieza por bloques, auditoría de descartes y controles de conciliación.
- **Metabase (en Docker Compose):** Visualización y dashboards interactivos.
- **AWS (RDS, EC2, S3, IAM, VPC Security Groups):** Infraestructura cloud y almacenamiento seguro del dataset.
- **Git & GitHub / dbdiagram.io:** Control de versiones por ramas/PRs y modelado DER.

---

## 5e. Diagrama de arquitectura

*(Insertar diagrama desde `docs/img/`)*

---

## 5f. Links y credenciales de acceso

- **URL pública de Metabase:** `http://<IP_PUBLICA_EC2>:3000`
- **Usuario docente (solo lectura):** *(Completar antes de la entrega)*
- **Contraseña:** *(Completar antes de la entrega)*

