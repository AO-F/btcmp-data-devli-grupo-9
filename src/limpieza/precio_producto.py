"""
Limpieza de precios de productos.

- Conserva los registros originales.
- Remapea productos mediante el mapa de equivalencias.
- Conserva las vigencias finales nulas.
- Valida precios, fechas y unicidad de las claves.
"""

from src.db import leer
from src.limpieza.producto import MAPA_PRODUCTOS


COLUMNAS = [
    "id",
    "producto_id",
    "lista_precios_id",
    "precio_unitario",
    "precio_bulto",
    "vigencia_desde",
    "vigencia_hasta",
]


def preparar_precios_producto(df):
    """Prepara los precios originales para la tabla limpia."""
    faltantes = set(COLUMNAS) - set(df.columns)
    if faltantes:
        raise ValueError(
            f"Faltan columnas en precio_producto: {sorted(faltantes)}"
        )

    resultado = df[COLUMNAS].copy()

    if resultado["id"].isna().any():
        raise ValueError("Hay precios sin ID.")

    if resultado["id"].duplicated().any():
        raise ValueError("Hay IDs de precios duplicados.")

    obligatorias = [
        "producto_id",
        "lista_precios_id",
        "precio_unitario",
        "vigencia_desde",
    ]

    if resultado[obligatorias].isna().any().any():
        raise ValueError("Hay valores nulos en campos obligatorios.")

    if (resultado["precio_unitario"] <= 0).any():
        raise ValueError("Hay precios unitarios no positivos.")

    invalidos_bulto = (
        resultado["precio_bulto"].notna()
        & (resultado["precio_bulto"] <= 0)
    )
    if invalidos_bulto.any():
        raise ValueError("Hay precios por bulto no positivos.")

    invertidas = (
        resultado["vigencia_hasta"].notna()
        & (
            resultado["vigencia_hasta"]
            < resultado["vigencia_desde"]
        )
    )
    if invertidas.any():
        raise ValueError("Hay vigencias invertidas.")

    resultado["producto_id"] = (
        resultado["producto_id"].replace(MAPA_PRODUCTOS)
    )

    clave = [
        "producto_id",
        "lista_precios_id",
        "vigencia_desde",
    ]

    if resultado.duplicated(subset=clave).any():
        raise ValueError(
            "Hay colisiones en la clave UNIQUE "
            "(producto_id, lista_precios_id, vigencia_desde)."
        )

    return resultado.reset_index(drop=True)


def obtener_precios_producto_origen():
    """Obtiene los precios originales sin modificar la RDS."""
    return leer("""
        SELECT
            id,
            producto_id,
            lista_precios_id,
            precio_unitario,
            precio_bulto,
            vigencia_desde,
            vigencia_hasta
        FROM sucio.precio_producto
        ORDER BY id;
    """)
