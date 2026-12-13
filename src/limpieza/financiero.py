"""Limpieza del bloque financiero (sucio -> limpio):
  1. liquidacion
  2. liquidacion_detalle
  3. gasto
  4. comprobante
  5. cobranza
  6. imputacion_cobranza

Todas las decisiones están respaldadas por consultas en RDS y documentadas en
`04_conclusiones_y_decisiones.md`.

Uso desde la raíz del repo (una vez copiado a `src/limpieza/financiero.py`):
  # Probar sin escribir nada en RDS (usando padres de `sucio` si aún no se corrió maestros/pedidos):
  python -m src.limpieza.financiero --dry-run --padres-sucio

  # Probar sin escribir nada contra los padres reales ya cargados en `limpio`:
  python -m src.limpieza.financiero --dry-run

  # Ejecutar carga real en `limpio` y `auditoria`:
  python -m src.limpieza.financiero
"""

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

# Permite importar `db` y `utils` tanto si se corre como módulo o script suelto
_SRC_DIR = Path(__file__).resolve().parent.parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from db import copy_df, leer
from utils import (
    FORMATOS_FECHA,
    descartes,
    fuera_de_rango,
    norm_texto,
    parse_fecha,
    parse_monto,
)

FORMATOS_FECHA_EXT = FORMATOS_FECHA + ["%d%m%Y"]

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


# --------------------------------------------------------------------------- helpers

def _cargar_mapa(entidad):
    df_m = leer(
        "select id_viejo, id_bueno from auditoria.mapa_duplicados where entidad = %(e)s",
        {"e": entidad},
    )
    return dict(zip(df_m["id_viejo"], df_m["id_bueno"]))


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


# --------------------------------------------------------------------------- 1. liquidacion

def limpiar_liquidacion(dry_run=False, usar_padres_sucio=False):
    schema_padres = "sucio" if usar_padres_sucio else "limpio"
    df = leer("select * from sucio.liquidacion order by id")
    n_sucio = len(df)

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

    assert n_sucio == len(df_final) + len(df_desc)
    print(f"[liquidacion] sucio={n_sucio} | limpio={len(df_final)} | descartes={len(df_desc)}")

    if not dry_run:
        copy_df(df_final, "liquidacion", schema="limpio")
        _guardar_auditoria(df_desc, None, dry_run)

    return df_final, df_desc


# --------------------------------------------------------------------------- 2. liquidacion_detalle

def limpiar_liquidacion_detalle(dry_run=False, usar_padres_sucio=False, liq_ids_override=None):
    schema_padres = "sucio" if usar_padres_sucio else "limpio"
    df = leer("select * from sucio.liquidacion_detalle order by id")
    n_sucio = len(df)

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

    assert n_sucio == len(df_final) + len(df_desc)
    print(
        f"[liquidacion_detalle] sucio={n_sucio} | limpio={len(df_final)} | descartes={len(df_desc)}"
    )

    if not dry_run:
        copy_df(df_final, "liquidacion_detalle", schema="limpio")
        _guardar_auditoria(df_desc, None, dry_run)

    return df_final, df_desc


# --------------------------------------------------------------------------- 3. gasto

def limpiar_gasto(dry_run=False, liq_ids_override=None):
    df = leer("select * from sucio.gasto order by id")
    n_sucio = len(df)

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

    assert n_sucio == len(df_final) + len(df_desc)
    print(f"[gasto] sucio={n_sucio} | limpio={len(df_final)} | descartes={len(df_desc)}")

    if not dry_run:
        copy_df(df_final, "gasto", schema="limpio")
        _guardar_auditoria(df_desc, None, dry_run)

    return df_final, df_desc


# --------------------------------------------------------------------------- 4. comprobante

def limpiar_comprobante(dry_run=False, usar_padres_sucio=False):
    schema_padres = "sucio" if usar_padres_sucio else "limpio"
    df = leer("select * from sucio.comprobante order by id")
    n_sucio = len(df)

    clientes_ok = set(leer(f"select id from {schema_padres}.cliente")["id"])
    if usar_padres_sucio:
        pedidos_raw = leer(
            "select id, fecha_hora, fecha_entrega, importe_neto from sucio.pedido"
        )
        pedidos_raw["ped_fecha"] = parse_fecha(pedidos_raw["fecha_hora"], FORMATOS_FECHA_EXT)
        pedidos_raw["fecha_entrega"] = parse_fecha(pedidos_raw["fecha_entrega"], FORMATOS_FECHA_EXT)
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

    # Respaldo para reconstruir NC con importe_total basura
    dev_por_comp = leer(
        "select comprobante_id, sum(importe) as sum_dev from sucio.devolucion group by 1"
    ).set_index("comprobante_id")["sum_dev"]
    rech_por_ped = leer(
        "select pedido_id, sum(importe_rechazado) as sum_rech from sucio.rechazo group by 1"
    ).set_index("pedido_id")["sum_rech"]

    # 1. Normalización de categóricas
    df["tipo"] = norm_texto(df["tipo"]).map(MAPA_TIPO_COMPROBANTE)
    df["letra"] = norm_texto(df["letra"])
    df["condicion_venta"] = norm_texto(df["condicion_venta"]).str.lower()

    # 2. Parseo de fechas y montos (guardando texto original para reparar años corruptos)
    fecha_orig = df["fecha"].copy()
    vto_orig = df["fecha_vencimiento"].copy()
    df["fecha"] = parse_fecha(df["fecha"], FORMATOS_FECHA_EXT)
    df["fecha_vencimiento"] = parse_fecha(df["fecha_vencimiento"], FORMATOS_FECHA_EXT)
    df["importe_total"] = parse_monto(df["importe_total"])

    df["_sana_origen"] = (
        df["fecha"].notna()
        & ~fuera_de_rango(df["fecha"])
        & df["importe_total"].notna()
        & (df["importe_total"] >= 0)
    )

    # 3. Remapeo de FKs de padres deduplicados
    if mapa_cli:
        df["cliente_id"] = df["cliente_id"].replace(mapa_cli)
    if mapa_ped:
        df["pedido_id"] = df["pedido_id"].replace(mapa_ped)

    # 4. Reconstrucción de fechas fuera de rango / inválidas desde pedido
    ped_valido = df["pedido_id"].isin(pedidos_ok.index)
    fecha_ref_ped = df["pedido_id"].map(
        pedidos_ok["fecha_entrega"].fillna(pedidos_ok["ped_fecha"])
    )

    fecha_mala = df["fecha"].isna() | fuera_de_rango(df["fecha"])
    for idx in df.index[fecha_mala & ped_valido]:
        df.at[idx, "fecha"] = _reparar_fecha_anio_corrupto(
            fecha_orig.at[idx], fecha_ref_ped.at[idx]
        )

    # fecha_vencimiento fuera de rango (nullable): en contado = fecha; en cta cte = NaT
    vto_malo = fuera_de_rango(df["fecha_vencimiento"]) | (
        vto_orig.notna() & df["fecha_vencimiento"].isna()
    )
    if vto_malo.any():
        es_contado = df["condicion_venta"] == "contado"
        df.loc[vto_malo & es_contado, "fecha_vencimiento"] = df.loc[
            vto_malo & es_contado, "fecha"
        ]
        df.loc[vto_malo & ~es_contado, "fecha_vencimiento"] = pd.NaT

    # 5. Reconstrucción de importe_total basura (769 filas)
    imp_falta = df["importe_total"].isna()
    # 5a. FC -> desde pedido.importe_neto (99,53 % coincidencia verificada)
    rec_fc = imp_falta & (df["tipo"] == "FC") & ped_valido
    if rec_fc.any():
        df.loc[rec_fc, "importe_total"] = df.loc[rec_fc, "pedido_id"].map(
            pedidos_ok["importe_neto"]
        )
    # 5b. NC -> desde sum(devolucion.importe), fallback sum(rechazo.importe_rechazado)
    rec_nc = df["importe_total"].isna() & (df["tipo"] == "NC")
    if rec_nc.any():
        desde_dev = df.loc[rec_nc, "id"].map(dev_por_comp)
        desde_rech = df.loc[rec_nc, "pedido_id"].map(rech_por_ped)
        df.loc[rec_nc, "importe_total"] = desde_dev.fillna(desde_rech)

    # 6. Descartes auditados
    lista_desc = []

    def _desc(mask, motivo):
        nonlocal df
        if mask.any():
            lista_desc.append(descartes(df.loc[mask], "comprobante", motivo))
            df = df.loc[~mask].copy()

    _desc(~df["cliente_id"].isin(clientes_ok), "cliente_id huerfano")
    _desc(df["pedido_id"].notna() & ~df["pedido_id"].isin(pedidos_ok.index), "pedido_id huerfano o de prueba")
    _desc(df["tipo"].isna(), "tipo de comprobante invalido")
    _desc(~df["condicion_venta"].isin(["contado", "cuenta_corriente"]), "condicion_venta invalida")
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
    print(
        f"[comprobante] sucio={n_sucio} | limpio={len(df_final)} | "
        f"descartes={len(df_desc)} | duplicados={len(mapa_comp)}"
    )

    if not dry_run:
        copy_df(df_final, "comprobante", schema="limpio")
        _guardar_auditoria(df_desc, mapa_comp, dry_run)

    return df_final, df_desc, mapa_comp


# --------------------------------------------------------------------------- 5. cobranza

def limpiar_cobranza(
    dry_run=False,
    usar_padres_sucio=False,
    liq_df_override=None,
    comp_df_override=None,
    mapa_comp_override=None,
):
    schema_padres = "sucio" if usar_padres_sucio else "limpio"
    df = leer("select * from sucio.cobranza order by id")
    n_sucio = len(df)

    clientes_ok = set(leer(f"select id from {schema_padres}.cliente")["id"])
    medios_ok = set(leer(f"select id from {schema_padres}.medio_pago")["id"])
    usuarios_ok = set(leer(f"select id from {schema_padres}.usuario")["id"])

    if liq_df_override is not None:
        liq_fechas = liq_df_override.set_index("id")["fecha"]
    else:
        liq_fechas = leer("select id, fecha from limpio.liquidacion").set_index("id")["fecha"]

    if comp_df_override is not None:
        comp_fechas = comp_df_override.set_index("id")["fecha"]
    else:
        comp_fechas = leer("select id, fecha from limpio.comprobante").set_index("id")["fecha"]

    mapa_cli = {} if usar_padres_sucio else _cargar_mapa("cliente")
    if mapa_comp_override is not None:
        mapa_comp = dict(zip(mapa_comp_override["id_viejo"], mapa_comp_override["id_bueno"]))
    else:
        mapa_comp = _cargar_mapa("comprobante")

    # Respaldo 1:1 en sucio.imputacion_cobranza (100 % coincidencia verificada)
    imp_ref = leer(
        "select cobranza_id, min(comprobante_id) as comprobante_id, "
        "sum(importe_imputado) as importe_imputado "
        "from sucio.imputacion_cobranza group by 1"
    ).set_index("cobranza_id")

    # 1. Parseo de fecha e importe
    fecha_orig = df["fecha"].copy()
    df["fecha"] = parse_fecha(df["fecha"], FORMATOS_FECHA_EXT)
    df["importe"] = parse_monto(df["importe"])

    df["_sana_origen"] = (
        df["fecha"].notna()
        & ~fuera_de_rango(df["fecha"])
        & df["importe"].notna()
        & (df["importe"] > 0)
    )

    # 2. Reconstruir los 572 importes basura desde imputacion_cobranza.importe_imputado
    imp_falta = df["importe"].isna()
    if imp_falta.any():
        df.loc[imp_falta, "importe"] = df.loc[imp_falta, "id"].map(imp_ref["importe_imputado"])

    # 3. Remapear cliente_id y obtener comprobante_id remapeado (para fecha y deduplicación)
    if mapa_cli:
        df["cliente_id"] = df["cliente_id"].replace(mapa_cli)

    df["_comp_id"] = df["id"].map(imp_ref["comprobante_id"])
    if mapa_comp:
        df["_comp_id"] = df["_comp_id"].replace(mapa_comp)

    # 4. Reparar las 88 fechas con año corrupto usando liquidacion.fecha (fallback comprobante.fecha)
    fecha_mala = df["fecha"].isna() | fuera_de_rango(df["fecha"])
    if fecha_mala.any():
        ref_liq = df["liquidacion_id"].map(liq_fechas)
        ref_comp = df["_comp_id"].map(comp_fechas)
        for idx in df.index[fecha_mala]:
            if pd.notna(ref_liq.at[idx]):
                df.at[idx, "fecha"] = _reparar_fecha_anio_corrupto(
                    fecha_orig.at[idx], ref_liq.at[idx], permitir_salto_anio=False
                )
            elif pd.notna(ref_comp.at[idx]):
                df.at[idx, "fecha"] = _reparar_fecha_anio_corrupto(
                    fecha_orig.at[idx], ref_comp.at[idx], permitir_salto_anio=True
                )

    # 5. Descartes auditados
    lista_desc = []

    def _desc(mask, motivo):
        nonlocal df
        if mask.any():
            lista_desc.append(descartes(df.loc[mask], "cobranza", motivo))
            df = df.loc[~mask].copy()

    _desc(~df["cliente_id"].isin(clientes_ok), "cliente_id huerfano")
    _desc(df["liquidacion_id"].notna() & ~df["liquidacion_id"].isin(liq_fechas.index), "liquidacion_id huerfano")
    _desc(~df["medio_pago_id"].isin(medios_ok), "medio_pago_id huerfano")
    _desc(df["usuario_id"].notna() & ~df["usuario_id"].isin(usuarios_ok), "usuario_id huerfano")
    _desc(df["fecha"].isna() | fuera_de_rango(df["fecha"]), "fecha irrecuperable")
    _desc(df["importe"].isna() | (df["importe"] <= 0), "importe nulo o <= 0 irrecuperable")

    # 6. Deduplicación de duplicados reales (conservando cuotas legítimas en fechas distintas)
    #    Agrupa por (cliente, liquidacion, fecha, importe, medio_pago, comprobante_id)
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
    print(
        f"[cobranza] sucio={n_sucio} | limpio={len(df_final)} | "
        f"descartes={len(df_desc)} | duplicados={len(mapa_cob)}"
    )

    if not dry_run:
        copy_df(df_final, "cobranza", schema="limpio")
        _guardar_auditoria(df_desc, mapa_cob, dry_run)

    return df_final, df_desc, mapa_cob


# --------------------------------------------------------------------------- 6. imputacion_cobranza

def limpiar_imputacion_cobranza(
    dry_run=False,
    cob_ids_override=None,
    comp_ids_override=None,
    mapa_cob_override=None,
    mapa_comp_override=None,
):
    df = leer("select * from sucio.imputacion_cobranza order by cobranza_id, comprobante_id")
    n_sucio = len(df)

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

    # Identificador legible para auditoria.descartes (PK compuesta)
    df["_reg_id"] = df["cobranza_id"].astype("string") + ":" + df["comprobante_id"].astype("string")

    # 1. Remapear FKs de cobranza y comprobante deduplicados
    if mapa_cob:
        df["cobranza_id"] = df["cobranza_id"].replace(mapa_cob)
    if mapa_comp:
        df["comprobante_id"] = df["comprobante_id"].replace(mapa_comp)

    # 2. Descartes por huérfanos o importe <= 0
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

    # 3. Colisiones de PK (cobranza_id, comprobante_id) tras remapear duplicados
    es_colision = df.duplicated(subset=["cobranza_id", "comprobante_id"], keep="first")
    n_colisiones = int(es_colision.sum())
    if n_colisiones:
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
    print(
        f"[imputacion_cobranza] sucio={n_sucio} | limpio={len(df_final)} | "
        f"descartes={len(df_desc)} (incl. {n_colisiones} colisiones de duplicados)"
    )

    if not dry_run:
        copy_df(df_final, "imputacion_cobranza", schema="limpio")
        _guardar_auditoria(df_desc, None, dry_run)

    return df_final, df_desc


# --------------------------------------------------------------------------- orquestador del bloque

def limpiar_financiero(dry_run=False, usar_padres_sucio=False):
    df_liq, _ = limpiar_liquidacion(dry_run=dry_run, usar_padres_sucio=usar_padres_sucio)
    liq_ids = df_liq["id"] if dry_run else None

    limpiar_liquidacion_detalle(
        dry_run=dry_run, usar_padres_sucio=usar_padres_sucio, liq_ids_override=liq_ids
    )
    limpiar_gasto(dry_run=dry_run, liq_ids_override=liq_ids)

    df_comp, _, mapa_comp = limpiar_comprobante(
        dry_run=dry_run, usar_padres_sucio=usar_padres_sucio
    )

    df_cob, _, mapa_cob = limpiar_cobranza(
        dry_run=dry_run,
        usar_padres_sucio=usar_padres_sucio,
        liq_df_override=df_liq if dry_run else None,
        comp_df_override=df_comp if dry_run else None,
        mapa_comp_override=mapa_comp if dry_run else None,
    )

    limpiar_imputacion_cobranza(
        dry_run=dry_run,
        cob_ids_override=df_cob["id"] if dry_run else None,
        comp_ids_override=df_comp["id"] if dry_run else None,
        mapa_cob_override=mapa_cob if dry_run else None,
        mapa_comp_override=mapa_comp if dry_run else None,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Limpieza del bloque financiero (6 tablas)")
    parser.add_argument("--dry-run", action="store_true", help="No escribe nada en RDS")
    parser.add_argument(
        "--padres-sucio",
        action="store_true",
        help="Solo para pruebas: lee padres externos desde `sucio` en vez de `limpio`",
    )
    args = parser.parse_args()
    limpiar_financiero(dry_run=args.dry_run, usar_padres_sucio=args.padres_sucio)

