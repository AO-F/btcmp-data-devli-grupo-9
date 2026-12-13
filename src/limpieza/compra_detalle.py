"""
Limpieza de detalles de compra.

- Conserva los registros originales.
- Remapea productos mediante el mapa de equivalencias.
- Valida compras, productos, cantidades y costos.
"""

from src.db import leer
from src.limpieza.producto import MAPA_PRODUCTOS


COLUMNAS = [
    "id",
    "compra_id",
    "producto_id",
    "cantidad_unidades",
    "costo_unitario",
]


def preparar_compra_detalle(df):
    """Prepara los detalles de compra para la tabla limpia."""
    faltantes = set(COLUMNAS) - set(df.columns)
    if faltantes:
        raise ValueError(
            f"Faltan columnas en compra_detalle: {sorted(faltantes)}"
        )

    resultado = df[COLUMNAS].copy()

    if resultado["id"].isna().any():
        raise ValueError("Hay detalles sin ID.")

    if resultado["id"].duplicated().any():
        raise ValueError("Hay IDs de detalle duplicados.")

    if resultado[["compra_id", "producto_id"]].isna().any().any():
        raise ValueError("Hay detalles sin compra o producto.")

    if resultado["cantidad_unidades"].isna().any():
        raise ValueError("Hay cantidades nulas.")

    if (resultado["cantidad_unidades"] <= 0).any():
        raise ValueError("Hay cantidades no positivas.")

    if resultado["costo_unitario"].isna().any():
        raise ValueError("Hay costos unitarios nulos.")

    if (resultado["costo_unitario"] <= 0).any():
        raise ValueError("Hay costos unitarios no positivos.")

    resultado["producto_id"] = (
        resultado["producto_id"].replace(MAPA_PRODUCTOS)
    )

    return resultado.reset_index(drop=True)


def obtener_compra_detalle_origen():
    """Obtiene los detalles originales sin modificar la RDS."""
    return leer("""
        SELECT
            id,
            compra_id,
            producto_id,
            cantidad_unidades,
            costo_unitario
        FROM sucio.compra_detalle
        ORDER BY id;
    """)
