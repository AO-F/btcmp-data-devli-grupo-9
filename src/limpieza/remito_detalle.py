"""
Limpieza de detalles de remito.

- Conserva los registros originales.
- Remapea productos mediante el mapa de equivalencias.
- Valida remitos, productos y cantidades.
"""

from src.db import leer
from src.limpieza.producto import MAPA_PRODUCTOS


COLUMNAS = [
    "id",
    "remito_ingreso_id",
    "producto_id",
    "cantidad_unidades",
]


def preparar_remito_detalle(df):
    """Prepara los detalles de remito para la tabla limpia."""
    faltantes = set(COLUMNAS) - set(df.columns)
    if faltantes:
        raise ValueError(
            f"Faltan columnas en remito_detalle: {sorted(faltantes)}"
        )

    resultado = df[COLUMNAS].copy()

    if resultado["id"].isna().any():
        raise ValueError("Hay detalles de remito sin ID.")

    if resultado["id"].duplicated().any():
        raise ValueError("Hay IDs de detalle de remito duplicados.")

    obligatorias = [
        "remito_ingreso_id",
        "producto_id",
        "cantidad_unidades",
    ]

    if resultado[obligatorias].isna().any().any():
        raise ValueError("Hay valores nulos en campos obligatorios.")

    if (resultado["cantidad_unidades"] <= 0).any():
        raise ValueError("Hay cantidades no positivas.")

    resultado["producto_id"] = (
        resultado["producto_id"].replace(MAPA_PRODUCTOS)
    )

    return resultado.reset_index(drop=True)


def obtener_remito_detalle_origen():
    """Obtiene los detalles originales sin modificar la RDS."""
    return leer("""
        SELECT
            id,
            remito_ingreso_id,
            producto_id,
            cantidad_unidades
        FROM sucio.remito_detalle
        ORDER BY id;
    """)
