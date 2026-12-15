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

- **Preguntas de negocio a responder (Etapa 1):**
  1. *Ventas:* ¿Cómo evoluciona el negocio en términos reales (descontando inflación), qué ticket promedio (*drop size*) tiene cada pedido y qué proporción de lo despachado vuelve por rechazos?
  2. *Productos:* ¿Qué familias, marcas y proveedores sostienen la facturación y el volumen físico, cómo varía la estacionalidad por categoría y cuántos renglones promedio lleva cada pedido (*lines per call*)?
  3. *Clientes:* ¿Crece o se achica la cartera compradora, cuántos clientes nuevos ingresan, cuántos se pierden tras 3 meses sin compra y qué concentración Pareto presenta la facturación?
  4. *Vendedores:* ¿Quién genera la venta atribuida, qué efectividad de conversión tienen las visitas en calle (*hit rate*), qué cobertura logra cada vendedor sobre su cartera asignada y cuánto pesa la venta fuera de visita?
- **Dimensiones conformadas (estrella pura, sin copo de nieve):**
  - `dim_fecha` (`2024-01-01` a `2025-12-31`, 731 días): incorpora el índice IPC mensual del INDEC (`dw.ipc`) y `factor_a_dic2025` para llevar todos los importes a pesos constantes de diciembre de 2025, además de banderas de comparación interanual (`es_comparable_yoy`) y ventana móvil completa (`tiene_ventana_3m_completa` desde abril 2024).
  - `dim_territorio` (30 zonas → 2 sucursales): unifica en una sola dimensión el filtro global *Sucursal* y el filtro *Zona* en todos los hechos, evitando ambigüedad entre territorio del cliente y territorio habitual del vendedor.
  - `dim_cliente` (4.230 clientes): desnormaliza perfil comercial/fiscal, lista de precios y vendedor habitual, y corrige `fecha_alta` con el **alta efectiva** (`LEAST(fecha_alta, primer pedido, primera visita)`) para contemplar clientes con actividad previa a su fecha administrativa.
  - `dim_producto` (991 filas: 990 productos + comodín `DESCONOCIDO` con `es_comodin = true`): desnormaliza `producto`, `familia_producto`, `marca` y `proveedor`.
  - `dim_vendedor` (33 vendedores): dimensión conformada utilizada en tres roles explícitos según el hecho (vendedor atribuido en ventas/pedidos, vendedor visitante en visitas y vendedor asignado en cartera).
- **Granularidad de las tablas de hechos y separación de procesos:**
  - `fact_ventas_detalle`: 1 fila por renglón (`pedido_detalle`) de pedido `entregado` en `2024–2025`.
  - `fact_pedidos`: 1 fila por cabecera de pedido despachado (`entregado` o `rechazado`), excluyendo `cancelado` y `en_carga`. Pre-agrega renglones y toma las unidades y la venta neta de los pedidos entregados directamente de la suma de `fact_ventas_detalle` para que ambas tablas cierren al centavo y a la milésima de unidad por construcción.
  - `fact_visitas`: 1 fila por visita comercial en calle (incluyendo las visitas sin compra, que no existen en pedidos).
  - `fact_cartera_mensual`: snapshot periódico mensual (`mes_fecha × cliente_id`) generado únicamente a partir del mes de alta efectiva de cada cliente. Evalúa `es_activo_cartera` mes a mes con ventana móvil de 3 meses (`activo` actual o compra/visita en el mes o en los 3 meses previos), permitiendo filtrar un único mes en Metabase sin romper *Clientes perdidos (3m)*, *% de clientes activos* ni *Cobertura de cartera*.
- **Limitaciones del origen documentadas en el modelo:**
  - *Prorrateo de rechazos parciales por renglón:* en la base transaccional (`limpio.rechazo`) los rechazos parciales se registran únicamente como un importe en pesos a nivel cabecera de pedido, sin detalle por producto ni por unidades. Para descontar los rechazos parciales de manera consistente tanto en unidades como en venta real, en `fact_ventas_detalle` se aplica a cada renglón el factor uniforme `1 − importe_rechazado_parcial / importe_despachado` del pedido, bajo el supuesto explícito de que el rechazo parcial se reparte en forma pareja entre los renglones del pedido.
  - *Historial de bajas y reasignaciones de cartera:* `limpio.cliente` conserva el vendedor asignado y el estado `activo` actuales (sin tabla histórica de bajas ni de cambios de cartera), por lo que la actividad histórica de cartera en meses pasados se reconstruye combinando el estado actual con la ventana móvil de 3 meses de compras y visitas.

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

- **PostgreSQL 18 & SQL:** Base transaccional (`sucio` / `limpio`) y Data Warehouse (`dw`).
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

