"""Limpieza del bloque 4: logística y stock (versión corregida).

Tablas: reparto, carga, carga_detalle, descarga, descarga_detalle, rechazo,
devolucion, stock, movimiento_stock.
Decisiones: docs/decisiones_limpieza_logistica.md (1 a 7).

Tipos verificados en sucio: los importes, cantidades y fechas ya son numeric/date,
así que no hace falta convertirlos. La normalización se aplica solo a los textos
con variantes: movimiento_stock.tipo y reparto.vehiculo.

SCHEMAS: por defecto usa sucio, limpio y auditoria (la base real). Para probar en una
muestra aislada, exportar antes de correr:
    LIMPIEZA_SCHEMA_SUCIO=sucio_prueba
    LIMPIEZA_SCHEMA_LIMPIO=limpio_prueba
    LIMPIEZA_SCHEMA_AUDITORIA=auditoria_prueba

ATENCIÓN: sin esas variables, esto escribe en limpio y borra auditoria.anomalias /
auditoria.descartes del bloque. La base es compartida: no correrlo así sin avisar al equipo.

Uso (desde src/, con .env cargado):  python limpieza_logistica_corregida.py
"""
import os

import pandas as pd

from db import copy_df, ejecutar, leer, leer_por_bloques
from utils import descartes, norm_texto

SCHEMA_SUCIO = os.environ.get("LIMPIEZA_SCHEMA_SUCIO", "sucio")
SCHEMA_LIMPIO = os.environ.get("LIMPIEZA_SCHEMA_LIMPIO", "limpio")
SCHEMA_AUDITORIA = os.environ.get("LIMPIEZA_SCHEMA_AUDITORIA", "auditoria")

TIPOS_MOV = ["ingreso_compra", "carga", "descarga", "devolucion", "ajuste", "transferencia"]
VEHICULO_NO_VALIDO = "DEPOSITO (RETIRA CLIENTE)"   # decisión 7
FECHA_CORTE_DW = pd.Timestamp("2025-12-31")         # decisión 3

TABLAS_BLOQUE = ["reparto", "carga", "carga_detalle", "descarga", "descarga_detalle",
                 "rechazo", "devolucion", "stock", "movimiento_stock"]
ORDEN = ["reparto", "carga", "carga_detalle", "descarga", "descarga_detalle",
         "rechazo", "devolucion", "stock"]          # movimiento_stock va aparte, por bloques
COLUMNAS_ANOM = ["tabla", "registro_id", "columna", "regla"]


def normalizar_tipo(serie):
    """'CARGA', 'Ingreso_compra', ' ajuste ' -> 'carga', 'ingreso_compra', 'ajuste'.
    Sin acentos, espacios ni guiones se reemplazan por guion bajo (por las dudas)."""
    s = norm_texto(serie, sin_acentos=True)
    return s.str.lower().str.replace(r"[\s\-]+", "_", regex=True).str.strip("_")


def _anom(tabla, ids, columna, regla):
    """Filas que entran a limpio y quedan registradas para revisión."""
    return pd.DataFrame({
        "tabla": tabla,
        "registro_id": pd.Series(list(ids)).astype("string").values,
        "columna": columna,
        "regla": regla,
    })


def _vacia():
    return pd.DataFrame(columns=COLUMNAS_ANOM)


# ---------------------------------------------------------------------
# Limpieza por tabla
# ---------------------------------------------------------------------

def limpiar_reparto(df):
    out = df.copy()

    # Decisión 3: fecha posterior al corte del DW se mantiene y se anota.
    fechas = pd.to_datetime(out["fecha"])
    fuera = fechas > FECHA_CORTE_DW
    anom_fecha = _anom("reparto", out.loc[fuera, "id"], "fecha",
                       "fecha posterior al corte del DW (decisión 3)")

    # Decisión 7: vehiculo "DEPOSITO (RETIRA CLIENTE)" pasa a nulo y se anota.
    veh = norm_texto(out["vehiculo"], sin_acentos=True)
    no_veh = veh.eq(VEHICULO_NO_VALIDO).fillna(False).astype(bool)
    anom_veh = _anom("reparto", out.loc[no_veh, "id"], "vehiculo",
                     "vehiculo no es un vehículo: pasa a nulo (decisión 7)")
    out.loc[no_veh, "vehiculo"] = None

    return out, pd.concat([anom_fecha, anom_veh], ignore_index=True)


def limpiar_carga(df):
    # Decisión 5: importe_total 0 se mantiene y se anota.
    cero = df["importe_total"] == 0
    return df.copy(), _anom("carga", df.loc[cero, "id"], "importe_total",
                            "importe_total 0 (decisión 5)")


def limpiar_descarga_detalle(df, cargado):
    """cargado: una fila por (descarga_id, producto_id) con la cantidad cargada total."""
    m = df.merge(cargado, on=["descarga_id", "producto_id"], how="left")
    # Decisión 4: retorno mayor a lo cargado se mantiene y se anota.
    exceso = m["cantidad_retornada"] > m["cantidad_unidades"]
    anom = _anom("descarga_detalle", m.loc[exceso, "id"], "cantidad_retornada",
                 "retorno mayor a lo cargado (decisión 4)")
    return df.copy(), anom


def limpiar_devolucion(df):
    # Decisión 6: importe 0 se mantiene y se anota.
    cero = df["importe"] == 0
    return df.copy(), _anom("devolucion", df.loc[cero, "id"], "importe",
                            "importe 0 (decisión 6)")


def limpiar_rechazo(df):
    """Decisión 8: motivo se normaliza (mayúsculas, un solo espacio). No se descarta
    ninguna fila. Se cuenta cuántas cambian de forma, sin anotarlas como anomalías."""
    out = df.copy()
    original = out["motivo"].astype("string")
    normal = norm_texto(original, sin_acentos=False)
    cambian = (normal.fillna("") != original.fillna("")).sum()
    out["motivo"] = normal
    print(f"rechazo: {cambian} filas cambian de forma en motivo (decisión 8)")
    return out, _vacia()


def limpiar_movimiento_bloque(df):
    """Decisión 1: tipo fuera de catálogo va a descartes.
    Decisión 2: carga_id nulo se mantiene (no se toca)."""
    tipo_raw = df["tipo"].astype("string")
    tipo = normalizar_tipo(tipo_raw)
    valido = tipo.isin(TIPOS_MOV).fillna(False).astype(bool)

    out = df[valido].copy()
    out["tipo"] = tipo[valido]

    desc = descartes(df[~valido], "movimiento_stock", "tipo fuera de catálogo")
    desc["detalle"] = tipo_raw[~valido].values
    return out, desc


# ---------------------------------------------------------------------
# Corrida
# ---------------------------------------------------------------------

def _reiniciar_auditoria():
    """Borra lo anterior de este bloque para que la corrida sea reproducible."""
    a = SCHEMA_AUDITORIA
    ejecutar(
        f"create table if not exists {a}.anomalias ("
        " id bigserial primary key, tabla text, registro_id text,"
        " columna text, regla text, creado_en timestamptz default now())"
    )
    ejecutar(f"delete from {a}.anomalias where tabla = any(%(t)s)", {"t": TABLAS_BLOQUE})
    ejecutar(f"delete from {a}.descartes where tabla = 'movimiento_stock'")


def correr():
    s, l, a = SCHEMA_SUCIO, SCHEMA_LIMPIO, SCHEMA_AUDITORIA
    print(f"Leyendo de {s}, escribiendo en {l}, auditoría en {a}")
    _reiniciar_auditoria()

    cargado = leer(
        f"select d.id as descarga_id, cd.producto_id, "
        f"sum(cd.cantidad_unidades) as cantidad_unidades "
        f"from {s}.descarga d join {s}.carga_detalle cd on cd.carga_id = d.carga_id "
        f"group by d.id, cd.producto_id"
    )
    tablas = {t: leer(f"select * from {s}.{t}") for t in ORDEN}

    limpios = {
        "reparto": limpiar_reparto(tablas["reparto"]),
        "carga": limpiar_carga(tablas["carga"]),
        "carga_detalle": (tablas["carga_detalle"].copy(), _vacia()),
        "descarga": (tablas["descarga"].copy(), _vacia()),
        "descarga_detalle": limpiar_descarga_detalle(tablas["descarga_detalle"], cargado),
        "rechazo": limpiar_rechazo(tablas["rechazo"]),
        "devolucion": limpiar_devolucion(tablas["devolucion"]),
        "stock": (tablas["stock"].copy(), _vacia()),
    }

    anomalias = []
    for t in ORDEN:                                  # en orden de claves foráneas
        df_limpio, anom = limpios[t]
        copy_df(df_limpio, t, schema=l)
        anomalias.append(anom)
        print(f"{t}: {len(df_limpio)} filas, anomalías {len(anom)}")

    # movimiento_stock: por bloques
    n_mov = n_desc = 0
    for bloque in leer_por_bloques("movimiento_stock", schema=s, tamano=200_000):
        limpio, desc = limpiar_movimiento_bloque(bloque)
        copy_df(limpio, "movimiento_stock", schema=l)
        copy_df(desc, "descartes", schema=a)
        n_mov += len(limpio)
        n_desc += len(desc)
    print(f"movimiento_stock: {n_mov} filas, descartes {n_desc}")

    anom_total = pd.concat(anomalias, ignore_index=True)
    copy_df(anom_total, "anomalias", schema=a)
    print(anom_total.groupby(["tabla", "regla"]).size())
    return anom_total


if __name__ == "__main__":
    correr()
