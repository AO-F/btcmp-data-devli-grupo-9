"""Controles de calidad y conciliación (`sucio` vs `limpio` + `auditoria`) — Fase 8.

Qué verifica (sin modificar ningún dato en la base):
  1. Integridad del DDL estricto y conciliación contable de filas en las 47 tablas:
     `sucio - auditoria.descartes - auditoria.mapa_duplicados (+ comodín) == limpio`.
  2. Conciliación de venta neta mensual: suma de `subtotal` convertible en `sucio` contra
     `limpio.pedido_detalle`, explicando las diferencias (duplicados, registros de prueba,
     huérfanos, anulados y montos reconstruidos).
  3. Controles de consistencia interna, reglas de negocio e higiene Nivel 1 y Nivel 2:
     cabecera de pedido vs suma del detalle, ecuación contable de `liquidacion` y cruce con
     detalle/gastos/carga, imputaciones vs comprobantes, fechas de entrega y cobranza,
     pesos y unidades de productos, marcas/familias sin duplicados, formatos y coordenadas.
  4. Revisión humana (Fase 8.3): muestra comparativa lado a lado `sucio` vs `limpio` de
     20 clientes, 20 pedidos y 10 liquidaciones.
  5. Escribe el informe completo en `reportes/controles.md` y devuelve código de salida != 0
     si algún control crítico falla (listo para `scripts/pipeline.sh`).

Toda la agregación pesada se ejecuta en PostgreSQL para entrar holgadamente en los 2 GB de la EC2.

Uso (desde la raíz del repo, con el entorno activado y el .env cargado):
    python src/controles.py
    python src/controles.py --salida /tmp/controles_prueba.md
"""

import argparse
import sys
import time
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from psycopg import sql

from db import conectar

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "reportes" / "controles.md"


def q(con, consulta, params=None):
    cur = con.execute(consulta) if params is None else con.execute(consulta, params)
    return cur.fetchall()


def q1(con, consulta, params=None):
    cur = con.execute(consulta) if params is None else con.execute(consulta, params)
    return cur.fetchone()


def fmt_int(n):
    if n is None:
        return "—"
    return f"{int(n):,}".replace(",", ".")


def fmt_dec(val, dec=2):
    if val is None:
        return "—"
    num = float(val) if isinstance(val, (Decimal, int, float)) else float(str(val))
    entero, frac = f"{num:,.{dec}f}".split(".")
    return f"{entero.replace(',', '.')},{frac}"


def celda(val, max_len=52):
    if val is None:
        return "`NULL`"
    s = str(val).replace("|", "\\|").replace("\n", " ").strip()
    if len(s) > max_len:
        s = s[: max_len - 1] + "…"
    return s


# --------------------------------------------------------------------------- 1. Conteos por tabla

def conciliar_tablas(con):
    tablas = [
        t
        for (t,) in q(
            con,
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'limpio' AND table_type = 'BASE TABLE'
            ORDER BY table_name
            """,
        )
    ]
    desc = dict(q(con, "SELECT tabla, count(*) FROM auditoria.descartes GROUP BY 1"))
    dups = dict(q(con, "SELECT entidad, count(*) FROM auditoria.mapa_duplicados GROUP BY 1"))

    filas = []
    fallas = []
    for t in tablas:
        id_t = sql.Identifier(t)
        n_sucio = q1(con, sql.SQL("SELECT count(*) FROM sucio.{}").format(id_t))[0]
        n_limpio = q1(con, sql.SQL("SELECT count(*) FROM limpio.{}").format(id_t))[0]
        n_desc = int(desc.get(t, 0))
        n_dup = int(dups.get(t, 0))
        extra = 1 if t == "producto" else 0
        dif = (n_sucio - n_desc - n_dup + extra) - n_limpio
        filas.append((t, n_sucio, n_desc, n_dup, extra, n_limpio, dif))
        if dif != 0 or n_limpio == 0:
            fallas.append(t)

    desglose_desc = q(
        con,
        """
        SELECT tabla, motivo, count(*) AS filas
        FROM auditoria.descartes
        GROUP BY 1, 2
        ORDER BY 1, 3 DESC, 2
        """,
    )
    desglose_dups = q(
        con,
        """
        SELECT entidad, count(*) AS filas
        FROM auditoria.mapa_duplicados
        GROUP BY 1
        ORDER BY 1
        """,
    )
    return filas, fallas, desglose_desc, desglose_dups


# --------------------------------------------------------------------------- 2. Venta neta mensual

SQL_VENTA_MENSUAL = """
WITH ped_sucio AS (
    SELECT sp.id,
           CASE
               WHEN sp.numero LIKE 'T%' THEN 'prueba_T'
               WHEN s.iso IS NOT NULL
                    AND pg_input_is_valid(s.iso, 'date')
                    AND substring(s.iso, 1, 4) IN ('2024', '2025')
               THEN substring(s.iso, 1, 7)
               ELSE 'fecha_corrupta_o_fuera_rango'
           END AS periodo
    FROM sucio.pedido sp
    CROSS JOIN LATERAL (
        SELECT split_part(btrim(sp.fecha_hora), ' ', 1) AS f0
    ) f
    CROSS JOIN LATERAL (
        SELECT CASE
            WHEN f.f0 ~ '^\\d{4}-\\d{2}-\\d{2}$' THEN f.f0
            WHEN f.f0 ~ '^\\d{4}/\\d{2}/\\d{2}$' THEN replace(f.f0, '/', '-')
            WHEN f.f0 ~ '^\\d{2}/\\d{2}/\\d{4}$'
              THEN substring(f.f0, 7, 4) || '-' || substring(f.f0, 4, 2) || '-' || substring(f.f0, 1, 2)
            WHEN f.f0 ~ '^\\d{2}-\\d{2}-\\d{4}$'
              THEN substring(f.f0, 7, 4) || '-' || substring(f.f0, 4, 2) || '-' || substring(f.f0, 1, 2)
            WHEN f.f0 ~ '^(19|20)\\d{6}$'
              THEN substring(f.f0, 1, 4) || '-' || substring(f.f0, 5, 2) || '-' || substring(f.f0, 7, 2)
            WHEN f.f0 ~ '^\\d{4}(19|20)\\d{2}$'
              THEN substring(f.f0, 5, 4) || '-' || substring(f.f0, 3, 2) || '-' || substring(f.f0, 1, 2)
        END AS iso
    ) s
),
det_sucio AS (
    SELECT COALESCE(ps.periodo, 'pedido_huerfano') AS periodo,
           count(*) AS renglones_sucio,
           count(*) FILTER (WHERE sub_num IS NULL) AS sub_ilegibles,
           COALESCE(sum(sub_num), 0) AS venta_sucio
    FROM sucio.pedido_detalle d
    LEFT JOIN ped_sucio ps ON ps.id = d.pedido_id
    CROSS JOIN LATERAL (
        SELECT CASE
            WHEN txt ~ '^-?[0-9]+(\\.[0-9]+)?$' AND pg_input_is_valid(txt, 'numeric')
            THEN txt::numeric
        END AS sub_num
        FROM (
            SELECT CASE
                WHEN d.subtotal IS NULL OR d.subtotal !~ '[0-9]' THEN NULL
                WHEN d.subtotal LIKE '%,%'
                  THEN replace(replace(regexp_replace(d.subtotal, '[^0-9.,-]', '', 'g'), '.', ''), ',', '.')
                ELSE regexp_replace(d.subtotal, '[^0-9.-]', '', 'g')
            END AS txt
        ) t
    ) m
    GROUP BY 1
),
det_limpio AS (
    SELECT CASE
               WHEN EXTRACT(YEAR FROM p.fecha_hora)::int IN (2024, 2025)
               THEN to_char(p.fecha_hora, 'YYYY-MM')
               ELSE 'fecha_corrupta_o_fuera_rango'
           END AS periodo,
           count(DISTINCT p.id) AS pedidos_limpio,
           count(*) AS renglones_limpio,
           COALESCE(sum(d.subtotal), 0) AS venta_limpio
    FROM limpio.pedido p
    JOIN limpio.pedido_detalle d ON d.pedido_id = p.id
    GROUP BY 1
)
SELECT COALESCE(dl.periodo, ds.periodo) AS periodo,
       COALESCE(dl.pedidos_limpio, 0)   AS pedidos_limpio,
       COALESCE(ds.renglones_sucio, 0)  AS renglones_sucio,
       COALESCE(ds.sub_ilegibles, 0)    AS sub_ilegibles,
       COALESCE(dl.renglones_limpio, 0) AS renglones_limpio,
       COALESCE(ds.venta_sucio, 0)      AS venta_sucio,
       COALESCE(dl.venta_limpio, 0)     AS venta_limpio,
       COALESCE(dl.venta_limpio, 0) - COALESCE(ds.venta_sucio, 0) AS diferencia
FROM det_sucio ds
FULL OUTER JOIN det_limpio dl ON dl.periodo = ds.periodo
ORDER BY CASE WHEN COALESCE(dl.periodo, ds.periodo) ~ '^202[45]-' THEN 0 ELSE 1 END,
         1;
"""


# --------------------------------------------------------------------------- 3. Controles de consistencia

def ejecutar_controles_calidad(con, n_tablas_ok, total_tablas):
    """Devuelve (lista_controles_criticos, dict_resumen_pedidos, lista_nulos_legitimos).

    Cada control crítico: (nombre, esperado_str, observado_int, es_ok).
    """
    controles = [
        (
            "Tablas de `limpio` con conciliación contable exacta (`Dif = 0`)",
            str(total_tablas),
            n_tablas_ok,
            n_tablas_ok == total_tablas and total_tablas == 47,
        )
    ]

    # Pedidos vs detalle
    ped_stats = q1(
        con,
        """
        WITH det AS (
            SELECT pedido_id, sum(subtotal) AS sum_sub
            FROM limpio.pedido_detalle
            GROUP BY 1
        ),
        con_desc AS (
            SELECT DISTINCT d.pedido_id
            FROM sucio.pedido_detalle d
            JOIN auditoria.descartes a
              ON a.tabla = 'pedido_detalle' AND a.registro_id = d.id::text
        )
        SELECT count(*) AS total_pedidos,
               count(*) FILTER (WHERE COALESCE(d.sum_sub, 0) - p.importe_neto > 1) AS detalle_supera_cabecera,
               count(*) FILTER (WHERE abs(p.importe_neto - COALESCE(d.sum_sub, 0)) <= 1) AS coinciden_al_peso,
               count(*) FILTER (WHERE p.importe_neto - COALESCE(d.sum_sub, 0) > 1) AS cabecera_supera_detalle,
               count(*) FILTER (
                   WHERE p.importe_neto - COALESCE(d.sum_sub, 0) > 1
                     AND cd.pedido_id IS NOT NULL
               ) AS cabecera_supera_por_descarte
        FROM limpio.pedido p
        LEFT JOIN det d ON d.pedido_id = p.id
        LEFT JOIN con_desc cd ON cd.pedido_id = p.id
        """,
    )
    resumen_ped = {
        "total": ped_stats[0],
        "detalle_supera": ped_stats[1],
        "coinciden": ped_stats[2],
        "cabecera_supera": ped_stats[3],
        "cabecera_supera_descarte": ped_stats[4],
    }
    controles.append(
        (
            "Pedidos donde `sum(detalle.subtotal)` supera `pedido.importe_neto` (> $1)",
            "0",
            resumen_ped["detalle_supera"],
            resumen_ped["detalle_supera"] == 0,
        )
    )

    # Liquidaciones: ecuación contable + cruce con detalle, gasto y carga
    liq_stats = q1(
        con,
        """
        WITH det AS (
            SELECT liquidacion_id,
                   COALESCE(sum(importe) FILTER (WHERE concepto = 'cobro'), 0)            AS det_cobro,
                   COALESCE(sum(importe) FILTER (WHERE concepto = 'rechazo'), 0)          AS det_rechazo,
                   COALESCE(sum(importe) FILTER (WHERE concepto = 'devolucion'), 0)       AS det_devolucion,
                   COALESCE(sum(importe) FILTER (WHERE concepto = 'cuenta_corriente'), 0) AS det_cc,
                   COALESCE(sum(importe) FILTER (WHERE concepto = 'gasto'), 0)            AS det_gasto
            FROM limpio.liquidacion_detalle
            GROUP BY 1
        ),
        gas AS (
            SELECT liquidacion_id, sum(importe) AS sum_gasto
            FROM limpio.gasto
            GROUP BY 1
        )
        SELECT count(*) FILTER (
                   WHERE abs(
                       l.importe_original - (
                           l.importe_rechazos + l.importe_devoluciones
                           + l.importe_cuenta_corriente + l.importe_gastos
                           + l.importe_cobrado - l.diferencia
                       )
                   ) > 0.01
               ) AS ecuacion_rota,
               count(*) FILTER (
                   WHERE abs(l.importe_cobrado - COALESCE(d.det_cobro, 0)) > 0.01
                      OR abs(l.importe_rechazos - COALESCE(d.det_rechazo, 0)) > 0.01
                      OR abs(l.importe_devoluciones - COALESCE(d.det_devolucion, 0)) > 0.01
                      OR abs(l.importe_cuenta_corriente - COALESCE(d.det_cc, 0)) > 0.01
                      OR abs(l.importe_gastos - COALESCE(d.det_gasto, 0)) > 0.01
                      OR abs(l.importe_gastos - COALESCE(g.sum_gasto, 0)) > 0.01
                      OR abs(l.importe_original - c.importe_total) > 0.01
               ) AS desfasadas_cruce
        FROM limpio.liquidacion l
        LEFT JOIN det d ON d.liquidacion_id = l.id
        LEFT JOIN gas g ON g.liquidacion_id = l.id
        LEFT JOIN limpio.carga c ON c.id = l.carga_id
        """,
    )
    controles.append(("Liquidaciones que incumplen la ecuación contable interna", "0", liq_stats[0], liq_stats[0] == 0))
    controles.append(
        (
            "Liquidaciones desfasadas contra `liquidacion_detalle`, `gasto` o `carga` (> $0,01)",
            "0",
            liq_stats[1],
            liq_stats[1] == 0,
        )
    )

    # Cobranzas, imputaciones, entregas, pesos, marcas, familias, nulos y Nivel 2
    chk = q1(
        con,
        """
        SELECT
            (SELECT count(*) FROM (
                SELECT cp.id
                FROM limpio.imputacion_cobranza ic
                JOIN limpio.comprobante cp ON cp.id = ic.comprobante_id
                GROUP BY cp.id, cp.importe_total
                HAVING sum(ic.importe_imputado) > cp.importe_total + 0.02
            ) s) AS comp_sobreimputados,
            (SELECT count(*)
             FROM limpio.cobranza c
             JOIN limpio.imputacion_cobranza ic ON ic.cobranza_id = c.id
             JOIN limpio.comprobante cp ON cp.id = ic.comprobante_id
             WHERE c.fecha < cp.fecha) AS cob_antes_factura,
            (SELECT count(*)
             FROM limpio.cobranza c
             JOIN limpio.liquidacion l ON l.id = c.liquidacion_id
             WHERE abs(c.fecha - l.fecha) > 5) AS cob_desfasadas_liq,
            (SELECT count(*) FROM limpio.pedido WHERE fecha_entrega < fecha_hora::date) AS entrega_invertida,
            (SELECT count(*) FROM limpio.producto
             WHERE id <> 997 AND (peso_kg <= 0 OR unidades_por_bulto <= 0)) AS prod_peso_upb_malo,
            (SELECT count(*) - count(DISTINCT regexp_replace(upper(descripcion), '[^A-Z0-9Ñ ]', '', 'g'))
             FROM limpio.marca) AS marcas_dup,
            (SELECT count(*) - count(DISTINCT upper(btrim(regexp_replace(descripcion, '\\s+', ' ', 'g'))))
             FROM limpio.familia_producto) AS familias_dup,
            (SELECT
                (SELECT count(*) FROM limpio.pedido
                 WHERE fecha_hora IS NULL OR importe_bruto IS NULL
                    OR importe_bonificacion IS NULL OR importe_neto IS NULL)
              + (SELECT count(*) FROM limpio.pedido_detalle
                 WHERE cantidad IS NULL OR precio_unitario IS NULL
                    OR porcentaje_bonificacion IS NULL OR subtotal IS NULL)
              + (SELECT count(*) FROM limpio.comprobante
                 WHERE fecha IS NULL OR fecha_vencimiento IS NULL OR importe_total IS NULL)
              + (SELECT count(*) FROM limpio.cobranza
                 WHERE fecha IS NULL OR importe IS NULL)
            ) AS nulos_criticos,
            (SELECT count(*) FROM limpio.cliente
             WHERE razon_social LIKE '%Ã%' OR direccion LIKE '%Ã%'
                OR razon_social LIKE '%ã%' OR direccion LIKE '%ã%') AS cli_encoding,
            (SELECT count(*) FROM limpio.cliente
             WHERE razon_social <> upper(btrim(regexp_replace(razon_social, '\\s+', ' ', 'g')))) AS cli_rs_norm,
            (SELECT count(DISTINCT condicion_fiscal) FROM limpio.cliente) AS cli_cf_cats,
            (SELECT count(*) FROM limpio.cliente
             WHERE cuit IS NOT NULL AND cuit !~ '^\\d{2}-\\d{8}-\\d$') AS cli_cuit_malo,
            (SELECT count(*) FROM limpio.cliente
             WHERE (latitud = 0 AND longitud = 0) OR latitud > 0 OR latitud < -40) AS cli_coords_malas,
            (SELECT count(*) FROM limpio.producto
             WHERE descripcion <> upper(btrim(regexp_replace(descripcion, '\\s+', ' ', 'g')))) AS prod_desc_norm,
            (SELECT count(*) FROM limpio.registro_gps WHERE latitud = 0 AND longitud = 0)
            + (SELECT COALESCE(sum(c) - count(*), 0) FROM (
                SELECT vendedor_id, fecha_hora, latitud, longitud, count(*) AS c
                FROM limpio.registro_gps GROUP BY 1, 2, 3, 4 HAVING count(*) > 1
            ) g) AS gps_malos
        """,
    )

    pares = [
        ("Comprobantes sobreimputados (`sum(imputado) > importe_total + $0,02`)", "0", chk[0], chk[0] == 0),
        ("Cobranzas con fecha anterior a su comprobante", "0", chk[1], chk[1] == 0),
        ("Cobranzas de reparto desfasadas > 5 días de su liquidación", "0", chk[2], chk[2] == 0),
        ("Pedidos con `fecha_entrega < fecha_hora::date`", "0", chk[3], chk[3] == 0),
        ("Productos activos con `peso_kg <= 0` o `unidades_por_bulto <= 0`", "0", chk[4], chk[4] == 0),
        ("Marcas duplicadas tras normalización alfanumérica", "0", chk[5], chk[5] == 0),
        ("Familias de producto duplicadas tras normalización", "0", chk[6], chk[6] == 0),
        ("Fechas o montos clave en `NULL` (`pedido`, `detalle`, `comprobante`, `vto`, `cobranza`)", "0", chk[7], chk[7] == 0),
        ("Clientes con encoding UTF-8 roto (`Ã` / `ã`)", "0", chk[8], chk[8] == 0),
        ("Clientes con `razon_social` sin normalizar (mayúsculas/espacios)", "0", chk[9], chk[9] == 0),
        ("Categorías distintas en `cliente.condicion_fiscal`", "4", chk[10], chk[10] == 4),
        ("Clientes con `cuit` fuera del formato `XX-XXXXXXXX-X`", "0", chk[11], chk[11] == 0),
        ("Clientes con coordenadas en `(0, 0)`, positivas o invertidas", "0", chk[12], chk[12] == 0),
        ("Productos con `descripcion` sin normalizar (mayúsculas/espacios)", "0", chk[13], chk[13] == 0),
        ("Puntos en `registro_gps` con `(0, 0)` o duplicados exactos", "0", chk[14], chk[14] == 0),
    ]
    controles.extend(pares)

    nulos_legitimos = q(
        con,
        """
        SELECT 'cliente' AS tabla, 'direccion' AS columna,
               count(*) FILTER (WHERE direccion IS NULL) AS nulos,
               'Opcional no relevado en origen (no se inventan calles)' AS criterio
        FROM limpio.cliente
        UNION ALL
        SELECT 'cliente', 'lista_precios_id',
               count(*) FILTER (WHERE lista_precios_id IS NULL),
               'Opcional sin lista asignada en padrón'
        FROM limpio.cliente
        UNION ALL
        SELECT 'cliente', 'cuit',
               count(*) FILTER (WHERE cuit IS NULL),
               'Consumidores finales sin CUIT o CUIT truncado (<11 dígitos) anulado'
        FROM limpio.cliente
        UNION ALL
        SELECT 'cliente', 'latitud / longitud',
               count(*) FILTER (WHERE latitud IS NULL OR longitud IS NULL),
               'Sin georreferenciación o punto (0, 0) anulado'
        FROM limpio.cliente
        UNION ALL
        SELECT 'visita', 'latitud / longitud',
               count(*) FILTER (WHERE latitud IS NULL OR longitud IS NULL),
               'Visitas registradas con GPS apagado / sin señal en dispositivo'
        FROM limpio.visita
        UNION ALL
        SELECT 'liquidacion', 'usuario_id',
               count(*) FILTER (WHERE usuario_id IS NULL),
               'Liquidaciones cerradas sin cajero/usuario registrado en origen'
        FROM limpio.liquidacion
        UNION ALL
        SELECT 'reparto', 'vehiculo',
               count(*) FILTER (WHERE vehiculo IS NULL),
               'Retiros de cliente en mostrador/depósito (sin camión asignado)'
        FROM limpio.reparto
        """,
    )
    return controles, resumen_ped, nulos_legitimos


# --------------------------------------------------------------------------- 4. Muestra humana (20/20/10)

def muestras_revision_humana(con):
    clientes = q(
        con,
        """
        (
            SELECT l.id,
                   s.razon_social AS s_rs, l.razon_social AS l_rs,
                   s.condicion_fiscal AS s_cf, l.condicion_fiscal AS l_cf,
                   s.cuit AS s_cuit, l.cuit AS l_cuit,
                   s.latitud::text || ',' || s.longitud::text AS s_geo,
                   COALESCE(l.latitud::text || ',' || l.longitud::text, 'NULL') AS l_geo
            FROM limpio.cliente l
            JOIN sucio.cliente s ON s.id = l.id
            WHERE s.razon_social <> l.razon_social
               OR COALESCE(s.condicion_fiscal, '') <> COALESCE(l.condicion_fiscal, '')
               OR COALESCE(s.cuit, '') <> COALESCE(l.cuit, '')
               OR COALESCE(s.latitud, 0) <> COALESCE(l.latitud, 0)
            ORDER BY l.id
            LIMIT 12
        )
        UNION ALL
        (
            SELECT l.id,
                   s.razon_social, l.razon_social,
                   s.condicion_fiscal, l.condicion_fiscal,
                   s.cuit, l.cuit,
                   COALESCE(s.latitud::text || ',' || s.longitud::text, 'NULL'),
                   COALESCE(l.latitud::text || ',' || l.longitud::text, 'NULL')
            FROM limpio.cliente l
            JOIN sucio.cliente s ON s.id = l.id
            WHERE s.razon_social = l.razon_social
              AND COALESCE(s.condicion_fiscal, '') = COALESCE(l.condicion_fiscal, '')
              AND COALESCE(s.cuit, '') = COALESCE(l.cuit, '')
            ORDER BY l.id
            LIMIT 8
        )
        ORDER BY 1
        """,
    )

    pedidos = q(
        con,
        """
        WITH det AS (
            SELECT pedido_id, count(*) AS renglones, sum(subtotal) AS sum_sub
            FROM limpio.pedido_detalle
            GROUP BY 1
        )
        (
            SELECT l.id,
                   s.cliente_id AS s_cli, l.cliente_id AS l_cli,
                   s.fecha_hora AS s_fh, to_char(l.fecha_hora, 'YYYY-MM-DD HH24:MI') AS l_fh,
                   s.fecha_entrega AS s_fe, COALESCE(l.fecha_entrega::text, 'NULL') AS l_fe,
                   s.importe_neto AS s_neto, l.importe_neto AS l_neto,
                   COALESCE(d.sum_sub, 0) AS det_neto
            FROM limpio.pedido l
            JOIN sucio.pedido s ON s.id = l.id
            LEFT JOIN det d ON d.pedido_id = l.id
            WHERE s.cliente_id <> l.cliente_id
               OR s.importe_neto !~ '^[0-9]+(\\.[0-9]+)?$'
               OR s.fecha_hora !~ '^(2024|2025)-'
            ORDER BY l.id
            LIMIT 12
        )
        UNION ALL
        (
            SELECT l.id,
                   s.cliente_id, l.cliente_id,
                   s.fecha_hora, to_char(l.fecha_hora, 'YYYY-MM-DD HH24:MI'),
                   s.fecha_entrega, COALESCE(l.fecha_entrega::text, 'NULL'),
                   s.importe_neto, l.importe_neto,
                   COALESCE(d.sum_sub, 0)
            FROM limpio.pedido l
            JOIN sucio.pedido s ON s.id = l.id
            LEFT JOIN det d ON d.pedido_id = l.id
            WHERE s.cliente_id = l.cliente_id
              AND s.importe_neto ~ '^[0-9]+(\\.[0-9]+)?$'
              AND s.fecha_hora ~ '^(2024|2025)-'
            ORDER BY l.id
            LIMIT 8
        )
        ORDER BY 1
        """,
    )

    liquidaciones = q(
        con,
        """
        SELECT l.id,
               l.fecha::text,
               s.importe_original, l.importe_original,
               l.importe_rechazos, l.importe_devoluciones,
               l.importe_cuenta_corriente, l.importe_gastos,
               l.importe_cobrado, l.diferencia
        FROM limpio.liquidacion l
        JOIN sucio.liquidacion s ON s.id = l.id
        ORDER BY (l.id * 1373) % 14297
        LIMIT 10
        """,
    )
    return clientes, pedidos, liquidaciones


# --------------------------------------------------------------------------- 5. Armado del informe

def correr_controles(ruta_salida):
    t0 = time.time()
    with conectar() as con:
        filas_tablas, fallas_tablas, desglose_desc, desglose_dups = conciliar_tablas(con)
        ventas_mes = q(con, SQL_VENTA_MENSUAL)
        controles, resumen_ped, nulos_leg = ejecutar_controles_calidad(
            con,
            n_tablas_ok=len(filas_tablas) - len(fallas_tablas),
            total_tablas=len(filas_tablas),
        )
        m_cli, m_ped, m_liq = muestras_revision_humana(con)

    duracion = time.time() - t0
    fallidos = [nombre for nombre, _, _, ok in controles if not ok]
    estado_global = "APROBADO" if not fallidos else f"CON OBSERVACIONES ({len(fallidos)} controles fallidos)"

    tot_sucio = sum(r[1] for r in filas_tablas)
    tot_desc = sum(r[2] for r in filas_tablas)
    tot_dups = sum(r[3] for r in filas_tablas)
    tot_extra = sum(r[4] for r in filas_tablas)
    tot_limpio = sum(r[5] for r in filas_tablas)
    tot_dif = sum(r[6] for r in filas_tablas)

    out = [
        "# Controles de calidad y conciliación (`sucio` → `limpio`)",
        "",
        f"Generado el {datetime.now():%Y-%m-%d %H:%M} con `src/controles.py` ({duracion:.1f} segundos). "
        f"Estado global: **{estado_global}**.",
        "",
        "Este informe verifica los tres controles definidos en la Fase 8 del plan: "
        "(1) carga completa en el DDL estricto de `limpio` con conciliación exacta de filas contra `auditoria`, "
        "(2) conciliación de totales e invariantes de negocio (venta neta mensual, pedidos vs detalle, "
        "ecuación contable de liquidaciones, cobranzas, fechas, pesos e higiene Nivel 2), y "
        "(3) muestra comparativa `sucio` vs `limpio` para revisión humana.",
        "",
        "## 1. Resumen de invariantes de calidad",
        "",
        "| Control | Esperado | Observado | Estado |",
        "| --- | ---: | ---: | :---: |",
    ]
    for nombre, esp, obs, ok in controles:
        out.append(f"| {nombre} | {esp} | {fmt_int(obs)} | {'OK' if ok else 'FALLA'} |")

    out += [
        "",
        "### Coherencia cabecera vs detalle en `limpio.pedido`",
        "",
        f"- Total de pedidos en `limpio.pedido`: **{fmt_int(resumen_ped['total'])}**.",
        f"- Pedidos con `sum(detalle.subtotal)` > `pedido.importe_neto` (+$1): **{fmt_int(resumen_ped['detalle_supera'])}**.",
        f"- Pedidos donde cabecera y detalle coinciden dentro de $1: **{fmt_int(resumen_ped['coinciden'])}** "
        f"({100.0 * resumen_ped['coinciden'] / max(resumen_ped['total'], 1):.2f} %).",
        f"- Pedidos donde `pedido.importe_neto` supera `sum(detalle.subtotal)` (+$1): "
        f"**{fmt_int(resumen_ped['cabecera_supera'])}** "
        f"(de ellos, **{fmt_int(resumen_ped['cabecera_supera_descarte'])}** tuvieron renglones anulados o con dos valores "
        "irrecuperables descartados en `auditoria.descartes`; el resto corresponde a diferencias de cabecera de origen).",
        "",
        "## 2. Conciliación contable de las 47 tablas",
        "",
        "Ecuación verificada en cada tabla: `sucio − descartes − duplicados + extra = limpio` (`Dif = 0`). "
        "En `producto`, `extra = +1` corresponde al registro comodín `DESCONOCIDO` (`id = 997`, `activo = false`).",
        "",
        "| Tabla | `sucio` | `auditoria.descartes` | `auditoria.mapa_duplicados` | Extra | `limpio` | Dif |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for t, ns, nd, nm, ex, nl, df_dif in filas_tablas:
        out.append(
            f"| `{t}` | {fmt_int(ns)} | {fmt_int(nd)} | {fmt_int(nm)} | {fmt_int(ex)} | {fmt_int(nl)} | {fmt_int(df_dif)} |"
        )
    out.append(
        f"| **Total (47 tablas)** | **{fmt_int(tot_sucio)}** | **{fmt_int(tot_desc)}** | "
        f"**{fmt_int(tot_dups)}** | **{fmt_int(tot_extra)}** | **{fmt_int(tot_limpio)}** | **{fmt_int(tot_dif)}** |"
    )

    out += [
        "",
        "### Desglose de `auditoria.descartes` por tabla y motivo",
        "",
        "| Tabla | Motivo | Filas |",
        "| --- | --- | ---: |",
    ]
    for t, mot, cnt in desglose_desc:
        out.append(f"| `{t}` | {celda(mot, 80)} | {fmt_int(cnt)} |")

    out += [
        "",
        "### Desglose de `auditoria.mapa_duplicados` por entidad",
        "",
        "| Entidad | Copias mapeadas al ID canónico |",
        "| --- | ---: |",
    ]
    for ent, cnt in desglose_dups:
        out.append(f"| `{ent}` | {fmt_int(cnt)} |")

    # Sección 3: Venta neta mensual
    out += [
        "",
        "## 3. Conciliación de venta neta mensual (`sucio` vs `limpio`)",
        "",
        "En `sucio`, la venta convertible suma todos los `pedido_detalle.subtotal` cuyo texto contiene un número "
        "legible (antes de eliminar los ~9.047 renglones duplicados de `pedido_detalle`, los 244 pedidos duplicados, "
        "los 35 pedidos de prueba `T…`, los 761 renglones huérfanos y los 381 anulados). Por su parte, `limpio` "
        "descuenta toda esa inflación artificial e incorpora los ~3.800 renglones cuyo `subtotal` venía como texto "
        "basura (`N/A`, `NULL`, `-`, `s/d`) y fue reconstruido con `cantidad × precio_unitario × (1 − bonificación/100)` "
        "y las 101 cabeceras cuyo año corrupto (`2014`, `2052`, `2205`, `2502`) volvió a su mes real.",
        "",
        "| Período | Pedidos (`limpio`) | Renglones (`sucio`) | Subtotales ilegibles (`sucio`) | Renglones (`limpio`) | Venta `sucio` convertible ($) | Venta `limpio` ($) | Diferencia ($) | Dif (%) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    t_ped = t_rs = t_ileg = t_rl = 0
    t_vs = Decimal("0")
    t_vl = Decimal("0")
    for per, pl, rs, ileg, rl, vs, vl, dif in ventas_mes:
        t_ped += int(pl)
        t_rs += int(rs)
        t_ileg += int(ileg)
        t_rl += int(rl)
        t_vs += Decimal(str(vs))
        t_vl += Decimal(str(vl))
        pct = f"{(100.0 * float(dif) / float(vs)):+.2f} %" if float(vs) != 0 else "—"
        out.append(
            f"| `{per}` | {fmt_int(pl)} | {fmt_int(rs)} | {fmt_int(ileg)} | {fmt_int(rl)} | "
            f"{fmt_dec(vs)} | {fmt_dec(vl)} | {fmt_dec(dif)} | {pct} |"
        )
    t_dif = t_vl - t_vs
    t_pct = f"{(100.0 * float(t_dif) / float(t_vs)):+.2f} %" if float(t_vs) != 0 else "—"
    out.append(
        f"| **Total** | **{fmt_int(t_ped)}** | **{fmt_int(t_rs)}** | **{fmt_int(t_ileg)}** | **{fmt_int(t_rl)}** | "
        f"**{fmt_dec(t_vs)}** | **{fmt_dec(t_vl)}** | **{fmt_dec(t_dif)}** | **{t_pct}** |"
    )

    # Nulos legítimos
    out += [
        "",
        "### Nulos legítimos conservados en columnas opcionales de `limpio`",
        "",
        "| Tabla | Columna | Filas con `NULL` | Criterio aplicado |",
        "| --- | --- | ---: | --- |",
    ]
    for t, col, cnt, crit in nulos_leg:
        out.append(f"| `{t}` | `{col}` | {fmt_int(cnt)} | {crit} |")

    # Sección 4: Revisión humana
    out += [
        "",
        "## 4. Revisión humana: muestras lado a lado (`sucio` vs `limpio`)",
        "",
        "### 4.1 Muestra de 20 clientes (12 con reparaciones + 8 originalmente sanos)",
        "",
        "| `id` | Razón social (`sucio` → `limpio`) | Condición fiscal (`sucio` → `limpio`) | CUIT (`sucio` → `limpio`) | Coordenadas (`sucio` → `limpio`) |",
        "| ---: | --- | --- | --- | --- |",
    ]
    for cid, s_rs, l_rs, s_cf, l_cf, s_cuit, l_cuit, s_geo, l_geo in m_cli:
        out.append(
            f"| {cid} | {celda(s_rs, 26)} → **{celda(l_rs, 26)}** | "
            f"{celda(s_cf, 18)} → **{celda(l_cf, 18)}** | "
            f"{celda(s_cuit, 15)} → **{celda(l_cuit, 15)}** | "
            f"{celda(s_geo, 22)} → **{celda(l_geo, 22)}** |"
        )

    out += [
        "",
        "### 4.2 Muestra de 20 pedidos (12 con reparaciones + 8 originalmente sanos)",
        "",
        "| `id` | Cliente (`sucio` → `limpio`) | Fecha/hora (`sucio` → `limpio`) | Entrega (`sucio` → `limpio`) | Neto cabecera (`sucio` → `limpio`) | Suma detalle (`limpio`) |",
        "| ---: | --- | --- | --- | --- | ---: |",
    ]
    for pid, s_cli, l_cli, s_fh, l_fh, s_fe, l_fe, s_neto, l_neto, det_neto in m_ped:
        out.append(
            f"| {pid} | {s_cli} → **{l_cli}** | {celda(s_fh, 19)} → **{celda(l_fh, 19)}** | "
            f"{celda(s_fe, 12)} → **{celda(l_fe, 12)}** | "
            f"{celda(s_neto, 14)} → **{fmt_dec(l_neto)}** | {fmt_dec(det_neto)} |"
        )

    out += [
        "",
        "### 4.3 Muestra de 10 liquidaciones (`original = rechazos + devoluciones + cta_cte + gastos + cobrado − diferencia`)",
        "",
        "| `id` | Fecha | Original (`sucio` → `limpio`) | Rechazos | Devoluciones | Cta. Cte. | Gastos | Cobrado | Diferencia |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for lid, fec, s_orig, l_orig, rec, dev, cc, gas, cob, dif in m_liq:
        out.append(
            f"| {lid} | {fec} | {fmt_dec(s_orig)} → **{fmt_dec(l_orig)}** | {fmt_dec(rec)} | "
            f"{fmt_dec(dev)} | {fmt_dec(cc)} | {fmt_dec(gas)} | {fmt_dec(cob)} | {fmt_dec(dif)} |"
        )

    ruta = Path(ruta_salida)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("\n".join(out) + "\n", encoding="utf-8")

    print(f"Informe escrito en {ruta} ({duracion:.1f} s) — Estado: {estado_global}")
    for nombre, esp, obs, ok in controles:
        marca = "OK   " if ok else "FALLA"
        print(f"  [{marca}] {nombre}: observado={fmt_int(obs)} (esperado={esp})")

    if fallidos:
        sys.exit(1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Controles de calidad y conciliación (sucio -> limpio)")
    ap.add_argument("--salida", default=str(SALIDA), help="ruta del archivo markdown de salida")
    args = ap.parse_args()
    correr_controles(args.salida)
