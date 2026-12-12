# Notas de trabajo: limpieza de maestros comerciales y sistema

Registro personal mientras se analiza y se arma la limpieza. No es un documento oficial: cuando cada decisión
quede cerrada y el script la aplique, va a `docs/decisiones_limpieza.md` con las filas afectadas que dé el script.

## Alcance

Bloque 1, "Maestros comerciales y sistema" (14 tablas):

sucursal, zona, vendedor, chofer, lista_precios, **cliente**, cliente_dia_visita, configuracion_crediticia,
comision, rol, rol_permiso, usuario, medio_pago, motivo_no_compra.

Orden de carga en `limpio` (padres antes que hijos, como en el DDL):

sucursal → zona → vendedor → chofer → lista_precios → cliente → cliente_dia_visita → rol → rol_permiso →
usuario → medio_pago → motivo_no_compra → configuracion_crediticia → comision

## Estado por tabla

| Tabla | Filas en `sucio` | Estado |
| --- | ---: | --- |
| sucursal, zona, vendedor, chofer, lista_precios, rol, rol_permiso, usuario, medio_pago, motivo_no_compra | 2 a 33 cada una | **Verificado:** el perfilado no encontró reglas incumplidas y no hay huérfanos (zona→sucursal, vendedor→zona, cliente→lista_precios, rol_permiso→rol, usuario→rol y comision→vendedor dieron 0). Pasan sin cambios |
| cliente | 4.318 | **En análisis** (ver abajo) |
| cliente_dia_visita | 6.228 | **Verificado:** los clientes copia no tienen días de visita, así que el mapa no genera choques de PK. Falta confirmar que el cliente de prueba (4.233) no tenga filas |
| configuracion_crediticia | 623 | **Verificado:** ninguna configuración está en un cliente copia (ids 4.234 a 4.318), así que el mapa no genera choques de PK. Pasa sin cambios |
| comision | 706 | Perfilado sin problemas. Posible control: `importe_comision ≈ importe_venta_valido × porcentaje / 100` |

## `cliente`: hallazgos

### 1. Clientes duplicados con código + 900.000 (confirmado)

- Hay 85 clientes con código de 7 dígitos, todos al final de la tabla (ids 4.234 a 4.318). El resto tiene 6 dígitos.
- Cada uno es la copia de un cliente existente: **código de la copia = código del original + 900.000**
  (por ejemplo, 400048 → 1300048 y 503083 → 1403083).
- Verificado sobre los 85:
  - Los 85 tienen su original según esa regla.
  - La dirección es igual en los 85.
  - La razón social difiere en 55, pero solo por ruido agregado a la copia: espacio al final, doble espacio
    o un acento falso (`GODOY FERNANDO` → `GODOY FERNÁNDO`, `SILVA VANESA` → `SILVÁ VANESA`).

**Decisión:** se conserva el original (código de 6 dígitos) y la copia se mapea a él en
`auditoria.mapa_duplicados` con `entidad = 'cliente'`. Motivos: el código del original tiene el formato normal,
su texto es más confiable (los acentos falsos están en la copia) y la copia se cargó después (id más alto).

**El mapa lo usan otras tablas del equipo** (pedido, visita, comprobante, cobranza...): hay que avisar cuando esté.

### 2. Pares con igual razón social y dirección que no siguen la regla (revisados)

Sacando las 85 copias, solo quedan 2 pares de clientes de 6 dígitos con la misma razón social y dirección:

| Campo | KIOSCO GARAGE 1.446 | KIOSCO GARAGE 1.529 | GARCÍA GUSTAVO 1.886 | GARCÍA GUSTAVO 1.887 |
| --- | --- | --- | --- | --- |
| Código | 403332 | 403475 | 503079 | 503080 |
| Nombre comercial | DRUGSTORE MI BARRIO | DRUGSTORE KIOSCO HNOS | KIOSCO LA ESPERANZA | KIOSCO DOÑA GUSTAVO |
| CUIT | 23-39736860-2 | (vacío) | (vacío) | (vacío) |
| Teléfono | 4176486 | 379-4393305 | 3794221154 | 3794576296 |
| Coordenadas | -27,4925 / -58,8150 | -27,4948 / -58,8346 | -27,4339 / -58,8263 | -27,4263 / -58,8364 |
| Condición de venta | contado | cuenta_corriente | contado | contado |
| Fecha de alta | 2020-11-05 | 2021-12-06 | 2021-11-20 | 2017-10-27 |
| Pedidos | 5 (feb a jun 2024) | 20 (ene 2024 a jun 2025) | 32 | 17 |

Zona, vendedor y lista de precios son iguales dentro de cada par.

A diferencia de las 85 copias (idénticas salvo ruido en el nombre), acá cambian el nombre comercial, el teléfono,
las coordenadas, la fecha de alta y, en un caso, la condición de venta. Los pedidos del KIOSCO GARAGE se superponen
en el tiempo (los dos compran en 2024).

**Decisión (tomada el 2026-12-12):** no se fusionan. Se tratan como **clientes distintos** que comparten razón
social y dirección (por ejemplo, dos locales o dos cuentas del mismo dueño). Los cuatro pasan a `limpio` tal cual,
sin entrada en `auditoria.mapa_duplicados`.

Motivos:

- Difieren en nombre comercial, teléfono, coordenadas y fecha de alta (y en un par, en la condición de venta).
- Los dos KIOSCO GARAGE compran en paralelo en 2024: no parece una ficha que reemplazó a la otra.
- Fusionar por error mezcla compras de clientes distintos y no se puede deshacer en el dashboard; dejarlos
  separados, si fueran el mismo, solo parte un cliente en dos sin perder datos. Ante la duda, no se fusiona.

Va a `decisiones_limpieza.md` como "revisado, no es duplicado", para que conste que se analizó.

Nota: en `sucio.pedido`, `fecha_hora` es texto con formatos mezclados (`2024-02-09 11:22:00` y `02/12/2025 15:17`),
así que el mínimo y el máximo por texto no son confiables. Es tarea de quien limpia pedidos.

### 3. Otros pendientes de `cliente`

| Problema | Filas (perfilado) | Nivel | Idea |
| --- | ---: | :---: | --- |
| Cliente con `codigo = '0'` (id 4.233) | 1 | 1 | **Confirmado registro de prueba** (ver abajo): va a `auditoria.descartes` |
| `condicion_venta` con variantes (`CONTADO`, `Contado`, `efectivo`, `Cta. Cte.`, `cuenta corriente`, `CTA CTE`) | 127 | 1 | **Decidido** (ver abajo): mapear a `contado` / `cuenta_corriente` |
| `vendedor_id` nulo | 36 | 1 | El plan sugiere reconstruirlo a partir de la zona (en análisis, ver abajo) |
| `zona_id` nulo | 65 | 1 si el dashboard muestra ventas por zona | 64 se pueden reconstruir desde su vendedor (ver abajo) |
| `condicion_fiscal` con 17 variantes | — | 2 | Etapa 2, salvo que se grafique |
| Razón social del original con minúsculas o espacios en los extremos (`acuña nilda`, `[  CAMILA MAIDANA ]`) | — | 2 | Normalizar texto en etapa 2 |
| Encoding roto en direcciones (`SNCHEZ BUSTAMANTE`) | — | 2 | Etapa 2 |
| CUIT y teléfono en varios formatos; latitud 58,86 y longitud 0 | — | 2 | Etapa 2 |

#### Cliente de prueba (id 4.233)

Ficha: código `0`, nombre y apellido `TEST`, razón social de prueba (empieza con `ZZ TEST`), dirección `test`,
coordenadas 0 / 0, sin zona, vendedor ni lista de precios, inactivo, alta 2025-07-01.
Movimientos: **13 pedidos**, 0 visitas, 0 comprobantes.

**Decisión:** se descarta el cliente (`auditoria.descartes`, motivo "registro de prueba"). Sus 13 pedidos también
son de prueba: no tienen cliente válido en `limpio` y la FK los rechazaría. **Avisar a quien limpia pedidos** para que
los descarte (con su detalle) con el mismo motivo.

Al documentar, no copiar la razón social literal: menciona el nombre real del ERP (regla de anonimato de `AGENTS.md`).

#### `condicion_venta` (decidido)

El DDL de `limpio` exige `condicion_venta IN ('contado','cuenta_corriente')`. Valores en `sucio.cliente`
(sin espacios escondidos):

| Valor en `sucio` | Filas | Pasa a |
| --- | ---: | --- |
| contado | 3.569 | `contado` (sin cambio) |
| cuenta_corriente | 622 | `cuenta_corriente` (sin cambio) |
| CONTADO | 44 | `contado` |
| efectivo | 35 | `contado` |
| Contado | 33 | `contado` |
| Cta. Cte. | 8 | `cuenta_corriente` |
| cuenta corriente | 4 | `cuenta_corriente` |
| CTA CTE | 3 | `cuenta_corriente` |

**127 filas cambian** (44 + 35 + 33 + 8 + 4 + 3).

Criterio para `efectivo`: es un medio de pago, no una condición de venta, pero pagar en efectivo en el momento es
vender al contado, así que pasa a `contado`.

Idea: escribir el mapeo como función reutilizable (por ejemplo en `src/utils.py`) para que quien limpia `pedido`
use la misma regla (su `condicion_venta` tiene 125.450 filas fuera del CHECK según el perfilado). Acordarlo con el equipo.

Consulta:

```sql
select '[' || condicion_venta || ']' as valor, count(*)
from sucio.cliente
group by condicion_venta
order by count(*) desc;
```

**Control de coherencia con `configuracion_crediticia` (OK):** los 623 clientes con configuración de crédito son
de cuenta corriente: 608 `cuenta_corriente` + 15 variantes (`Cta. Cte.` 8, `cuenta corriente` 4, `CTA CTE` 3).
Ninguno es de contado. Confirma que esas variantes significan cuenta corriente.

```sql
select c.condicion_venta, count(*)
from sucio.configuracion_crediticia cc
join sucio.cliente c on c.id = cc.cliente_id
group by 1
order by 2 desc;
```

#### Vendedor y zona del cliente (en análisis)

**La regla "vendedor = el de la zona del cliente" es válida:** de 4.282 clientes con vendedor, 4.218 (98,5 %)
tienen el vendedor de su zona. Las 64 diferencias son **todas clientes sin zona** (`zona_id` nulo) que sí tienen
vendedor: no hay ningún cliente con zona y un vendedor de otra zona.

Consecuencia: la relación sirve en los dos sentidos.

- Cliente sin vendedor y con zona → vendedor de esa zona (si la zona tiene un solo vendedor). Pendiente de verificar.
- Cliente sin zona y con vendedor → zona del vendedor. Aplica a 64 clientes.

**Los 36 clientes sin vendedor:**

| ¿Tiene zona? | Vendedores en su zona | Clientes | Qué hacer |
| --- | ---: | ---: | --- |
| No | 0 | 1 | **Confirmado:** es el cliente de prueba (id 4.233, código 0), que se descarta |
| Sí | 1 | 28 | Se completa con el vendedor de la zona, sin ambigüedad |
| Sí | 2 | 1 | Ambiguo: ver abajo |
| Sí | 3 | 6 | Ambiguo: ver abajo |

**Los 7 ambiguos (decidido):** se asigna el vendedor que más pedidos le tomó al cliente en `sucio.pedido`
(la moda de `pedido.vendedor_id`). En los 7 hay un vendedor claramente dominante:

| Cliente | Zona | Vendedor asignado | Pedidos de ese vendedor | Otros |
| ---: | ---: | ---: | ---: | --- |
| 1.186 | 1 | 1 | 60 | 1 del vendedor 18 |
| 1.210 | 1 | 1 | 33 | — |
| 1.246 | 1 | 1 | 51 | 1 del vendedor 18, 1 sin vendedor |
| 1.591 | 5 | 5 | 3 | — |
| 1.954 | 1 | 1 | 95 | 1 del vendedor 18, 1 sin vendedor |
| 2.185 | 1 | 1 | 47 | — |
| 4.256 | 1 | 1 | 17 | — |

El 4.256 es la **copia** del 1.210 (código 1302869 = 402869 + 900.000), y los dos están sin vendedor. Como la copia
se mapea al original, en el script **primero se aplica el mapa de duplicados y después se calcula la moda**: así el
1.210 suma los 33 + 17 pedidos.

Nota para quien limpia pedidos: hay pedidos con `vendedor_id` nulo (el perfilado contó 732 en total).

```sql
select c.id as cliente, c.zona_id, p.vendedor_id, count(*) as pedidos
from sucio.cliente c
join sucio.pedido p on p.cliente_id = c.id
where c.vendedor_id is null
  and (select count(*) from sucio.vendedor v where v.zona_id = c.zona_id) > 1
group by 1, 2, 3
order by 1, 4 desc;
```

```sql
select c.zona_id is not null as tiene_zona,
       (select count(*) from sucio.vendedor v where v.zona_id = c.zona_id) as vendedores_en_zona,
       count(*) as clientes
from sucio.cliente c
where c.vendedor_id is null
group by 1, 2
order by 1, 2;
```

El perfilado contó 65 clientes sin zona: 64 con vendedor (se completa la zona) más el cliente de prueba 4.233,
que es el único sin zona ni vendedor (**confirmado** con
`select id, codigo from sucio.cliente where zona_id is null and vendedor_id is null;`).

**Análisis de nivel 1 de `cliente`: completo.** Todas las decisiones están tomadas; falta escribirlas en el script.

```sql
-- validez de la regla
select count(*) as con_vendedor,
       count(*) filter (where v.zona_id = c.zona_id) as vendedor_de_su_zona
from sucio.cliente c
join sucio.vendedor v on v.id = c.vendedor_id;
-- resultado: 4282 | 4218

-- de qué tipo son las diferencias
select c.zona_id is null as sin_zona, count(*)
from sucio.cliente c
join sucio.vendedor v on v.id = c.vendedor_id
where v.zona_id is distinct from c.zona_id
group by 1;
-- resultado: t | 64
```

### 4. ¿La copia aporta datos? ¿Cuántos pedidos la usan? (confirmado)

Resultado: vendedor, zona, lista de precios, condición de venta, activo y CUIT son **iguales en los 85 pares**
(todas las columnas `_dist` dieron 0). La copia no aporta ningún dato que el original no tenga: se puede
descartar sin perder información.

**1.497 pedidos de `sucio.pedido` apuntan a las copias** (cliente_id entre 4.234 y 4.318). Son los que el mapa
tiene que reasignar al cliente original. Es el número para pasarle a quien limpia pedidos.

Consulta:

```sql
select
  count(*) filter (where a.vendedor_id is distinct from b.vendedor_id) as vendedor_dist,
  count(*) filter (where a.zona_id is distinct from b.zona_id) as zona_dist,
  count(*) filter (where a.lista_precios_id is distinct from b.lista_precios_id) as lista_dist,
  count(*) filter (where a.condicion_venta is distinct from b.condicion_venta) as cond_venta_dist,
  count(*) filter (where a.activo is distinct from b.activo) as activo_dist,
  count(*) filter (where a.cuit is distinct from b.cuit) as cuit_dist,
  (select count(*) from sucio.pedido p where p.cliente_id between 4234 and 4318) as pedidos_de_copias
from sucio.cliente b
join sucio.cliente a on a.codigo = (b.codigo::bigint - 900000)::text
where length(b.codigo) = 7;
```

## Consultas usadas (evidencia)

Todas sobre `sucio`, corridas en `psql` desde la EC2.

**1. Clientes por largo de código**

```sql
select length(codigo) as largo, count(*), min(id), max(id)
from sucio.cliente
group by 1
order by 1;
```

Resultado: largo 1 → 1 cliente (id 4.233); largo 6 → 4.232 (ids 1 a 4.232); largo 7 → 85 (ids 4.234 a 4.318).

**2. Pares con la misma razón social y dirección (normalizadas)**

```sql
with n as (
  select id, codigo,
         upper(trim(regexp_replace(razon_social, '\s+', ' ', 'g'))) as rs,
         upper(trim(regexp_replace(direccion,    '\s+', ' ', 'g'))) as dir
  from sucio.cliente
)
select a.id as id_a, a.codigo as cod_a, b.id as id_b, b.codigo as cod_b, a.rs, a.dir
from n a
join n b on a.rs = b.rs and a.dir = b.dir and a.id < b.id
order by a.id
limit 30;
```

Resultado: pares original/copia con la regla +900.000, más los dos pares de la sección 2.

**3. Verificación de la regla +900.000**

```sql
select count(*) as copias,
       count(a.id) as con_original,
       count(*) filter (where upper(a.razon_social) <> upper(b.razon_social)) as rs_distinta,
       count(*) filter (where upper(a.direccion) is distinct from upper(b.direccion)) as dir_distinta
from sucio.cliente b
left join sucio.cliente a on a.codigo = (b.codigo::bigint - 900000)::text
where length(b.codigo) = 7;
```

Resultado: copias 85, con_original 85, rs_distinta 55, dir_distinta 0.

**4. Qué cambia en la razón social de las copias**

```sql
select a.id as id_orig, b.id as id_copia,
       '[' || a.razon_social || ']' as rs_original,
       '[' || b.razon_social || ']' as rs_copia
from sucio.cliente b
join sucio.cliente a on a.codigo = (b.codigo::bigint - 900000)::text
where length(b.codigo) = 7
  and upper(a.razon_social) <> upper(b.razon_social)
order by a.id
limit 25;
```

Resultado: solo espacios de más, dobles espacios y acentos falsos en la copia.

## Para avisar al equipo

- La EC2 del equipo está en `us-east-2`, pero el plan dice `us-east-1`: corregir el plan.
- Cuando el mapa de clientes esté listo, avisar a quienes limpian pedidos, visitas, comprobantes y cobranzas.
  En `sucio.pedido` hay 1.497 pedidos que apuntan a clientes copia.
- El cliente 4.233 es de prueba y se descarta: sus 13 pedidos (y su detalle) también hay que descartarlos.
- Acordar el nombre del módulo en `src/limpieza/` con quien tenga los otros maestros (proveedor, familia, marca,
  producto, precio_producto, deposito).

## El script: `src/limpieza/maestros_comerciales.py`

Estado: escrito, sin commitear y **todavía sin ejecutar** contra la RDS. Cómo llevarlo a la EC2 y correrlo se
define con el equipo.

### En resumen

1. **Vacía solo sus 14 tablas** en `limpio` y sus filas en `auditoria`. Si alguna tabla de un compañero que depende
   de ellas (por ejemplo `pedido`) tiene datos, se frena.
2. **Copia sin cambios:** `sucursal`, `zona`, `vendedor`, `chofer`, `lista_precios`, `rol`, `rol_permiso`, `usuario`,
   `medio_pago`, `motivo_no_compra` y `comision`.
3. **Limpia `cliente`:**
   - **Descarta** el cliente de prueba (código `0`) → `auditoria.descartes`.
   - **Fusiona** las 85 copias (código = original + 900.000) con su original → `auditoria.mapa_duplicados`.
   - **Unifica `condicion_venta`:** `CONTADO`, `Contado` y `efectivo` → `contado`; `Cta. Cte.`, `cuenta corriente`
     y `CTA CTE` → `cuenta_corriente`.
   - **Completa `zona_id`** con la zona de su vendedor.
   - **Completa `vendedor_id`** con el vendedor de su zona o, si la zona tiene varios, con el que más pedidos le tomó
     (mirando `sucio.pedido`).
4. **Ajusta `cliente_dia_visita` y `configuracion_crediticia`:** las filas de clientes copia pasan al original, y lo
   que apunte a un cliente inexistente o quede repetido se descarta → `auditoria.descartes`.
5. **Imprime el resumen** de filas afectadas por cada regla, para `docs/decisiones_limpieza.md`.

### Alcance

- Limpia y carga las 14 tablas del bloque, de `sucio` a `limpio`. **Nunca modifica `sucio`.**
- Solo hace limpieza de **nivel 1**: lo que rompe una regla del DDL o cambia un número del dashboard. No normaliza
  nombres, CUIT, teléfonos, coordenadas ni `condicion_fiscal` (eso es nivel 2).
- No toca ningún otro archivo del repo: usa `leer`, `copy_df` y `ejecutar` de `src/db.py`, y `descartes` de
  `src/utils.py`, tal como están.
- El mapeo de `condicion_venta` está dentro del script y no en `utils.py`, porque quien limpia pedidos ya tiene el suyo.

### Qué hace, en orden

1. **Vacía solo lo suyo** (ver "Vaciado seguro" abajo).
2. **Tablas padre sin cambios:** sucursal, zona, vendedor, chofer, lista_precios.
3. **cliente**, en este orden:
   1. Descarta el cliente de prueba (código `0`) y lo anota en `auditoria.descartes`.
   2. Arma el mapa copia → original con la regla "código de la copia − 900.000 = código del original" y lo guarda en
      `auditoria.mapa_duplicados` con `entidad = 'cliente'`. Después saca las copias.
   3. Lleva `condicion_venta` a `contado` o `cuenta_corriente` (`efectivo` pasa a `contado`).
   4. Completa la zona que falta con la zona del vendedor.
   5. Completa el vendedor que falta con el de su zona, si la zona tiene uno solo.
   6. Si la zona tiene varios vendedores, usa el que más pedidos le tomó al cliente, contando también los pedidos de
      sus copias (por eso el mapa se arma antes).
   7. Carga el resultado en `limpio.cliente`.
4. **cliente_dia_visita** y **configuracion_crediticia:** aplica el mapa de clientes, descarta lo que apunte a un
   cliente que no existe o que se descartó, y saca filas repetidas de la clave primaria. Las dos cosas quedan
   registradas en `auditoria.descartes`. Según el análisis no debería haber ninguna, pero el script lo controla igual.
5. **Tablas de sistema sin cambios:** rol, rol_permiso, usuario, medio_pago, motivo_no_compra.
6. **comision**, sin cambios.
7. Ajusta las secuencias de los `id` al máximo cargado.
8. Imprime un **resumen** con cuántas filas afectó cada regla.

KIOSCO GARAGE y GARCÍA GUSTAVO pasan como clientes distintos: el script no los toca.

### Vaciado seguro (por qué no borra todo `limpio`)

Para poder correrlo muchas veces (idempotencia), antes de cargar tiene que vaciar sus tablas. Pero son tablas
**maestras**: vaciarlas obliga a vaciar también todas las que dependen de ellas (`TRUNCATE ... CASCADE`), como
`limpio.pedido`, que son de otros compañeros. Y la RDS es compartida.

Por eso:

- Vacía **solo sus 14 tablas** y **solo sus filas** de `auditoria` (las de sus tablas en `descartes` y las de
  `entidad = 'cliente'` en `mapa_duplicados`). No usa `reiniciar_limpieza()`, que vacía todo `limpio`.
- Antes de vaciar, busca en el catálogo de Postgres qué tablas de otros bloques dependen de las suyas, directa o
  indirectamente. **Si alguna tiene datos, no borra nada** y muestra cuáles son y cuántas filas tienen.
- Solo sigue si se lo corre con `--forzar` (después de avisar al equipo). En ese caso avisa qué tablas de otros vació.
- Si las dependientes están vacías, vacía y carga sin preguntar.

Forma de trabajo acordada: **en orden**. Primero este bloque hasta que quede bien; después los demás, que usan los
clientes, vendedores y el mapa ya cargados. Si más adelante hay que corregir algo acá, se avisa al equipo y ellos
vuelven a correr lo suyo. Para la entrega, `run_limpieza.py` corre todo desde cero en ese orden.

### Decisiones de diseño

- **Los números salen del script.** El resumen final da las filas afectadas por cada regla; esos son los que van a
  `decisiones_limpieza.md`. Pueden diferir de los que se vieron en `psql`: por ejemplo, de las 127 filas con
  `condicion_venta` mal escrita, las que eran de copias desaparecen antes de normalizar.
- **Falla en voz alta.** Si aparece una copia sin original o un valor de `condicion_venta` que no está en el
  diccionario, se detiene con un mensaje claro en lugar de cargar datos dudosos.
- **Las reglas están a la vista.** El código de prueba, el +900.000 y el diccionario de `condicion_venta` son
  constantes al principio del archivo: si aparece una variante nueva, se agrega una línea.
- **Deduplicar antes de calcular.** El mapa de copias se arma antes de calcular cualquier cosa sobre el cliente (como
  el vendedor por pedidos), para no trabajar con datos partidos.
- **Lee de `sucio` solo las columnas que existen en `limpio`**, consultando el catálogo, para no depender de que las
  dos tablas coincidan exactamente.
- **Ajusta las secuencias de `id`** al final, para que un insert futuro sin id no choque con uno cargado.
- **Se puede usar de dos formas:** directo (`python src/limpieza/maestros_comerciales.py`, con `--forzar` opcional) o
  desde el futuro `run_limpieza.py`, que llamará a `maestros_comerciales.limpiar()`.

### Pendiente

- Revisar la sintaxis en local: `python3 -m py_compile src/limpieza/maestros_comerciales.py`.
- Correrlo en la EC2 y revisar el resumen.
- Pasar las decisiones y los números del resumen a `docs/decisiones_limpieza.md`.
- Avisar al equipo cuando el mapa de clientes esté cargado.
