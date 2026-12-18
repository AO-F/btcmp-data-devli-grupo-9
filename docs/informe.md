# Informe del TP final: Distribudata

Bootcamp 5.0 Data & Cloud · Grupo 9

Este informe sigue el punto 5 de la consigna (a a f). Al final hay dos apartados más: lo que hicimos por fuera de lo que pedía la consigna y las limitaciones que conocemos. El paso a paso para reproducir todo está en el [README](../README.md).

---

## 5a. La base transaccional

**Distribudata** es una distribuidora mayorista ficticia del NEA, con dos sucursales (Corrientes y Resistencia), que vende consumo masivo a almacenes, kioscos y supermercados. Trabaja con preventa: el vendedor visita al cliente, toma el pedido en el celular y después sale el reparto.

**Origen del dataset.** No quisimos usar una base de ejemplo como Northwind: son chicas, están limpias y no se parecen a un negocio de acá. El modelo sale del relevamiento funcional de una distribuidora real que usa un ERP comercial de distribución. La empresa queda anónima y se reemplazaron los nombres de sucursales, vendedores, usuarios y camiones. Febrero de 2024 son ventas reales de ese ERP; el resto de los 24 meses (enero de 2024 a diciembre de 2025) se simuló con un generador en Python, con ayuda de IA. Los precios siguen la inflación mensual del INDEC y el volumen sigue la estacionalidad de cada categoría. El detalle está en [`creacion_dataset.md`](creacion_dataset.md).

**Ensuciamos los datos a propósito:** duplicados, nulos, fechas y montos escritos como texto, huérfanos, valores imposibles y registros de prueba. La idea era practicar una limpieza como la que hace falta con datos de un ERP de verdad. Los errores inyectados quedaron anotados en un registro privado que el equipo no usó para limpiar: cada problema se encontró mirando los datos.

**Tamaño y estructura.** 47 tablas y unos 6,5 millones de filas, en cuatro áreas:

| Área | Qué guarda | Ejemplos |
| --- | --- | --- |
| Maestros | Quién es quién | `cliente`, `producto`, `vendedor`, `zona`, `proveedor`, `lista_precios` |
| Comercial | La preventa y la venta | `visita`, `registro_gps`, `pedido`, `pedido_detalle`, autorizaciones de crédito y de bonificación |
| Logística y stock | El reparto y el depósito | `reparto`, `carga`, `descarga`, `stock`, `movimiento_stock`, compras y remitos |
| Financiero | La plata | `comprobante`, `cobranza`, `imputacion_cobranza`, `liquidacion`, `rechazo`, `devolucion` |

**Relaciones N:N.** La principal es pedido ↔ producto, que resuelve `pedido_detalle` (un pedido lleva muchos productos y un producto está en muchos pedidos). Hay otras: cobranza ↔ comprobante (`imputacion_cobranza`, porque un pago puede cancelar varias facturas y una factura se puede pagar en partes), carga ↔ producto y compra ↔ producto.

**Tres schemas en la misma base:**

- `sucio`: los datos tal como llegan. No se modifica nunca.
- `limpio`: el mismo modelo, con un DDL estricto (claves primarias y foráneas, `UNIQUE`, `CHECK`, `NOT NULL`). Ese DDL funciona como control de calidad: si una fila entra, cumple las reglas. Nunca aflojamos una restricción para que algo entrara.
- `dw`: el modelo estrella, que se reconstruye entero desde `limpio`.

---

## 5b. Criterios de desnormalización

El modelo transaccional está pensado para registrar operaciones sin repetir datos. Para analizar sirve lo contrario: pocas tablas anchas, fáciles de agrupar y de filtrar. Armamos el `dw` a partir de las preguntas que tenía que contestar el dashboard:

1. **Ventas:** ¿cómo viene el negocio descontando la inflación?, ¿cuánto compra un cliente por pedido?, ¿cuánto de lo que sale vuelve rechazado?
2. **Productos:** ¿qué familias, marcas y proveedores sostienen la venta?, ¿en qué meses se vende cada cosa?
3. **Clientes:** ¿la cartera crece o se achica?, ¿cuántos entran y cuántos se pierden?, ¿cuánto dependemos de los clientes grandes?
4. **Vendedores:** ¿quién vende?, ¿cuántas visitas terminan en pedido?, ¿recorren toda su cartera?

Sobre esas preguntas comparamos tres diseños (uno mínimo, uno pensado para Metabase y una constelación más extensible) y nos quedamos con el segundo. Los tres están en `sql/dw/propuestas_esquema/`.

### Hechos: un grano por pregunta

| Tabla | Una fila es… | Por qué existe |
| --- | --- | --- |
| `fact_ventas_detalle` | un renglón de un pedido entregado | Es la única forma de separar la venta por producto, familia, marca o proveedor |
| `fact_pedidos` | un pedido despachado (entregado o rechazado) | El ticket promedio y la tasa de rechazo se miden por pedido, no por renglón |
| `fact_visitas` | una visita del vendedor | Las visitas sin compra no aparecen en ningún pedido, y sin ellas no se puede medir la efectividad |
| `fact_cartera_mensual` | un cliente en un mes (desde su alta) | Para contar clientes activos, nuevos, perdidos y la cobertura hace falta saber quién estaba en la cartera cada mes, haya comprado o no |

Las dos primeras cuadran por construcción: la venta y las unidades de `fact_pedidos` salen de sumar sus renglones de `fact_ventas_detalle`. Por eso Ventas, Productos, Clientes y Vendedores dan el mismo total ($ 34.769 millones en pesos de diciembre de 2025).

### Dimensiones

| Dimensión | Filas | Qué decidimos |
| --- | --- | --- |
| `dim_fecha` | 731 días (2024 y 2025) | Lleva el IPC mensual del INDEC y el factor para pasar cualquier monto a pesos de diciembre de 2025. Con eso cada hecho guarda el monto nominal y el real, y el dashboard compara meses sin que la inflación lo distorsione |
| `dim_territorio` | 30 zonas en 2 sucursales | Zona y sucursal en una sola tabla. El territorio es siempre el del cliente, así no hay dos sucursales posibles para el mismo pedido |
| `dim_cliente` | 4.230 clientes | Perfil comercial y fiscal, lista de precios y vendedor asignado. La fecha de alta es la "efectiva": la más temprana entre el alta administrativa, el primer pedido y la primera visita, porque había clientes que compraban antes de su fecha de alta |
| `dim_producto` | 991 productos | Producto, familia, marca y proveedor en una sola tabla (estrella, no copo de nieve). Incluye el comodín `DESCONOCIDO` para los renglones cuyo producto no existía |
| `dim_vendedor` | 33 vendedores | Una sola dimensión que cumple tres roles: el vendedor atribuido en la venta, el que visitó en las visitas y el asignado en la cartera |

### Qué quedó afuera y por qué

Logística, cobranzas, stock y compras no entraron en el `dw` de la etapa 1. Están limpios en `limpio`, pero el plan los deja para la etapa 2, y preferimos terminar bien cuatro pestañas antes que dejar siete a medias. Tampoco pusimos en los hechos datos que no se analizan (direcciones, teléfonos, CUIT, coordenadas GPS punto por punto).

---

## 5c. Criterios del dashboard

El dashboard está en Metabase y se llama **Distribudata: tablero comercial**. Tiene cuatro pestañas, una por área, y todas se leen igual de arriba hacia abajo: primero la respuesta (tres o cuatro números grandes), después cómo se movió mes a mes y abajo el detalle para quien quiera investigar.

**Por qué pesos reales.** Entre enero de 2024 y diciembre de 2025 los precios más que se duplicaron. En pesos nominales cualquier serie "crece", aunque se venda lo mismo o menos. Por eso todo monto que se compara entre meses está en pesos de diciembre de 2025, y el nominal aparece una sola vez, al lado de la venta real, para que se vea la diferencia.

**Otras reglas que aplicamos en todas las pestañas:**

- **Venta:** pedidos entregados menos lo que el cliente rechazó parcialmente en la entrega. Los pedidos rechazados enteros y los cancelados no suman.
- **Cantidades:** siempre en unidades, nunca mezclando bultos con unidades sueltas.
- **Venta por vendedor:** se le adjudica al vendedor atribuido del pedido. Las visitas, en cambio, cuentan para el vendedor que visitó.
- **Clientes compradores:** son clientes distintos, no cantidad de pedidos.

**Filtros.** Período y Sucursal son globales: están arriba y valen para las cuatro pestañas, porque son las dos preguntas que se hace cualquiera (cuándo y dónde). Cada pestaña suma sus propios filtros en el encabezado. Un filtro se conecta a un gráfico solo si la pregunta del gráfico sigue teniendo sentido con el filtro puesto. Por ejemplo, filtrar por un proveedor haría que su participación diera siempre 100 %, así que ese gráfico no toma el filtro de proveedor.

### Ventas: ¿cómo viene el negocio?

Filtros propios: condición de venta y origen del pedido.

| Gráfico | Pregunta | Visualización y por qué |
| --- | --- | --- |
| Venta neta real, pedidos, ticket promedio, tasa de rechazo | ¿Cuánto vendimos, cuántas veces y de qué tamaño? ¿Cuánto volvió? | Números grandes: son la respuesta, se leen de un vistazo |
| Variación contra el mes anterior y contra el mismo mes del año anterior | ¿Vamos mejor o peor? | Números grandes en porcentaje. La interanual no toma el filtro de período: si se filtra solo 2025, no queda 2024 para comparar |
| Venta real y nominal por mes | ¿Cuánto creció de verdad? | Dos líneas: la distancia entre las dos es la inflación |
| Pedidos, ticket promedio, tasa de rechazo y unidades por mes | ¿Qué explica el cambio en la venta? | Una línea por indicador: lo que importa es la tendencia |
| Venta por sucursal | ¿Dónde se vende más? | Barras: son dos categorías para comparar |
| Venta por condición de venta y por origen | ¿Cómo se vende y por qué canal entra el pedido? | Barras apiladas por mes: muestran el total y la composición a la vez. Son dos gráficos porque uno apilado admite una sola serie |

### Productos: ¿qué se vende y de quién?

Filtros propios: familia, marca y proveedor.

| Gráfico | Pregunta | Visualización y por qué |
| --- | --- | --- |
| Venta real, variación contra el período anterior, productos distintos | ¿Cuánto vendió lo que filtré y si crece? ¿Cuánto del surtido sale? | Números grandes. Sin un período elegido, la variación compara los últimos 12 meses contra los 12 anteriores |
| Renglones por pedido | ¿Cuántos productos distintos lleva cada pedido? | Línea mensual. Sirve de diagnóstico: explica por qué cambia el ticket |
| Estacionalidad por familia | ¿En qué meses se vende cada familia? | Tabla con color sobre el índice estacional (1 = mes promedio): verde, por encima; rojo, por debajo |
| Venta por familia, por marca y por proveedor | ¿Quién sostiene la venta? | Barras horizontales ordenadas: los nombres son largos y se leen mejor de costado |
| Participación por proveedor | ¿Cuánto dependemos de cada proveedor? | Barras horizontales en porcentaje |
| Top 20 por venta real y por unidades | ¿Cuáles son los productos que más salen? | Tablas: hace falta leer código, nombre, familia y marca |

### Clientes: ¿ganamos o perdemos clientes?

Filtro propio: zona.

| Gráfico | Pregunta | Visualización y por qué |
| --- | --- | --- |
| Clientes compradores, % de clientes activos | ¿Cuántos clientes compran de verdad y qué parte de la cartera es? | Números grandes con la variación contra el mes anterior |
| Venta del 20 % de clientes que más compran | ¿Cuánto dependemos de los grandes? | Número grande |
| Compradores y % de activos por mes | ¿La cartera crece o se achica? | Líneas mensuales |
| Clientes nuevos y clientes perdidos | ¿Cuántos entran y cuántos se van? | Barras mensuales; las de perdidos van hacia abajo para que se lean como bajas |
| Frecuencia de compra | ¿Cada cuánto compra un cliente? | Línea mensual (pedidos por cliente comprador) |
| Concentración de la venta | ¿Cómo se reparte la venta entre los clientes? | Curva de Pareto acumulada: en el eje horizontal el % de clientes, en el vertical el % de la venta |
| Top 20 clientes | ¿Quiénes son los que más compran? | Tabla |
| Clientes compradores por zona | ¿Dónde está la cartera? | Barras horizontales; no toma el filtro de zona porque ya separa por zona |

Un cliente está **activo** en un mes si ya estaba dado de alta y está activo hoy, o si compró o fue visitado en ese mes o en los tres anteriores. Está **perdido** si compró en alguno de los tres meses anteriores y no en este. Es la misma ventana de tres meses en las dos definiciones, así los dos indicadores no se contradicen.

### Vendedores: ¿cómo trabaja la fuerza de ventas?

Filtros propios: vendedor y zona.

| Gráfico | Pregunta | Visualización y por qué |
| --- | --- | --- |
| Efectividad de visita, cobertura de cartera, pedidos sin visita | ¿Cuántas visitas terminan en pedido? ¿Se visita a toda la cartera? ¿Cuánto entra por fuera de la preventa? | Números grandes en porcentaje |
| Venta real por vendedor | ¿Quién vende? | Barras horizontales ordenadas (ranking). No toma el filtro de vendedor: con uno solo, un ranking no tiene sentido |
| Pedidos y ticket por vendedor | ¿Un vendedor vende mucho porque hace muchos pedidos o porque cada pedido es grande? | Dispersión: un punto por vendedor, pedidos en el eje horizontal, ticket en el vertical y la venta como tamaño del punto. Es la única forma de ver las tres cosas juntas |
| Efectividad y cobertura por vendedor | ¿Quién convierte y quién recorre su cartera? | Barras; la cobertura ordenada de menor a mayor, para que los casos a revisar queden primeros |
| Visitas por día y duración promedio de visita | ¿Cómo es el recorrido? | Barras por vendedor |
| Pedidos sin visita por mes y origen | ¿Por dónde entran los pedidos que no pasan por el vendedor? | Barras apiladas por mes |
| Motivos de no compra | ¿Por qué no compran? | Barras horizontales ordenadas |

La cobertura cuenta a los clientes visitados por **su propio** vendedor asignado; si contara cualquier visita, las suplencias podrían llevarla por encima del 100 %. Cobertura y dispersión no incluyen a los dos "vendedores" que no hacen preventa (venta en mostrador y residentes): tienen clientes asignados que nunca se visitan y aparecían con 0 %.

**Algunos números del dashboard, con todos los filtros vacíos:** 225.362 pedidos entregados, ticket promedio de $ 154.294, tasa de rechazo del 6,8 % en plata, efectividad de visita del 51,8 % y cobertura de cartera del 94,7 %. En diciembre de 2025 la venta real creció 10,9 % contra noviembre y 22,8 % contra diciembre de 2024, y el 20 % de clientes que más compran hace el 73,2 % de la venta.

---

## 5d. Herramientas, servicios y lenguajes

| Herramienta | Para qué la usamos |
| --- | --- |
| PostgreSQL 18 y SQL | La base transaccional (`sucio` y `limpio`), el `dw` y las 44 consultas del dashboard |
| Python (pandas, SQLAlchemy, psycopg) | Perfilado, limpieza por bloques (la EC2 tiene 2 GB de RAM), controles de calidad y construcción del `dw` |
| Metabase en Docker Compose | El dashboard, publicado en internet |
| AWS: S3 | Guardar el dataset (los datos no van a Git) |
| AWS: RDS | La base PostgreSQL, sin acceso público |
| AWS: EC2 | La máquina de trabajo: carga, scripts de Python y Metabase |
| AWS: IAM y security groups | Un usuario por integrante; solo la EC2 llega a la base y solo el puerto de Metabase está abierto a internet |
| Git y GitHub | Ramas, pull requests y revisión antes de mergear a `main` |
| dbdiagram | Los diagramas del modelo transaccional y del modelo estrella |

---

## 5e. Diagrama de arquitectura

```mermaid
flowchart LR
    GH[GitHub<br/>código, SQL y docs] -->|git clone| EC2
    S3[(S3<br/>dataset sucio)] -->|cargar_dataset.sh| EC2
    subgraph AWS
        EC2[EC2 Amazon Linux 2023<br/>Python + Docker]
        subgraph RDS[RDS PostgreSQL 18]
            SUC[(sucio)] -->|limpieza en Python| LIM[(limpio)]
            LIM -->|build_dw.py| DW[(dw<br/>modelo estrella)]
        end
        MB[Metabase<br/>en Docker, puerto 3000]
        EC2 -->|scripts| SUC
        DW -->|usuario metabase_ro<br/>solo lectura| MB
    end
    MB -->|navegador| U[Equipo y profes]
```

La base no tiene acceso público: solo la EC2 llega a ella. Lo único que se ve desde internet es Metabase, que entra a la base con un usuario de solo lectura (`metabase_ro`) y solo ve el schema `dw`.

*(Completar: agregar en `docs/img/` la versión en imagen del diagrama y las capturas de las cuatro pestañas)*

---

## 5f. Links y credenciales

- **Dashboard:** <http://ec2-3-141-30-199.us-east-2.compute.amazonaws.com:3000>. Si la EC2 se apaga y se vuelve a prender, la dirección cambia: durante la corrección queda prendida.
- **Usuario para los profes:** *(Completar)*. Tiene permiso solo para ver: no puede escribir consultas ni modificar el dashboard.
- **Contraseña:** *(Completar)*. No se sube al repositorio.

---

## Lo que hicimos además de la consigna

- **Limpieza auditable.** Ninguna fila se borra sin dejar rastro: cada descarte queda en `auditoria.descartes` (tabla, id y motivo) y cada duplicado unificado, en `auditoria.mapa_duplicados`. Un control final verifica, tabla por tabla, que `sucio − descartes − duplicados = limpio`. Las 47 tablas cierran con diferencia cero.
- **Perfilado automático.** Un script saca una ficha de cada columna de las 47 tablas (nulos, valores distintos, formatos de texto) y la compara contra las reglas de `limpio`. De ahí salió la lista de problemas para limpiar. Está en `reportes/perfilado.md`.
- **Controles de calidad.** `src/controles.py` verifica invariantes de negocio. Por ejemplo, que ningún pedido tenga renglones por más plata que su cabecera, que las liquidaciones cierren y que ninguna factura quede imputada de más. El resultado (aprobado) está en `reportes/controles.md`.
- **Un bug de zona horaria.** Las fechas del dataset vienen sin zona y son hora argentina, pero la RDS trabaja en UTC. La primera carga las dejó corridas tres horas; lo detectamos porque aparecían visitas entre las 5 y las 9 de la mañana. Se corrigió fijando la zona de Buenos Aires en la carga y en la conexión.
- **Rechazos parciales prorrateados.** La base registra el rechazo parcial solo como un importe por pedido, sin decir qué producto volvió. Lo repartimos parejo entre los renglones del pedido, en unidades y en plata, para que la venta de Productos cuadre con la de Ventas.
- **Consultas versionadas y probadas.** Las 44 consultas del dashboard están en `sql/dashboard/`, una por archivo, con un encabezado que explica qué pregunta responden y qué filtros llevan. Se prueban con todos los filtros aplicados, como los arma Metabase. Así encontramos que una pestaña entera fallaba apenas alguien usaba un filtro.
- **Revisión del dashboard contra los datos reales.** Probamos cada tarjeta sin filtros, con un año y con una sucursal. Aparecieron cosas que no se ven en el código: la curva de Pareto quedaba cortada porque Metabase muestra hasta 2.000 filas, y un único pedido de 11,5 millones de pesos deformaba el gráfico de dispersión.
- **Formato argentino.** Coma decimal, punto de miles, "$" y "millones" en vez de "ARS" y "B".
- **Forma de trabajo.** El plan vive en `main`, con una bitácora de cada cambio acordado. Todo lo demás pasa por rama y pull request, y solo el líder del equipo aprueba y mergea. Hay una guía archivo por archivo del repo (`docs/guia_repo.md`), una plantilla de pull request y un archivo de reglas (`AGENTS.md`) para que cualquier integrante, o el asistente de IA que use, trabaje con las mismas convenciones.

---

## Limitaciones que conocemos

- **La cartera es la de hoy.** La base guarda el vendedor asignado y el estado actuales de cada cliente, pero no su historia. Para los meses pasados, la cartera se reconstruye con la regla de los tres meses de actividad.
- **El rechazo parcial se reparte parejo** entre los renglones del pedido. Los totales dan bien; el ranking de productos es una aproximación.
- **Datos raros que quedaron a la vista:**
  - Un vendedor registra unas 50 visitas por día, cuando el resto anda entre 20 y 30.
  - Casi todo el catálogo se vende en las dos sucursales y en los dos años, así que "productos distintos vendidos" casi no cambia con los filtros.
  - Hay productos con familia y marca "SIN AGRUPACIÓN".
  - Hay un pedido de 11,5 millones de pesos que es el más alto de la base y podría ser un error de carga.

  No los corregimos porque no tenemos cómo saber cuál es el valor correcto. Preferimos dejarlos visibles y anotados.
