"""Limpieza del bloque 5: financiero y post-entrega (`sucio` -> `limpio`).

Tablas, en orden de carga (padres antes que hijas, como en el DDL):
    liquidacion, liquidacion_detalle, gasto,
    comprobante, cobranza, imputacion_cobranza,
    rechazo, devolucion

Decisiones documentadas en `docs/decisiones_limpieza.md`:
- liquidacion, liquidacion_detalle y gasto: cuadre 100 % verificado en RDS, sin duplicados;
  en `liquidacion` se omite la columna `diferencia` (GENERATED ALWAYS AS STORED).
- comprobante: normaliza FCVTA -> FC y DVVTA -> NC; parsea fechas (incl. DDMMYYYY) y repara
  años corruptos (2014, 2052, 2205, 2502) desde `pedido`; reconstruye los 769 montos basura
  (FC desde `pedido.importe_neto`, NC desde `devolucion` / `rechazo`); deduplica por
  UNIQUE (tipo, letra, punto_venta, numero) guardando `entidad = 'comprobante'` en
  `auditoria.mapa_duplicados`.
- cobranza: parsea montos y reconstruye los 572 basura desde `imputacion_cobranza`
  (100 % exacto); repara las 88 fechas con año corrupto desde `liquidacion` / `comprobante`;
  deduplica copias reales por (cliente, liquidacion, fecha, importe, medio_pago, comprobante)
  conservando intactas las cuotas parciales legítimas, y guarda `entidad = 'cobranza'` en
  `auditoria.mapa_duplicados`.
- imputacion_cobranza: remapea `cobranza_id` y `comprobante_id`, descarta los 113 huérfanos
  (>2M) y colisiones de PK generadas por duplicados en `auditoria.descartes`.
- rechazo y devolucion: normaliza `motivo` (mayúsculas y un espacio), remapea `cliente_id`,
  `pedido_id`, `comprobante_id` y `producto_id` con `auditoria.mapa_duplicados`, conserva
  las 2 devoluciones con `importe = 0` y audita cualquier huérfano irrecuperable.

Nunca modifica `sucio`. Es idempotente: antes de escribir vacía solo sus 8 tablas y sus
filas de auditoría.

Uso desde la raíz del repo:
    # Simulacro en memoria sin escribir nada (cuando aún no se cargaron padres en limpio):
    python src/limpieza/financiero.py --dry-run --padres-sucio

    # Simulacro en memoria contra los padres reales ya cargados en limpio:
    python src/limpieza/financiero.py --dry-run

    # Carga definitiva en limpio y auditoria:
    python src/limpieza/financiero.py
    python src/limpieza/financiero.py --forzar
"""

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

_SRC_DIR = Path(__file__).resolve().parent.parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from db import conectar, copy_df, ejecutar, leer  # noqa: E402
from utils import (  # noqa: E402
    descartes,
    fuera_de_rango,
    norm_texto,
    parse_fecha,
    parse_monto,
)

# Orden de carga = orden del DDL de limpio
TABLAS = [
    "liquidacion",
    "liquidacion_detalle",
    "gasto",
    "comprobante",
    "cobranza",
    "imputacion_cobranza",
    "rechazo",
    "devolucion",
]

TABLAS_CON_ID = [
    "liquidacion",
    "liquidacion_detalle",
    "gasto",
    "comprobante",
    "cobranza",
    "rechazo",
    "devolucion",
]

ENTIDADES_MAPA = ["comprobante", "cobranza"]

PADRES_EXTERNOS = [
    "reparto",
    "carga",
    "cliente",
    "pedido",
    "producto",
    "medio_pago",
    "usuario",
]

MAPA_TIPO_COMPROBANTE = {
    "FC": "FC",
    "NC": "NC",
    "ND": "ND",
    "FCVTA": "FC",
    "DVVTA": "NC",
}

COLS_LIQUIDACION = [
    "id", "reparto_id", "carga_id", "fecha",
    "importe_original", "importe_rechazos", "importe_devoluciones",
    "importe_cuenta_corriente", "importe_gastos", "importe_cobrado",
    # `diferencia` se omite a propósito: es GENERATED ALWAYS AS (...) STORED
    "estado", "usuario_id", "fecha_cierre",
]

COLS_LIQUIDACION_DETALLE = [
    "id", "liquidacion_id", "concepto", "medio_pago_id", "importe", "observacion",
]

COLS_GASTO = ["id", "liquidacion_id", "concepto", "importe"]

COLS_COMPROBANTE = [
    "id", "cliente_id", "pedido_id", "tipo", "letra",
    "punto_venta", "numero", "fecha", "fecha_vencimiento",
    "importe_total", "condicion_venta",
]

COLS_COBRANZA = [
    "id", "cliente_id", "liquidacion_id", "fecha",
    "importe", "medio_pago_id", "usuario_id",
]

COLS_IMPUTACION = ["cobranza_id", "comprobante_id", "importe_imputado"]

COLS_RECHAZO = [
    "id", "pedido_id", "cliente_id", "carga_id",
    "fecha", "tipo", "importe_rechazado", "motivo",
]

COLS_DEVOLUCION = [
    "id", "pedido_id", "comprobante_id", "producto_id",
    "fecha", "cantidad_unidades", "importe", "motivo",
]


# ---------------------------------------------------------------------------
# Helpers de infraestructura (vaciado seguro, secuencias, mapas, fechas)
# ---------------------------------------------------------------------------

def _cargar_mapa(entidad):
    df_m = leer(
        "select id_viejo, id_bueno from auditoria.mapa_duplicados where entidad = %(e)s",
        {"e": entidad},
    )
    return dict(zip(df_m["id_viejo"], df_m["id_bueno"]))


def _exigir_padres_cargados():
    """Frena con un aviso claro si falta cargar alguna tabla padre externa en `limpio`."""
    vacias = [
        t for t in PADRES_EXTERNOS
        if not leer(f"select exists (select 1 from limpio.{t}) as hay").loc[0, "hay"]
    ]
    if vacias:
        raise RuntimeError(
            f"Faltan cargar tablas padre en limpio: {', '.join(vacias)}.\n"
            "Cargá esos bloques primero, o probá con --dry-run --padres-sucio."
        )


def _tablas_hijas_de_otros():
    """Tablas de `limpio` fuera de este bloque que dependen directa o indirectamente de él."""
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
    """Vacía solo las 8 tablas de este bloque y sus filas de auditoría."""
    con_datos = {}
    for tabla in _tablas_hijas_de_otros():
        filas = int(leer(f"select count(*) as n from limpio.{tabla}").loc[0, "n"])
        if filas:
            con_datos[tabla] = filas

    if con_datos and not forzar:
        detalle = "\n".join(f"  - limpio.{t}: {n:,} filas" for t, n in con_datos.items())
        raise RuntimeError(
            "No se vació nada. Estas tablas de otros bloques dependen de Financiero "
            "y ya tienen datos; si se sigue, se vacían en cascada:\n"
            f"{detalle}\n"
            "Avisá al equipo y volvé a correr con --forzar."
        )

    with conectar() as con:
        con.execute(f"truncate {', '.join(f'limpio.{t}' for t in TABLAS)} cascade")
        con.execute("delete from auditoria.descartes where tabla = any(%s)", (TABLAS,))
        con.execute(
            "delete from auditoria.mapa_duplicados where entidad = any(%s)",
            (ENTIDADES_MAPA,),
        )


def _ajustar_identidad(tabla):
    """Sincroniza la secuencia IDENTITY de `limpio.{tabla}.id` al máximo cargado."""
    ejecutar(
        f"select setval(pg_get_serial_sequence('limpio.{tabla}', 'id'), "
        f"coalesce((select max(id) from limpio.{tabla}), 1), "
        f"(select count(*) > 0 from limpio.{tabla}))"
    )


def _extraer_mes_dia(texto):
    """Extrae (mes, dia) de una fecha en texto cuyo año está corrupto (ej. '2205-02-29')."""
    if pd.isna(texto):
        return None
    s = str(texto).strip()
    m = re.match(r"^\d{4}[-/](\d{2})[-/](\d{2})$", s)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.match(r"^(\d{2})[-/](\d{2})[-/]\d{4}$", s)
    if m:
        return int(m.group(2)), int(m.group(1))
    m = re.match(r"^\d{4}(\d{2})(\d{2})$", s)
    if m:
        return int(m.group(1)), int(m.group(2))
    return None


def _reparar_fecha_anio_corrupto(texto_orig, ref_fecha, permitir_salto_anio=False):
    """Repara fechas con año corrupto (2014, 2052, 2205, 2502) conservando MM-DD real."""
    if pd.isna(ref_fecha):
        return pd.NaT
    ref_ts = pd.Timestamp(ref_fecha)
    md = _extraer_mes_dia(texto_orig)
    if md is not None:
        mes, dia = md
        anio = ref_ts.year
        if permitir_salto_anio and mes < ref_ts.month and (ref_ts.month - mes) >= 6:
            anio += 1
        elif not permitir_salto_anio and mes > ref_ts.month and (mes - ref_ts.month) >= 6:
            anio -= 1
        try:
            candidata = pd.Timestamp(year=anio, month=mes, day=dia)
            if not fuera_de_rango(pd.Series([candidata])).iloc[0]:
                return candidata
        except ValueError:
            pass
    return ref_ts


def _guardar_auditoria(df_desc, df_mapa, dry_run):
    if dry_run:
        return
    if df_desc is not None and not df_desc.empty:
        copy_df(df_desc, "descartes", schema="auditoria")
    if df_mapa is not None and not df_mapa.empty:
        copy_df(df_mapa, "mapa_duplicados", schema="auditoria")


def _anotar_descartes(resumen, tabla, df_desc):
    if df_desc.empty:
        return
    for motivo, cant in df_desc["motivo"].value_counts().items():
        resumen[f"{tabla}: descartadas ({motivo})"] = int(cant)


# ---------------------------------------------------------------------------
# 1. liquidacion
# ---------------------------------------------------------------------------

def limpiar_liquidacion(resumen, dry_run=False, usar_padres_sucio=False):
    schema_padres = "sucio" if usar_padres_sucio else "limpio"
    df = leer("select * from sucio.liquidacion order by id")
    n_sucio = len(df)
    resumen["liquidacion: filas en sucio"] = n_sucio

    repartos_ok = set(leer(f"select id from {schema_padres}.reparto")["id"])
    cargas_ok = set(leer(f"select id from {schema_padres}.carga")["id"])
    usuarios_ok = set(leer(f"select id from {schema_padres}.usuario")["id"])

    lista_desc = []

    def _desc(mask, motivo):
        nonlocal df
        if mask.any():
            lista_desc.append(descartes(df.loc[mask], "liquidacion", motivo))
            df = df.loc[~mask].copy()

    _desc(~df["reparto_id"].isin(repartos_ok), "reparto_id huerfano")
    _desc(df["carga_id"].notna() & ~df["carga_id"].isin(cargas_ok), "carga_id huerfano")
    _desc(df["usuario_id"].notna() & ~df["usuario_id"].isin(usuarios_ok), "usuario_id huerfano")

    df_final = df[COLS_LIQUIDACION].copy()
    df_desc = pd.concat(lista_desc, ignore_index=True) if lista_desc else pd.DataFrame()

    assert n_sucio == len(df_final) + len(df_desc), (
        f"No cierra liquidacion: {n_sucio} != {len(df_final)} + {len(df_desc)}"
    )
    _anotar_descartes(resumen, "liquidacion", df_desc)
    resumen["liquidacion: filas cargadas"] = len(df_final)

    if not dry_run:
        copy_df(df_final, "liquidacion", schema="limpio")
        _guardar_auditoria(df_desc, None, dry_run)

    return df_final, df_desc


# ---------------------------------------------------------------------------
# 2. liquidacion_detalle
# ---------------------------------------------------------------------------

def limpiar_liquidacion_detalle(
    resumen, dry_run=False, usar_padres_sucio=False, liq_ids_override=None
):
    schema_padres = "sucio" if usar_padres_sucio else "limpio"
    df = leer("select * from sucio.liquidacion_detalle order by id")
    n_sucio = len(df)
    resumen["liquidacion_detalle: filas en sucio"] = n_sucio

    liq_ok = (
        set(liq_ids_override)
        if liq_ids_override is not None
        else set(leer("select id from limpio.liquidacion")["id"])
    )
    medios_ok = set(leer(f"select id from {schema_padres}.medio_pago")["id"])

    lista_desc = []

    def _desc(mask, motivo):
        nonlocal df
        if mask.any():
            lista_desc.append(descartes(df.loc[mask], "liquidacion_detalle", motivo))
            df = df.loc[~mask].copy()

    _desc(~df["liquidacion_id"].isin(liq_ok), "liquidacion_id huerfano")
    _desc(df["medio_pago_id"].notna() & ~df["medio_pago_id"].isin(medios_ok), "medio_pago_id huerfano")
    _desc((df["concepto"] == "cobro") & df["medio_pago_id"].isna(), "cobro sin medio_pago_id")

    df_final = df[COLS_LIQUIDACION_DETALLE].copy()
    df_desc = pd.concat(lista_desc, ignore_index=True) if lista_desc else pd.DataFrame()

    assert n_sucio == len(df_final) + len(df_desc), (
        f"No cierra liquidacion_detalle: {n_sucio} != {len(df_final)} + {len(df_desc)}"
    )
    _anotar_descartes(resumen, "liquidacion_detalle", df_desc)
    resumen["liquidacion_detalle: filas cargadas"] = len(df_final)

    if not dry_run:
        copy_df(df_final, "liquidacion_detalle", schema="limpio")
        _guardar_auditoria(df_desc, None, dry_run)

    return df_final, df_desc


# ---------------------------------------------------------------------------
# 3. gasto
# ---------------------------------------------------------------------------

def limpiar_gasto(resumen, dry_run=False, liq_ids_override=None):
    df = leer("select * from sucio.gasto order by id")
    n_sucio = len(df)
    resumen["gasto: filas en sucio"] = n_sucio

    liq_ok = (
        set(liq_ids_override)
        if liq_ids_override is not None
        else set(leer("select id from limpio.liquidacion")["id"])
    )

    lista_desc = []

    def _desc(mask, motivo):
        nonlocal df
        if mask.any():
            lista_desc.append(descartes(df.loc[mask], "gasto", motivo))
            df = df.loc[~mask].copy()

    _desc(~df["liquidacion_id"].isin(liq_ok), "liquidacion_id huerfano")
    _desc(df["importe"].isna() | (df["importe"] < 0), "importe negativo o nulo")

    df_final = df[COLS_GASTO].copy()
    df_desc = pd.concat(lista_desc, ignore_index=True) if lista_desc else pd.DataFrame()

    assert n_sucio == len(df_final) + len(df_desc), (
        f"No cierra gasto: {n_sucio} != {len(df_final)} + {len(df_desc)}"
    )
    _anotar_descartes(resumen, "gasto", df_desc)
    resumen["gasto: filas cargadas"] = len(df_final)

    if not dry_run:
        copy_df(df_final, "gasto", schema="limpio")
        _guardar_auditoria(df_desc, None, dry_run)

    return df_final, df_desc


# ---------------------------------------------------------------------------
# 4. comprobante
# ---------------------------------------------------------------------------

def limpiar_comprobante(resumen, dry_run=False, usar_padres_sucio=False):
    schema_padres = "sucio" if usar_padres_sucio else "limpio"
    df = leer("select * from sucio.comprobante order by id")
    n_sucio = len(df)
    resumen["comprobante: filas en sucio"] = n_sucio

    clientes_ok = set(leer(f"select id from {schema_padres}.cliente")["id"])
    if usar_padres_sucio:
        pedidos_raw = leer(
            "select id, fecha_hora, fecha_entrega, importe_neto from sucio.pedido"
        )
        pedidos_raw["ped_fecha"] = parse_fecha(pedidos_raw["fecha_hora"])
        pedidos_raw["fecha_entrega"] = parse_fecha(pedidos_raw["fecha_entrega"])
        pedidos_raw.loc[fuera_de_rango(pedidos_raw["ped_fecha"]), "ped_fecha"] = pd.NaT
        pedidos_raw.loc[fuera_de_rango(pedidos_raw["fecha_entrega"]), "fecha_entrega"] = pd.NaT
        pedidos_raw["importe_neto"] = parse_monto(pedidos_raw["importe_neto"])
        pedidos_ok = pedidos_raw.set_index("id")[["ped_fecha", "fecha_entrega", "importe_neto"]]
        mapa_cli, mapa_ped = {}, {}
    else:
        pedidos_ok = leer(
            "select id, fecha_hora::date as ped_fecha, fecha_entrega, importe_neto "
            "from limpio.pedido"
        ).set_index("id")
        mapa_cli = _cargar_mapa("cliente")
        mapa_ped = _cargar_mapa("pedido")

    dev_por_comp = leer(
        "select comprobante_id, sum(importe) as sum_dev from sucio.devolucion group by 1"
    ).set_index("comprobante_id")["sum_dev"]
    rech_df = leer(
        "select pedido_id, sum(importe_rechazado) as sum_rech from sucio.rechazo group by 1"
    )
    if mapa_ped:
        rech_df["pedido_id"] = rech_df["pedido_id"].replace(mapa_ped)
    rech_por_ped = rech_df.groupby("pedido_id")["sum_rech"].sum()

    # 1. Normalización de categóricas
    tipo_raw = df["tipo"].astype("string")
    df["tipo"] = norm_texto(df["tipo"]).map(MAPA_TIPO_COMPROBANTE)
    resumen["comprobante: tipo normalizado (FCVTA/DVVTA)"] = int(
        (df["tipo"].notna() & (df["tipo"] != tipo_raw)).sum()
    )
    df["letra"] = norm_texto(df["letra"])
    df["condicion_venta"] = norm_texto(df["condicion_venta"]).str.lower()

    # 2. Parseo de fechas y montos
    fecha_orig = df["fecha"].copy()
    vto_orig = df["fecha_vencimiento"].copy()
    df["fecha"] = parse_fecha(df["fecha"])
    df["fecha_vencimiento"] = parse_fecha(df["fecha_vencimiento"])
    df["importe_total"] = parse_monto(df["importe_total"])

    df["_sana_origen"] = (
        df["fecha"].notna()
        & ~fuera_de_rango(df["fecha"])
        & df["importe_total"].notna()
        & (df["importe_total"] >= 0)
    )

    # 3. Remapeo de FKs de padres deduplicados
    if mapa_cli:
        resumen["comprobante: cliente_id remapeados"] = int(df["cliente_id"].isin(mapa_cli).sum())
        df["cliente_id"] = df["cliente_id"].replace(mapa_cli)
    if mapa_ped:
        resumen["comprobante: pedido_id remapeados"] = int(df["pedido_id"].isin(mapa_ped).sum())
        df["pedido_id"] = df["pedido_id"].replace(mapa_ped)

    # 4. Reparación de fechas fuera de rango / inválidas desde pedido
    ped_valido = df["pedido_id"].isin(pedidos_ok.index)
    fecha_ref_ped = df["pedido_id"].map(
        pedidos_ok["fecha_entrega"].fillna(pedidos_ok["ped_fecha"])
    )

    fecha_mala = df["fecha"].isna() | fuera_de_rango(df["fecha"])
    reparadas_fecha = 0
    for idx in df.index[fecha_mala & ped_valido]:
        nueva = _reparar_fecha_anio_corrupto(fecha_orig.at[idx], fecha_ref_ped.at[idx])
        if pd.notna(nueva):
            df.at[idx, "fecha"] = nueva
            reparadas_fecha += 1
    resumen["comprobante: fecha reparada desde pedido"] = reparadas_fecha

    vto_malo = fuera_de_rango(df["fecha_vencimiento"]) | (
        vto_orig.notna() & df["fecha_vencimiento"].isna()
    )
    reparadas_vto = 0
    for idx in df.index[vto_malo]:
        if pd.notna(df.at[idx, "fecha"]):
            nueva_vto = _reparar_fecha_anio_corrupto(
                vto_orig.at[idx], df.at[idx, "fecha"], permitir_salto_anio=True
            )
            if pd.notna(nueva_vto) and nueva_vto >= df.at[idx, "fecha"]:
                df.at[idx, "fecha_vencimiento"] = nueva_vto
                reparadas_vto += 1
            else:
                df.at[idx, "fecha_vencimiento"] = pd.NaT
    resumen["comprobante: fecha_vencimiento anio corrupto reparada"] = reparadas_vto

    # Completar fecha_vencimiento faltante: contado -> misma fecha; cta_cte -> plazo habitual del cliente
    vto_nulo = df["fecha_vencimiento"].isna() & df["fecha"].notna()
    if vto_nulo.any():
        es_contado = df["condicion_venta"] == "contado"
        df.loc[vto_nulo & es_contado, "fecha_vencimiento"] = df.loc[vto_nulo & es_contado, "fecha"]

        sanos_cc = df[
            ~es_contado
            & df["fecha_vencimiento"].notna()
            & df["fecha"].notna()
            & (df["fecha_vencimiento"] >= df["fecha"])
        ]
        if not sanos_cc.empty:
            plazos = (sanos_cc["fecha_vencimiento"] - sanos_cc["fecha"]).dt.days
            plazo_cli = plazos.groupby(sanos_cc["cliente_id"]).median().round()
            plazo_global = int(round(float(plazos.median())))
        else:
            plazo_cli = pd.Series(dtype="float64")
            plazo_global = 15

        faltan_cc = df["fecha_vencimiento"].isna() & ~es_contado & df["fecha"].notna()
        if faltan_cc.any():
            dias = df.loc[faltan_cc, "cliente_id"].map(plazo_cli).fillna(plazo_global).astype(int)
            df.loc[faltan_cc, "fecha_vencimiento"] = (
                df.loc[faltan_cc, "fecha"] + pd.to_timedelta(dias, unit="D")
            )
        resumen["comprobante: fecha_vencimiento nula completada"] = int(vto_nulo.sum())

    # 5. Reconstrucción de importe_total basura
    imp_falta = df["importe_total"].isna()
    rec_fc = imp_falta & (df["tipo"] == "FC") & ped_valido
    if rec_fc.any():
        df.loc[rec_fc, "importe_total"] = df.loc[rec_fc, "pedido_id"].map(
            pedidos_ok["importe_neto"]
        )
    resumen["comprobante: importe_total FC reconstruido desde pedido"] = int(
        df.loc[rec_fc, "importe_total"].notna().sum()
    )

    rec_nc = df["importe_total"].isna() & (df["tipo"] == "NC")
    if rec_nc.any():
        desde_dev = df.loc[rec_nc, "id"].map(dev_por_comp)
        desde_rech = df.loc[rec_nc, "pedido_id"].map(rech_por_ped)
        df.loc[rec_nc, "importe_total"] = desde_dev.fillna(desde_rech)
    resumen["comprobante: importe_total NC reconstruido desde dev/rechazo"] = int(
        df.loc[rec_nc, "importe_total"].notna().sum()
    )

    # 6. Descartes auditados
    lista_desc = []

    def _desc(mask, motivo):
        nonlocal df
        if mask.any():
            lista_desc.append(descartes(df.loc[mask], "comprobante", motivo))
            df = df.loc[~mask].copy()

    _desc(~df["cliente_id"].isin(clientes_ok), "cliente_id huerfano")
    _desc(
        df["pedido_id"].notna() & ~df["pedido_id"].isin(pedidos_ok.index),
        "pedido_id huerfano o de prueba",
    )
    _desc(df["tipo"].isna(), "tipo de comprobante invalido")
    _desc(
        ~df["condicion_venta"].isin(["contado", "cuenta_corriente"]),
        "condicion_venta invalida",
    )
    _desc(df["fecha"].isna() | fuera_de_rango(df["fecha"]), "fecha irrecuperable")
    _desc(df["importe_total"].isna() | (df["importe_total"] < 0), "importe_total irrecuperable")

    # 7. Deduplicación por UNIQUE (tipo, letra, punto_venta, numero)
    clave = ["tipo", "letra", "punto_venta", "numero"]
    df = df.sort_values(
        by=clave + ["_sana_origen", "id"],
        ascending=[True, True, True, True, False, True],
    )
    es_dup = df.duplicated(subset=clave, keep="first")

    ganadores = df.loc[~es_dup, clave + ["id"]].rename(columns={"id": "id_bueno"})
    dups = df.loc[es_dup, clave + ["id"]].rename(columns={"id": "id_viejo"})
    mapa_comp = dups.merge(ganadores, on=clave, how="left")[["id_viejo", "id_bueno"]]
    mapa_comp.insert(0, "entidad", "comprobante")

    df = df.loc[~es_dup].copy()

    df["fecha"] = df["fecha"].dt.date
    df["fecha_vencimiento"] = df["fecha_vencimiento"].dt.date
    df_final = df[COLS_COMPROBANTE].sort_values("id")
    df_desc = pd.concat(lista_desc, ignore_index=True) if lista_desc else pd.DataFrame()

    assert n_sucio == len(df_final) + len(df_desc) + len(mapa_comp), (
        f"No cierra comprobante: {n_sucio} != {len(df_final)} + {len(df_desc)} + {len(mapa_comp)}"
    )
    _anotar_descartes(resumen, "comprobante", df_desc)
    resumen["comprobante: duplicados mapeados"] = len(mapa_comp)
    resumen["comprobante: filas cargadas"] = len(df_final)

    if not dry_run:
        copy_df(df_final, "comprobante", schema="limpio")
        _guardar_auditoria(df_desc, mapa_comp, dry_run)

    return df_final, df_desc, mapa_comp


# ---------------------------------------------------------------------------
# 5. cobranza
# ---------------------------------------------------------------------------

def limpiar_cobranza(
    resumen,
    dry_run=False,
    usar_padres_sucio=False,
    liq_df_override=None,
    comp_df_override=None,
    mapa_comp_override=None,
):
    schema_padres = "sucio" if usar_padres_sucio else "limpio"
    df = leer("select * from sucio.cobranza order by id")
    n_sucio = len(df)
    resumen["cobranza: filas en sucio"] = n_sucio

    clientes_ok = set(leer(f"select id from {schema_padres}.cliente")["id"])
    medios_ok = set(leer(f"select id from {schema_padres}.medio_pago")["id"])
    usuarios_ok = set(leer(f"select id from {schema_padres}.usuario")["id"])

    if liq_df_override is not None:
        liq_fechas = liq_df_override.set_index("id")["fecha"]
    else:
        liq_fechas = leer("select id, fecha from limpio.liquidacion").set_index("id")["fecha"]

    if comp_df_override is not None:
        comp_ref = comp_df_override.set_index("id")[["fecha", "fecha_vencimiento"]]
    else:
        comp_ref = leer(
            "select id, fecha, fecha_vencimiento from limpio.comprobante"
        ).set_index("id")
    comp_fechas = comp_ref["fecha"]
    comp_vtos = comp_ref["fecha_vencimiento"]

    mapa_cli = {} if usar_padres_sucio else _cargar_mapa("cliente")
    if mapa_comp_override is not None:
        mapa_comp = dict(zip(mapa_comp_override["id_viejo"], mapa_comp_override["id_bueno"]))
    else:
        mapa_comp = _cargar_mapa("comprobante")

    imp_ref = leer(
        "select cobranza_id, min(comprobante_id) as comprobante_id, "
        "sum(importe_imputado) as importe_imputado "
        "from sucio.imputacion_cobranza group by 1"
    ).set_index("cobranza_id")

    fecha_orig = df["fecha"].copy()
    df["fecha"] = parse_fecha(df["fecha"])
    df["importe"] = parse_monto(df["importe"])

    df["_sana_origen"] = (
        df["fecha"].notna()
        & ~fuera_de_rango(df["fecha"])
        & df["importe"].notna()
        & (df["importe"] > 0)
    )

    imp_falta = df["importe"].isna()
    if imp_falta.any():
        df.loc[imp_falta, "importe"] = df.loc[imp_falta, "id"].map(imp_ref["importe_imputado"])
    resumen["cobranza: importe reconstruido desde imputacion"] = int(
        df.loc[imp_falta, "importe"].notna().sum()
    )

    if mapa_cli:
        resumen["cobranza: cliente_id remapeados"] = int(df["cliente_id"].isin(mapa_cli).sum())
        df["cliente_id"] = df["cliente_id"].replace(mapa_cli)

    df["_comp_id"] = df["id"].map(imp_ref["comprobante_id"])
    if mapa_comp:
        df["_comp_id"] = df["_comp_id"].replace(mapa_comp)

    fecha_mala = df["fecha"].isna() | fuera_de_rango(df["fecha"])
    reparadas_fecha = 0
    if fecha_mala.any():
        ref_liq = df["liquidacion_id"].map(liq_fechas)
        ref_comp = df["_comp_id"].map(comp_fechas)
        for idx in df.index[fecha_mala]:
            nueva = pd.NaT
            if pd.notna(ref_liq.at[idx]):
                nueva = _reparar_fecha_anio_corrupto(
                    fecha_orig.at[idx], ref_liq.at[idx], permitir_salto_anio=False
                )
            elif pd.notna(ref_comp.at[idx]):
                nueva = _reparar_fecha_anio_corrupto(
                    fecha_orig.at[idx], ref_comp.at[idx], permitir_salto_anio=True
                )
            if pd.notna(nueva):
                df.at[idx, "fecha"] = nueva
                reparadas_fecha += 1
    resumen["cobranza: fecha reparada desde liquidacion/comprobante"] = reparadas_fecha

    # 4b. Detectar y corregir fechas en formato estadounidense MM/DD/YYYY (ej. '01/03/2024' = 3 de enero)
    es_barra = fecha_orig.astype("string").str.strip().str.fullmatch(r"\d{2}/\d{2}/\d{4}").fillna(False)
    corregidas_mdy = 0
    if es_barra.any():
        ref_liq = df["liquidacion_id"].map(liq_fechas)
        ref_comp = df["_comp_id"].map(comp_fechas)
        ref_vto = df["_comp_id"].map(comp_vtos)
        # Fechas ya presentes en otras cobranzas del mismo comprobante (detecta par duplicado con ISO vs MM/DD/YYYY)
        fechas_por_comp = {}
        for cid, fval in zip(df.loc[~es_barra, "_comp_id"], df.loc[~es_barra, "fecha"]):
            if pd.notna(cid) and pd.notna(fval):
                fechas_por_comp.setdefault(cid, set()).add(pd.Timestamp(fval))

        for idx in df.index[es_barra]:
            s = str(fecha_orig.at[idx]).strip()
            p1, p2, anio_s = int(s[0:2]), int(s[3:5]), int(s[6:10])
            # Caso inequívoco: MM <= 12 y DD > 12 (parse_fecha como DD/MM devolvió NaT)
            if p1 <= 12 and p2 > 12:
                try:
                    df.at[idx, "fecha"] = pd.Timestamp(year=anio_s, month=p1, day=p2)
                    corregidas_mdy += 1
                except ValueError:
                    pass
                continue

            if p1 > 12 or p2 > 12 or p1 == p2 or pd.isna(df.at[idx, "fecha"]):
                continue

            d_dmy = pd.Timestamp(df.at[idx, "fecha"])  # YYYY-p2-p1
            try:
                d_mdy = pd.Timestamp(year=anio_s, month=p1, day=p2)
            except ValueError:
                continue

            cambiar = False
            cid = df.at[idx, "_comp_id"]
            l_ref = ref_liq.at[idx]
            c_ref = ref_comp.at[idx]
            v_ref = ref_vto.at[idx]

            if pd.notna(cid) and d_mdy in fechas_por_comp.get(cid, ()):
                cambiar = True
            elif pd.notna(l_ref):
                l_ts = pd.Timestamp(l_ref)
                if abs((d_dmy - l_ts).days) > 5 and abs((d_mdy - l_ts).days) <= 5:
                    cambiar = True
            elif pd.notna(c_ref):
                c_ts = pd.Timestamp(c_ref)
                v_ts = pd.Timestamp(v_ref) if pd.notna(v_ref) else c_ts + pd.Timedelta(days=15)
                if d_dmy < c_ts and d_mdy >= c_ts:
                    cambiar = True
                elif d_mdy >= c_ts and (abs((d_mdy - v_ts).days) + 14 < abs((d_dmy - v_ts).days)):
                    cambiar = True

            if cambiar:
                df.at[idx, "fecha"] = d_mdy
                corregidas_mdy += 1

    resumen["cobranza: fecha MM/DD/YYYY corregida a DD/MM/YYYY"] = corregidas_mdy

    lista_desc = []

    def _desc(mask, motivo):
        nonlocal df
        if mask.any():
            lista_desc.append(descartes(df.loc[mask], "cobranza", motivo))
            df = df.loc[~mask].copy()

    _desc(~df["cliente_id"].isin(clientes_ok), "cliente_id huerfano")
    _desc(
        df["liquidacion_id"].notna() & ~df["liquidacion_id"].isin(liq_fechas.index),
        "liquidacion_id huerfano",
    )
    _desc(~df["medio_pago_id"].isin(medios_ok), "medio_pago_id huerfano")
    _desc(df["usuario_id"].notna() & ~df["usuario_id"].isin(usuarios_ok), "usuario_id huerfano")
    _desc(df["fecha"].isna() | fuera_de_rango(df["fecha"]), "fecha irrecuperable")
    _desc(df["importe"].isna() | (df["importe"] <= 0), "importe nulo o <= 0 irrecuperable")

    df["_liq_key"] = df["liquidacion_id"].fillna(-1).astype("int64")
    df["_comp_key"] = df["_comp_id"].fillna(-1).astype("int64")
    clave = ["cliente_id", "_liq_key", "fecha", "importe", "medio_pago_id", "_comp_key"]

    df = df.sort_values(
        by=clave + ["_sana_origen", "id"],
        ascending=[True, True, True, True, True, True, False, True],
    )
    es_dup = df.duplicated(subset=clave, keep="first")

    ganadores = df.loc[~es_dup, clave + ["id"]].rename(columns={"id": "id_bueno"})
    dups = df.loc[es_dup, clave + ["id"]].rename(columns={"id": "id_viejo"})
    mapa_cob = dups.merge(ganadores, on=clave, how="left")[["id_viejo", "id_bueno"]]
    mapa_cob.insert(0, "entidad", "cobranza")

    df = df.loc[~es_dup].copy()

    df["fecha"] = df["fecha"].dt.date
    df_final = df[COLS_COBRANZA].sort_values("id")
    df_desc = pd.concat(lista_desc, ignore_index=True) if lista_desc else pd.DataFrame()

    assert n_sucio == len(df_final) + len(df_desc) + len(mapa_cob), (
        f"No cierra cobranza: {n_sucio} != {len(df_final)} + {len(df_desc)} + {len(mapa_cob)}"
    )
    _anotar_descartes(resumen, "cobranza", df_desc)
    resumen["cobranza: duplicados mapeados"] = len(mapa_cob)
    resumen["cobranza: filas cargadas"] = len(df_final)

    if not dry_run:
        copy_df(df_final, "cobranza", schema="limpio")
        _guardar_auditoria(df_desc, mapa_cob, dry_run)

    return df_final, df_desc, mapa_cob


# ---------------------------------------------------------------------------
# 6. imputacion_cobranza
# ---------------------------------------------------------------------------

def limpiar_imputacion_cobranza(
    resumen,
    dry_run=False,
    cob_ids_override=None,
    comp_ids_override=None,
    mapa_cob_override=None,
    mapa_comp_override=None,
):
    df = leer("select * from sucio.imputacion_cobranza order by cobranza_id, comprobante_id")
    n_sucio = len(df)
    resumen["imputacion_cobranza: filas en sucio"] = n_sucio

    cob_ok = (
        set(cob_ids_override)
        if cob_ids_override is not None
        else set(leer("select id from limpio.cobranza")["id"])
    )
    comp_ok = (
        set(comp_ids_override)
        if comp_ids_override is not None
        else set(leer("select id from limpio.comprobante")["id"])
    )

    if mapa_cob_override is not None:
        mapa_cob = dict(zip(mapa_cob_override["id_viejo"], mapa_cob_override["id_bueno"]))
    else:
        mapa_cob = _cargar_mapa("cobranza")

    if mapa_comp_override is not None:
        mapa_comp = dict(zip(mapa_comp_override["id_viejo"], mapa_comp_override["id_bueno"]))
    else:
        mapa_comp = _cargar_mapa("comprobante")

    df["_reg_id"] = df["cobranza_id"].astype("string") + ":" + df["comprobante_id"].astype("string")

    if mapa_cob:
        resumen["imputacion_cobranza: cobranza_id remapeados"] = int(
            df["cobranza_id"].isin(mapa_cob).sum()
        )
        df["cobranza_id"] = df["cobranza_id"].replace(mapa_cob)
    if mapa_comp:
        resumen["imputacion_cobranza: comprobante_id remapeados"] = int(
            df["comprobante_id"].isin(mapa_comp).sum()
        )
        df["comprobante_id"] = df["comprobante_id"].replace(mapa_comp)

    lista_desc = []

    def _desc(mask, motivo):
        nonlocal df
        if mask.any():
            lista_desc.append(
                descartes(df.loc[mask], "imputacion_cobranza", motivo, id_col="_reg_id")
            )
            df = df.loc[~mask].copy()

    _desc(~df["comprobante_id"].isin(comp_ok), "comprobante_id huerfano")
    _desc(~df["cobranza_id"].isin(cob_ok), "cobranza_id huerfano")
    _desc(df["importe_imputado"].isna() | (df["importe_imputado"] <= 0), "importe_imputado <= 0")

    es_colision = df.duplicated(subset=["cobranza_id", "comprobante_id"], keep="first")
    if es_colision.any():
        lista_desc.append(
            descartes(
                df.loc[es_colision],
                "imputacion_cobranza",
                "duplicado tras remapear cobranza/comprobante",
                id_col="_reg_id",
            )
        )
        df = df.loc[~es_colision].copy()

    df_final = df[COLS_IMPUTACION].sort_values(["cobranza_id", "comprobante_id"])
    df_desc = pd.concat(lista_desc, ignore_index=True) if lista_desc else pd.DataFrame()

    assert n_sucio == len(df_final) + len(df_desc), (
        f"No cierra imputacion_cobranza: {n_sucio} != {len(df_final)} + {len(df_desc)}"
    )
    _anotar_descartes(resumen, "imputacion_cobranza", df_desc)
    resumen["imputacion_cobranza: filas cargadas"] = len(df_final)

    if not dry_run:
        copy_df(df_final, "imputacion_cobranza", schema="limpio")
        _guardar_auditoria(df_desc, None, dry_run)

    return df_final, df_desc


# ---------------------------------------------------------------------------
# 7. rechazo
# ---------------------------------------------------------------------------

def limpiar_rechazo(resumen, dry_run=False, usar_padres_sucio=False):
    schema_padres = "sucio" if usar_padres_sucio else "limpio"
    df = leer("select * from sucio.rechazo order by id")
    n_sucio = len(df)
    resumen["rechazo: filas en sucio"] = n_sucio

    clientes_ok = set(leer(f"select id from {schema_padres}.cliente")["id"])
    pedidos_ok = set(leer(f"select id from {schema_padres}.pedido")["id"])
    cargas_ok = set(leer(f"select id from {schema_padres}.carga")["id"])

    mapa_cli = {} if usar_padres_sucio else _cargar_mapa("cliente")
    mapa_ped = {} if usar_padres_sucio else _cargar_mapa("pedido")

    if mapa_cli:
        n_rem_cli = int(df["cliente_id"].isin(mapa_cli).sum())
        if n_rem_cli:
            resumen["rechazo: cliente_id remapeados"] = n_rem_cli
        df["cliente_id"] = df["cliente_id"].replace(mapa_cli)

    if mapa_ped:
        n_rem_ped = int(df["pedido_id"].isin(mapa_ped).sum())
        if n_rem_ped:
            resumen["rechazo: pedido_id remapeados"] = n_rem_ped
        df["pedido_id"] = df["pedido_id"].replace(mapa_ped)

    df["tipo"] = norm_texto(df["tipo"]).str.lower()

    motivo_orig = df["motivo"].astype("string")
    motivo_norm = norm_texto(motivo_orig, sin_acentos=False)
    resumen["rechazo: motivo normalizado"] = int(
        (motivo_norm.fillna("") != motivo_orig.fillna("")).sum()
    )
    df["motivo"] = motivo_norm

    df.loc[df["carga_id"].notna() & ~df["carga_id"].isin(cargas_ok), "carga_id"] = pd.NA

    lista_desc = []

    def _desc(mask, motivo):
        nonlocal df
        if mask.any():
            lista_desc.append(descartes(df.loc[mask], "rechazo", motivo))
            df = df.loc[~mask].copy()

    _desc(~df["pedido_id"].isin(pedidos_ok), "pedido_id huerfano o descartado")
    _desc(~df["cliente_id"].isin(clientes_ok), "cliente_id huerfano")
    _desc(~df["tipo"].isin(["total", "parcial"]), "tipo de rechazo invalido")
    _desc(df["importe_rechazado"].isna() | (df["importe_rechazado"] < 0), "importe_rechazado invalido")

    df_final = df[COLS_RECHAZO].sort_values("id")
    df_desc = pd.concat(lista_desc, ignore_index=True) if lista_desc else pd.DataFrame()

    assert n_sucio == len(df_final) + len(df_desc), (
        f"No cierra rechazo: {n_sucio} != {len(df_final)} + {len(df_desc)}"
    )
    _anotar_descartes(resumen, "rechazo", df_desc)
    resumen["rechazo: filas cargadas"] = len(df_final)

    if not dry_run:
        copy_df(df_final, "rechazo", schema="limpio")
        _guardar_auditoria(df_desc, None, dry_run)

    return df_final, df_desc


# ---------------------------------------------------------------------------
# 8. devolucion
# ---------------------------------------------------------------------------

def limpiar_devolucion(
    resumen,
    dry_run=False,
    usar_padres_sucio=False,
    comp_ids_override=None,
    mapa_comp_override=None,
):
    schema_padres = "sucio" if usar_padres_sucio else "limpio"
    df = leer("select * from sucio.devolucion order by id")
    n_sucio = len(df)
    resumen["devolucion: filas en sucio"] = n_sucio

    pedidos_ok = set(leer(f"select id from {schema_padres}.pedido")["id"])
    productos_ok = set(leer(f"select id from {schema_padres}.producto")["id"])
    comp_ok = (
        set(comp_ids_override)
        if comp_ids_override is not None
        else set(leer("select id from limpio.comprobante")["id"])
    )

    mapa_ped = {} if usar_padres_sucio else _cargar_mapa("pedido")
    mapa_prod = {} if usar_padres_sucio else _cargar_mapa("producto")
    if mapa_comp_override is not None:
        mapa_comp = dict(zip(mapa_comp_override["id_viejo"], mapa_comp_override["id_bueno"]))
    else:
        mapa_comp = _cargar_mapa("comprobante")

    if mapa_ped:
        n_rem_ped = int(df["pedido_id"].isin(mapa_ped).sum())
        if n_rem_ped:
            resumen["devolucion: pedido_id remapeados"] = n_rem_ped
        df["pedido_id"] = df["pedido_id"].replace(mapa_ped)

    if mapa_comp:
        n_rem_comp = int(df["comprobante_id"].isin(mapa_comp).sum())
        if n_rem_comp:
            resumen["devolucion: comprobante_id remapeados"] = n_rem_comp
        df["comprobante_id"] = df["comprobante_id"].replace(mapa_comp)

    if mapa_prod:
        n_rem_prod = int(df["producto_id"].isin(mapa_prod).sum())
        if n_rem_prod:
            resumen["devolucion: producto_id remapeados"] = n_rem_prod
        df["producto_id"] = df["producto_id"].replace(mapa_prod)

    df["motivo"] = norm_texto(df["motivo"].astype("string"), sin_acentos=False)

    # FKs opcionales individualmente, pero al menos una tiene que ser válida (CHECK del DDL)
    df.loc[df["pedido_id"].notna() & ~df["pedido_id"].isin(pedidos_ok), "pedido_id"] = pd.NA
    df.loc[df["comprobante_id"].notna() & ~df["comprobante_id"].isin(comp_ok), "comprobante_id"] = pd.NA

    lista_desc = []

    def _desc(mask, motivo):
        nonlocal df
        if mask.any():
            lista_desc.append(descartes(df.loc[mask], "devolucion", motivo))
            df = df.loc[~mask].copy()

    _desc(
        df["pedido_id"].isna() & df["comprobante_id"].isna(),
        "pedido_id y comprobante_id huerfanos o descartados",
    )
    _desc(~df["producto_id"].isin(productos_ok), "producto_id huerfano")
    _desc(df["cantidad_unidades"].isna() | (df["cantidad_unidades"] <= 0), "cantidad_unidades <= 0")
    _desc(df["importe"].isna() | (df["importe"] < 0), "importe negativo o nulo")

    resumen["devolucion: importe = 0 (conservadas)"] = int((df["importe"] == 0).sum())

    df_final = df[COLS_DEVOLUCION].sort_values("id")
    df_desc = pd.concat(lista_desc, ignore_index=True) if lista_desc else pd.DataFrame()

    assert n_sucio == len(df_final) + len(df_desc), (
        f"No cierra devolucion: {n_sucio} != {len(df_final)} + {len(df_desc)}"
    )
    _anotar_descartes(resumen, "devolucion", df_desc)
    resumen["devolucion: filas cargadas"] = len(df_final)

    if not dry_run:
        copy_df(df_final, "devolucion", schema="limpio")
        _guardar_auditoria(df_desc, None, dry_run)

    return df_final, df_desc


# ---------------------------------------------------------------------------
# Bloque completo
# ---------------------------------------------------------------------------

def limpiar(dry_run=False, usar_padres_sucio=False, forzar=False):
    """Limpia y carga las 8 tablas del bloque financiero. Devuelve el resumen de filas."""
    if not usar_padres_sucio:
        _exigir_padres_cargados()

    if not dry_run:
        vaciar(forzar=forzar)

    resumen = {}

    df_liq, _ = limpiar_liquidacion(
        resumen, dry_run=dry_run, usar_padres_sucio=usar_padres_sucio
    )
    liq_ids = df_liq["id"] if dry_run else None

    limpiar_liquidacion_detalle(
        resumen,
        dry_run=dry_run,
        usar_padres_sucio=usar_padres_sucio,
        liq_ids_override=liq_ids,
    )
    limpiar_gasto(resumen, dry_run=dry_run, liq_ids_override=liq_ids)

    df_comp, _, mapa_comp = limpiar_comprobante(
        resumen, dry_run=dry_run, usar_padres_sucio=usar_padres_sucio
    )

    df_cob, _, mapa_cob = limpiar_cobranza(
        resumen,
        dry_run=dry_run,
        usar_padres_sucio=usar_padres_sucio,
        liq_df_override=df_liq if dry_run else None,
        comp_df_override=df_comp if dry_run else None,
        mapa_comp_override=mapa_comp if dry_run else None,
    )

    limpiar_imputacion_cobranza(
        resumen,
        dry_run=dry_run,
        cob_ids_override=df_cob["id"] if dry_run else None,
        comp_ids_override=df_comp["id"] if dry_run else None,
        mapa_cob_override=mapa_cob if dry_run else None,
        mapa_comp_override=mapa_comp if dry_run else None,
    )

    limpiar_rechazo(
        resumen, dry_run=dry_run, usar_padres_sucio=usar_padres_sucio
    )
    limpiar_devolucion(
        resumen,
        dry_run=dry_run,
        usar_padres_sucio=usar_padres_sucio,
        comp_ids_override=df_comp["id"] if dry_run else None,
        mapa_comp_override=mapa_comp if dry_run else None,
    )

    if not dry_run:
        for tabla in TABLAS_CON_ID:
            _ajustar_identidad(tabla)

    return resumen


# Alias de compatibilidad
limpiar_financiero = limpiar


def _imprimir(resumen, dry_run=False):
    ancho = max(len(k) for k in resumen)
    modo = " (DRY-RUN: no se escribió nada en RDS)" if dry_run else ""
    print(f"\nResumen Financiero{modo} — números para docs/decisiones_limpieza.md:")
    for clave, valor in resumen.items():
        numero = f"{valor:,}".replace(",", ".")
        print(f"  {clave:<{ancho}}  {numero:>10}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Limpieza del bloque financiero (8 tablas)")
    parser.add_argument("--dry-run", action="store_true", help="No escribe nada en RDS")
    parser.add_argument(
        "--padres-sucio",
        action="store_true",
        help="Solo para pruebas: lee padres externos desde `sucio` en vez de `limpio`",
    )
    parser.add_argument(
        "--forzar",
        action="store_true",
        help="Vaciar aunque haya tablas hijas con datos",
    )
    args = parser.parse_args()
    try:
        res = limpiar(
            dry_run=args.dry_run,
            usar_padres_sucio=args.padres_sucio,
            forzar=args.forzar,
        )
        _imprimir(res, dry_run=args.dry_run)
    except RuntimeError as error:
        sys.exit(f"\n{error}")
