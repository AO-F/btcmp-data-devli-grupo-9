"""Limpieza del bloque 3 (orden de carga): logística y stock (`sucio` -> `limpio`).

Tablas, en orden de claves foráneas:
    reparto, carga, carga_detalle, descarga, descarga_detalle, stock, movimiento_stock

(`rechazo` y `devolucion` se ejecutan al cierre de `financiero.py` porque dependen de
`pedido` y `comprobante`.)

Decisiones aplicadas (documentadas en `docs/decisiones_limpieza.md`):
- reparto: `vehiculo = 'DEPOSITO (RETIRA CLIENTE)'` pasa a NULL; fechas hasta 2026-01-01
  se conservan.
- carga: `importe_total = 0` se conserva.
- carga_detalle, descarga_detalle, stock y movimiento_stock: se remapea `producto_id`
  con `auditoria.mapa_duplicados` (`entidad = 'producto'`), sumando cantidades si una
  fusión genera choque de clave única y auditando la fila absorbida en `auditoria.descartes`.
- movimiento_stock: se procesa por bloques de 200.000 filas; `tipo` se normaliza a
  minúsculas y lo que quede fuera de catálogo va a `auditoria.descartes`.

Requiere cargadas en `limpio`: `chofer`, `usuario`, `deposito`, `producto` y `remito_ingreso`.

Uso desde la raíz del repo:
    python src/limpieza/logistica.py
    python src/limpieza/logistica.py --forzar
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

_SRC_DIR = Path(__file__).resolve().parent.parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from db import conectar, copy_df, ejecutar, leer, leer_por_bloques  # noqa: E402
from utils import descartes, norm_texto  # noqa: E402

TABLAS = [
    "reparto",
    "carga",
    "carga_detalle",
    "descarga",
    "descarga_detalle",
    "stock",
    "movimiento_stock",
]

TABLAS_CON_ID = [
    "reparto",
    "carga",
    "carga_detalle",
    "descarga",
    "descarga_detalle",
    "movimiento_stock",
]

PADRES_EXTERNOS = ["chofer", "usuario", "deposito", "producto", "remito_ingreso"]

TIPOS_MOV = {"ingreso_compra", "carga", "descarga", "devolucion", "ajuste", "transferencia"}
VEHICULO_NO_VALIDO = "DEPOSITO (RETIRA CLIENTE)"
FECHA_CORTE_DW = pd.Timestamp("2025-12-31")


def _cargar_mapa(entidad):
    df_m = leer(
        "select id_viejo, id_bueno from auditoria.mapa_duplicados where entidad = %(e)s",
        {"e": entidad},
    )
    return dict(zip(df_m["id_viejo"], df_m["id_bueno"]))


def _exigir_padres():
    vacias = [
        t for t in PADRES_EXTERNOS
        if not leer(f"select exists (select 1 from limpio.{t}) as hay").loc[0, "hay"]
    ]
    if vacias:
        raise RuntimeError(
            f"Faltan cargar tablas padre en limpio: {', '.join(vacias)}. "
            "Correr maestros_comerciales.py y productos_compras.py primero."
        )


def _tablas_hijas_de_otros():
    fks = leer(
        "select hija.relname as hija, padre.relname as padre "
        "from pg_constraint c "
        "join pg_class hija on hija.oid = c.conrelid "
        "join pg_class padre on padre.oid = c.confrelid "
        "where c.contype = 'f' and c.connamespace = 'limpio'::regnamespace"
    )
    alcanzadas = set(TABLAS)
    pendientes = list(TABLAS)
    while pendientes:
        padre = pendientes.pop()
        for hija in fks.loc[fks["padre"] == padre, "hija"]:
            if hija not in alcanzadas:
                alcanzadas.add(hija)
                pendientes.append(hija)
    return sorted(alcanzadas - set(TABLAS))


def vaciar(forzar=False):
    con_datos = {}
    for tabla in _tablas_hijas_de_otros():
        filas = int(leer(f"select count(*) as n from limpio.{tabla}").loc[0, "n"])
        if filas:
            con_datos[tabla] = filas

    if con_datos and not forzar:
        detalle = "\n".join(f"  - limpio.{t}: {n:,} filas" for t, n in con_datos.items())
        raise RuntimeError(
            "No se vació nada. Estas tablas de otros bloques dependen de Logística "
            "y tienen datos:\n"
            f"{detalle}\n"
            "Avisar al equipo y volver a correr con --forzar."
        )

    with conectar() as con:
        con.execute(f"truncate {', '.join(f'limpio.{t}' for t in TABLAS)} cascade")
        con.execute("delete from auditoria.descartes where tabla = any(%s)", (TABLAS,))


def _ajustar_identidades():
    for tabla in TABLAS_CON_ID:
        ejecutar(
            f"select setval(pg_get_serial_sequence('limpio.{tabla}', 'id'), "
            f"coalesce((select max(id) from limpio.{tabla}), 1), "
            f"(select count(*) > 0 from limpio.{tabla}))"
        )


def _normalizar_tipo_mov(serie):
    s = norm_texto(serie.astype("string"), sin_acentos=True)
    return s.str.lower().str.replace(r"[\s\-]+", "_", regex=True).str.strip("_")


# ---------------------------------------------------------------------------
# Tablas del bloque
# ---------------------------------------------------------------------------

def _limpiar_reparto(choferes_ok, resumen):
    df = leer("select id, chofer_id, fecha, vehiculo, estado from sucio.reparto order by id")
    resumen["reparto: filas en sucio"] = len(df)

    huerf = ~df["chofer_id"].isin(choferes_ok)
    if huerf.any():
        copy_df(descartes(df[huerf], "reparto", "chofer_id huerfano"), "descartes", schema="auditoria")
        resumen["reparto: descartadas (chofer_id huerfano)"] = int(huerf.sum())
        df = df[~huerf].copy()

    veh = norm_texto(df["vehiculo"], sin_acentos=True)
    no_veh = veh.eq(VEHICULO_NO_VALIDO).fillna(False).astype(bool)
    df.loc[no_veh, "vehiculo"] = None
    resumen["reparto: vehiculo 'DEPOSITO (RETIRA CLIENTE)' -> NULL"] = int(no_veh.sum())

    post_corte = pd.to_datetime(df["fecha"]) > FECHA_CORTE_DW
    resumen["reparto: fecha > 2025-12-31 (conservadas)"] = int(post_corte.sum())

    resumen["reparto: filas cargadas"] = copy_df(df, "reparto")
    return set(df["id"])


def _limpiar_carga(repartos_ok, depositos_ok, resumen):
    df = leer(
        "select id, reparto_id, deposito_id, tipo, fecha_hora, "
        "cantidad_pedidos, peso_total_kg, importe_total, estado "
        "from sucio.carga order by id"
    )
    resumen["carga: filas en sucio"] = len(df)

    huerf = ~df["reparto_id"].isin(repartos_ok) | (
        df["deposito_id"].notna() & ~df["deposito_id"].isin(depositos_ok)
    )
    if huerf.any():
        copy_df(descartes(df[huerf], "carga", "reparto o deposito huerfano"), "descartes", schema="auditoria")
        resumen["carga: descartadas (huerfanas)"] = int(huerf.sum())
        df = df[~huerf].copy()

    resumen["carga: importe_total = 0 (conservadas)"] = int((df["importe_total"] == 0).sum())
    resumen["carga: filas cargadas"] = copy_df(df, "carga")
    return set(df["id"])


def _limpiar_carga_detalle(cargas_ok, productos_ok, m_prod, resumen):
    cargas_con_dup = set()
    if m_prod:
        cargas_con_dup = set(
            leer(
                "select distinct carga_id from sucio.carga_detalle where producto_id = any(%(ids)s)",
                {"ids": list(m_prod.keys())},
            )["carga_id"]
        )

    n_sucio = n_cargadas = n_desc = n_remapeos = 0
    pendientes_dup = []
    cols = ["id", "carga_id", "producto_id", "cantidad_unidades"]

    for b in leer_por_bloques("carga_detalle", tamano=250_000, columnas=", ".join(cols)):
        n_sucio += len(b)
        if cargas_con_dup:
            en_dup = b["carga_id"].isin(cargas_con_dup)
            if en_dup.any():
                pendientes_dup.append(b[en_dup].copy())
                b = b[~en_dup].copy()
        if b.empty:
            continue

        huerf = ~b["carga_id"].isin(cargas_ok) | ~b["producto_id"].isin(productos_ok)
        if huerf.any():
            copy_df(
                descartes(b[huerf], "carga_detalle", "carga o producto huerfano"),
                "descartes",
                schema="auditoria",
            )
            n_desc += int(huerf.sum())
            b = b[~huerf].copy()

        n_cargadas += copy_df(b[cols], "carga_detalle")

    if pendientes_dup:
        b = pd.concat(pendientes_dup, ignore_index=True).sort_values("id")
        n_remapeos = int(b["producto_id"].isin(m_prod).sum())
        b["producto_id"] = b["producto_id"].replace(m_prod)

        huerf = ~b["carga_id"].isin(cargas_ok) | ~b["producto_id"].isin(productos_ok)
        if huerf.any():
            copy_df(
                descartes(b[huerf], "carga_detalle", "carga o producto huerfano"),
                "descartes",
                schema="auditoria",
            )
            n_desc += int(huerf.sum())
            b = b[~huerf].copy()

        colision = b.duplicated(subset=["carga_id", "producto_id"], keep="first")
        if colision.any():
            copy_df(
                descartes(
                    b[colision],
                    "carga_detalle",
                    "fusionada al remapear producto duplicado",
                ),
                "descartes",
                schema="auditoria",
            )
            n_desc += int(colision.sum())
            b = (
                b.groupby(["carga_id", "producto_id"], as_index=False)
                .agg({"id": "min", "cantidad_unidades": "sum"})[cols]
                .sort_values("id")
            )
        n_cargadas += copy_df(b[cols], "carga_detalle")

    assert n_sucio == n_cargadas + n_desc
    resumen["carga_detalle: filas en sucio"] = n_sucio
    if n_remapeos:
        resumen["carga_detalle: producto_id remapeados"] = n_remapeos
    if n_desc:
        resumen["carga_detalle: descartadas/fusionadas"] = n_desc
    resumen["carga_detalle: filas cargadas"] = n_cargadas


def _limpiar_descarga(cargas_ok, usuarios_ok, resumen):
    df = leer("select id, carga_id, fecha_hora, usuario_id, estado from sucio.descarga order by id")
    resumen["descarga: filas en sucio"] = len(df)

    df.loc[df["usuario_id"].notna() & ~df["usuario_id"].isin(usuarios_ok), "usuario_id"] = pd.NA
    huerf = ~df["carga_id"].isin(cargas_ok) | df.duplicated(subset=["carga_id"], keep="first")
    if huerf.any():
        copy_df(
            descartes(df[huerf], "descarga", "carga_id huerfano o duplicado"),
            "descartes",
            schema="auditoria",
        )
        resumen["descarga: descartadas"] = int(huerf.sum())
        df = df[~huerf].copy()

    resumen["descarga: filas cargadas"] = copy_df(df, "descarga")
    return set(df["id"])


def _limpiar_descarga_detalle(descargas_ok, productos_ok, m_prod, resumen):
    cols = ["id", "descarga_id", "producto_id", "cantidad_retornada"]
    df = leer(f"select {', '.join(cols)} from sucio.descarga_detalle order by id")
    n_sucio = len(df)
    resumen["descarga_detalle: filas en sucio"] = n_sucio

    if m_prod:
        n_rem = int(df["producto_id"].isin(m_prod).sum())
        if n_rem:
            resumen["descarga_detalle: producto_id remapeados"] = n_rem
        df["producto_id"] = df["producto_id"].replace(m_prod)

    n_desc = 0
    huerf = ~df["descarga_id"].isin(descargas_ok) | ~df["producto_id"].isin(productos_ok)
    if huerf.any():
        copy_df(
            descartes(df[huerf], "descarga_detalle", "descarga o producto huerfano"),
            "descartes",
            schema="auditoria",
        )
        n_desc += int(huerf.sum())
        df = df[~huerf].copy()

    colision = df.duplicated(subset=["descarga_id", "producto_id"], keep="first")
    if colision.any():
        copy_df(
            descartes(
                df[colision],
                "descarga_detalle",
                "fusionada al remapear producto duplicado",
            ),
            "descartes",
            schema="auditoria",
        )
        n_desc += int(colision.sum())
        df = (
            df.groupby(["descarga_id", "producto_id"], as_index=False)
            .agg({"id": "min", "cantidad_retornada": "sum"})[cols]
            .sort_values("id")
        )

    assert n_sucio == len(df) + n_desc
    resumen["descarga_detalle: filas cargadas"] = copy_df(df[cols], "descarga_detalle")


def _limpiar_stock(productos_ok, depositos_ok, m_prod, resumen):
    cols = ["producto_id", "deposito_id", "cantidad_disponible", "cantidad_comprometida"]
    df = leer(f"select {', '.join(cols)} from sucio.stock order by producto_id, deposito_id")
    n_sucio = len(df)
    resumen["stock: filas en sucio"] = n_sucio

    df["_reg_id"] = df["producto_id"].astype("string") + ":" + df["deposito_id"].astype("string")
    if m_prod:
        n_rem = int(df["producto_id"].isin(m_prod).sum())
        if n_rem:
            resumen["stock: producto_id remapeados"] = n_rem
        df["producto_id"] = df["producto_id"].replace(m_prod)

    n_desc = 0
    huerf = ~df["producto_id"].isin(productos_ok) | ~df["deposito_id"].isin(depositos_ok)
    if huerf.any():
        copy_df(
            descartes(df[huerf], "stock", "producto o deposito huerfano", id_col="_reg_id"),
            "descartes",
            schema="auditoria",
        )
        n_desc += int(huerf.sum())
        df = df[~huerf].copy()

    colision = df.duplicated(subset=["producto_id", "deposito_id"], keep="first")
    if colision.any():
        copy_df(
            descartes(
                df[colision],
                "stock",
                "fusionada al remapear producto duplicado",
                id_col="_reg_id",
            ),
            "descartes",
            schema="auditoria",
        )
        n_desc += int(colision.sum())
        df = df.groupby(["producto_id", "deposito_id"], as_index=False)[
            ["cantidad_disponible", "cantidad_comprometida"]
        ].sum()

    assert n_sucio == len(df) + n_desc
    resumen["stock: filas cargadas"] = copy_df(df[cols], "stock")


def _limpiar_movimiento_stock(
    productos_ok, depositos_ok, cargas_ok, descargas_ok, remitos_ok, usuarios_ok, m_prod, resumen
):
    cols = [
        "id", "producto_id", "deposito_id", "fecha_hora", "cantidad",
        "tipo", "carga_id", "descarga_id", "remito_ingreso_id", "usuario_id",
    ]
    n_sucio = n_cargadas = n_desc = n_norm = n_rem = 0

    for b in leer_por_bloques("movimiento_stock", tamano=200_000, columnas=", ".join(cols)):
        n_sucio += len(b)
        tipo_orig = b["tipo"].astype("string")
        tipo_norm = _normalizar_tipo_mov(tipo_orig)
        n_norm += int((tipo_norm.notna() & (tipo_norm != tipo_orig)).sum())
        b["tipo"] = tipo_norm

        if m_prod:
            n_rem += int(b["producto_id"].isin(m_prod).sum())
            b["producto_id"] = b["producto_id"].replace(m_prod)

        # FKs opcionales inválidas pasan a nulo
        b.loc[b["carga_id"].notna() & ~b["carga_id"].isin(cargas_ok), "carga_id"] = pd.NA
        b.loc[b["descarga_id"].notna() & ~b["descarga_id"].isin(descargas_ok), "descarga_id"] = pd.NA
        b.loc[
            b["remito_ingreso_id"].notna() & ~b["remito_ingreso_id"].isin(remitos_ok),
            "remito_ingreso_id",
        ] = pd.NA
        b.loc[b["usuario_id"].notna() & ~b["usuario_id"].isin(usuarios_ok), "usuario_id"] = pd.NA

        invalido = (
            ~b["tipo"].isin(TIPOS_MOV).fillna(False)
            | ~b["producto_id"].isin(productos_ok)
            | ~b["deposito_id"].isin(depositos_ok)
        )
        if invalido.any():
            d_malo = descartes(
                b[invalido], "movimiento_stock", "tipo fuera de catalogo o FK huerfana"
            )
            d_malo["detalle"] = tipo_orig[invalido].values
            copy_df(d_malo, "descartes", schema="auditoria")
            n_desc += int(invalido.sum())
            b = b[~invalido].copy()

        n_cargadas += copy_df(b[cols], "movimiento_stock")

    assert n_sucio == n_cargadas + n_desc
    resumen["movimiento_stock: filas en sucio"] = n_sucio
    resumen["movimiento_stock: tipo normalizado"] = n_norm
    if n_rem:
        resumen["movimiento_stock: producto_id remapeados"] = n_rem
    if n_desc:
        resumen["movimiento_stock: descartadas"] = n_desc
    resumen["movimiento_stock: filas cargadas"] = n_cargadas


# ---------------------------------------------------------------------------
# Bloque completo
# ---------------------------------------------------------------------------

def limpiar(forzar=False):
    _exigir_padres()
    vaciar(forzar=forzar)
    resumen = {}

    choferes_ok = set(leer("select id from limpio.chofer")["id"])
    usuarios_ok = set(leer("select id from limpio.usuario")["id"])
    depositos_ok = set(leer("select id from limpio.deposito")["id"])
    productos_ok = set(leer("select id from limpio.producto")["id"])
    remitos_ok = set(leer("select id from limpio.remito_ingreso")["id"])
    m_prod = _cargar_mapa("producto")

    repartos_ok = _limpiar_reparto(choferes_ok, resumen)
    cargas_ok = _limpiar_carga(repartos_ok, depositos_ok, resumen)
    _limpiar_carga_detalle(cargas_ok, productos_ok, m_prod, resumen)
    descargas_ok = _limpiar_descarga(cargas_ok, usuarios_ok, resumen)
    _limpiar_descarga_detalle(descargas_ok, productos_ok, m_prod, resumen)
    _limpiar_stock(productos_ok, depositos_ok, m_prod, resumen)
    _limpiar_movimiento_stock(
        productos_ok, depositos_ok, cargas_ok, descargas_ok, remitos_ok, usuarios_ok, m_prod, resumen
    )

    _ajustar_identidades()
    return resumen


def _imprimir(resumen):
    ancho = max(len(k) for k in resumen)
    print("\nResumen Logística y stock:")
    for clave, valor in resumen.items():
        numero = f"{valor:,}".replace(",", ".")
        print(f"  {clave:<{ancho}}  {numero:>10}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Limpieza de Logística y stock (7 tablas)")
    parser.add_argument("--forzar", action="store_true", help="Vaciar aunque haya tablas hijas con datos")
    args = parser.parse_args()
    try:
        _imprimir(limpiar(forzar=args.forzar))
    except RuntimeError as error:
        sys.exit(f"\n{error}")

