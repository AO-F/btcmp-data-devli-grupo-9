"""
Limpieza de bonificaciones.

- Conserva los registros y los valores opcionales nulos.
- Remapea productos duplicados a sus IDs canónicos.
- Valida identificadores, porcentajes y vigencias.
"""

from src.db import leer
from src.limpieza.producto import MAPA_PRODUCTOS


COLUMNAS = [
    "id",
    "producto_id",
    "porcentaje_maximo",
    "cantidad_minima",
    "condiciones",
    "vigencia_desde",
    "vigencia_hasta",
]


def preparar_bonificaciones(df):
    """Prepara las bonificaciones originales para la tabla limpia."""
    faltantes = set(COLUMNAS) - set(df.columns)
    if faltantes:
        raise ValueError(
            f"Faltan columnas en bonificacion: {sorted(faltantes)}"
        )

    resultado = df[COLUMNAS].copy()

    if resultado["id"].isna().any():
        raise ValueError("Hay bonificaciones sin ID.")

    if resultado["id"].duplicated().any():
        raise ValueError("Hay IDs de bonificacion duplicados.")

    if resultado["producto_id"].isna().any():
        raise ValueError("Hay bonificaciones sin producto_id.")

    if resultado["porcentaje_maximo"].isna().any():
        raise ValueError("Hay bonificaciones sin porcentaje_maximo.")

    if (resultado["porcentaje_maximo"] <= 0).any():
        raise ValueError("Hay porcentajes máximos no positivos.")

    # Unifica las referencias a productos duplicados.
    resultado["producto_id"] = (
        resultado["producto_id"].replace(MAPA_PRODUCTOS)
    )

    # Comprueba que las vigencias no estén invertidas.
    invertidas = (
        resultado["vigencia_hasta"].notna()
        & resultado["vigencia_desde"].notna()
        & (
            resultado["vigencia_hasta"]
            < resultado["vigencia_desde"]
        )
    )

    if invertidas.any():
        ids = resultado.loc[invertidas, "id"].tolist()
        raise ValueError(f"Hay vigencias invertidas en bonificaciones: {ids}")

    return resultado.reset_index(drop=True)


def obtener_bonificaciones_origen():
    """Obtiene las bonificaciones originales sin modificar la RDS."""
    return leer("""
        SELECT
            id,
            producto_id,
            porcentaje_maximo,
            cantidad_minima,
            condiciones,
            vigencia_desde,
            vigencia_hasta
        FROM sucio.bonificacion
        ORDER BY id;
    """)
