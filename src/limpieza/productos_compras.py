"""Orquestador del bloque 2: productos, catálogo y compras (`sucio` -> `limpio`).

Envuelve los 12 módulos individuales de `src/limpieza/` y realiza la escritura real en
`limpio` (con `COPY`) y en `auditoria.mapa_duplicados`, respetando el orden de claves
foráneas:
    familia_producto, marca, proveedor, producto (+ comodín 'DESCONOCIDO'),
    precio_producto, bonificacion, deposito, compra, compra_detalle,
    remito_ingreso, remito_detalle, pago_proveedor

Requiere que el bloque 1 (`maestros_comerciales`) ya haya cargado `sucursal`,
`lista_precios` y `medio_pago`.

Uso desde la raíz del repo:
    python src/limpieza/productos_compras.py
    python src/limpieza/productos_compras.py --forzar
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

_SRC_DIR = Path(__file__).resolve().parent.parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from db import conectar, copy_df, ejecutar, leer  # noqa: E402
from limpieza.bonificacion import obtener_bonificaciones_origen, preparar_bonificaciones  # noqa: E402
from limpieza.compra import obtener_compras_origen, preparar_compras  # noqa: E402
from limpieza.compra_detalle import obtener_compra_detalle_origen, preparar_compra_detalle  # noqa: E402
from limpieza.deposito import obtener_depositos_origen, preparar_depositos  # noqa: E402
from limpieza.familia_producto import obtener_familias_origen, preparar_familias  # noqa: E402
from limpieza.marca import obtener_marcas_origen, preparar_marcas  # noqa: E402
from limpieza.pago_proveedor import obtener_pagos_proveedor_origen, preparar_pagos_proveedor  # noqa: E402
from limpieza.precio_producto import (  # noqa: E402
    obtener_precios_producto_origen,
    preparar_precios_producto,
)
from limpieza.producto import obtener_productos_origen, preparar_productos  # noqa: E402
from limpieza.proveedor import obtener_proveedores_origen, preparar_proveedores  # noqa: E402
from limpieza.remito_detalle import obtener_remito_detalle_origen, preparar_remito_detalle  # noqa: E402
from limpieza.remito_ingreso import obtener_remitos_ingreso_origen, preparar_remitos_ingreso  # noqa: E402

TABLAS = [
    "familia_producto",
    "marca",
    "proveedor",
    "producto",
    "precio_producto",
    "bonificacion",
    "deposito",
    "compra",
    "compra_detalle",
    "remito_ingreso",
    "remito_detalle",
    "pago_proveedor",
]

ENTIDADES_MAPA = ["familia_producto", "marca", "producto"]
PADRES_EXTERNOS = ["sucursal", "lista_precios", "medio_pago"]


def _exigir_padres():
    vacias = [
        t for t in PADRES_EXTERNOS
        if not leer(f"select exists (select 1 from limpio.{t}) as hay").loc[0, "hay"]
    ]
    if vacias:
        raise RuntimeError(
            f"Faltan cargar tablas padre en limpio: {', '.join(vacias)}. "
            "Correr maestros_comerciales.py primero."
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
            "No se vació nada. Estas tablas de otros bloques dependen de Productos y compras "
            "y tienen datos:\n"
            f"{detalle}\n"
            "Avisar al equipo y volver a correr con --forzar."
        )

    with conectar() as con:
        con.execute(f"truncate {', '.join(f'limpio.{t}' for t in TABLAS)} cascade")
        con.execute("delete from auditoria.descartes where tabla = any(%s)", (TABLAS,))
        con.execute(
            "delete from auditoria.mapa_duplicados where entidad = any(%s)",
            (ENTIDADES_MAPA,),
        )


def _ajustar_identidades():
    for tabla in TABLAS:
        ejecutar(
            f"select setval(pg_get_serial_sequence('limpio.{tabla}', 'id'), "
            f"coalesce((select max(id) from limpio.{tabla}), 1), "
            f"(select count(*) > 0 from limpio.{tabla}))"
        )


def _agregar_producto_desconocido(df_prod, max_id_origen):
    """Agrega el producto comodín 'DESCONOCIDO' (sin inventar familia/marca/proveedor)
    para reasignar los renglones de `pedido_detalle` con `producto_id` huérfano.
    """
    nuevo_id = int(max_id_origen) + 1
    comodin = pd.DataFrame([
        {
            "id": nuevo_id,
            "codigo": "DESCONOCIDO",
            "descripcion": "DESCONOCIDO",
            "familia_id": pd.NA,
            "marca_id": pd.NA,
            "proveedor_id": pd.NA,
            "costo": None,
            "peso_kg": None,
            "unidades_por_bulto": 1,
            "bultos_por_pallet": pd.NA,
            "activo": False,
        }
    ])
    out = pd.concat([df_prod, comodin], ignore_index=True)
    for col in ("id", "familia_id", "marca_id", "proveedor_id", "unidades_por_bulto", "bultos_por_pallet"):
        out[col] = out[col].astype("Int64")
    return out, nuevo_id


def limpiar(forzar=False):
    _exigir_padres()
    vaciar(forzar=forzar)
    resumen = {}

    # 1. familia_producto
    fam_orig = obtener_familias_origen()
    fam_limpia, mapa_fam = preparar_familias(fam_orig)
    resumen["familia_producto: cargadas"] = copy_df(fam_limpia, "familia_producto")
    resumen["familia_producto: duplicadas mapeadas"] = copy_df(
        mapa_fam, "mapa_duplicados", schema="auditoria"
    )

    # 2. marca
    mar_orig = obtener_marcas_origen()
    mar_limpia, mapa_mar = preparar_marcas(mar_orig)
    resumen["marca: cargadas"] = copy_df(mar_limpia, "marca")
    resumen["marca: duplicadas mapeadas"] = copy_df(
        mapa_mar, "mapa_duplicados", schema="auditoria"
    )

    # 3. proveedor
    prov_limpio = preparar_proveedores(obtener_proveedores_origen())
    resumen["proveedor: cargadas"] = copy_df(prov_limpio, "proveedor")

    # 4. producto (+ comodín DESCONOCIDO)
    prod_orig = obtener_productos_origen()
    prod_limpio, mapa_prod = preparar_productos(prod_orig)
    prod_limpio, id_desc = _agregar_producto_desconocido(prod_limpio, prod_orig["id"].max())
    resumen["producto: cargadas (incl. comodín DESCONOCIDO)"] = copy_df(prod_limpio, "producto")
    resumen["producto: id comodín DESCONOCIDO"] = id_desc
    resumen["producto: duplicados mapeados"] = copy_df(
        mapa_prod, "mapa_duplicados", schema="auditoria"
    )

    # 5–12. Resto del bloque en orden de dependencias
    pasos = [
        ("precio_producto", obtener_precios_producto_origen, preparar_precios_producto),
        ("bonificacion", obtener_bonificaciones_origen, preparar_bonificaciones),
        ("deposito", obtener_depositos_origen, preparar_depositos),
        ("compra", obtener_compras_origen, preparar_compras),
        ("compra_detalle", obtener_compra_detalle_origen, preparar_compra_detalle),
        ("remito_ingreso", obtener_remitos_ingreso_origen, preparar_remitos_ingreso),
        ("remito_detalle", obtener_remito_detalle_origen, preparar_remito_detalle),
        ("pago_proveedor", obtener_pagos_proveedor_origen, preparar_pagos_proveedor),
    ]
    for tabla, fn_origen, fn_prep in pasos:
        df_limpio = fn_prep(fn_origen())
        resumen[f"{tabla}: cargadas"] = copy_df(df_limpio, tabla)

    _ajustar_identidades()
    return resumen


def _imprimir(resumen):
    ancho = max(len(k) for k in resumen)
    print("\nResumen Productos y compras:")
    for clave, valor in resumen.items():
        numero = f"{valor:,}".replace(",", ".")
        print(f"  {clave:<{ancho}}  {numero:>10}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Limpieza de Productos y compras (12 tablas)")
    parser.add_argument("--forzar", action="store_true", help="Vaciar aunque haya tablas hijas con datos")
    args = parser.parse_args()
    try:
        _imprimir(limpiar(forzar=args.forzar))
    except RuntimeError as error:
        sys.exit(f"\n{error}")

