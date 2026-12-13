"""
Limpieza de depósitos.

- Conserva los dos depósitos originales.
- Mantiene sus IDs y referencias a sucursales.
- Valida descripciones, ubicaciones y claves foráneas.
"""

from src.db import leer


COLUMNAS = ["id", "descripcion", "ubicacion", "sucursal_id"]


def preparar_depositos(df):
    """Prepara los depósitos originales para la tabla limpia."""
    faltantes = set(COLUMNAS) - set(df.columns)
    if faltantes:
        raise ValueError(
            f"Faltan columnas en deposito: {sorted(faltantes)}"
        )

    resultado = df[COLUMNAS].copy()

    if resultado["id"].isna().any():
        raise ValueError("Hay depósitos sin ID.")

    if resultado["id"].duplicated().any():
        raise ValueError("Hay IDs de depósitos duplicados.")

    if resultado["descripcion"].isna().any():
        raise ValueError("Hay depósitos sin descripción.")

    if resultado["descripcion"].astype(str).str.strip().eq("").any():
        raise ValueError("Hay descripciones vacías.")

    if resultado["descripcion"].duplicated().any():
        raise ValueError("Hay descripciones de depósitos duplicadas.")

    return resultado.reset_index(drop=True)


def obtener_depositos_origen():
    """Obtiene los depósitos originales sin modificar la RDS."""
    return leer("""
        SELECT id, descripcion, ubicacion, sucursal_id
        FROM sucio.deposito
        ORDER BY id;
    """)


def validar_sucursales_referenciadas():
    """Comprueba que las sucursales referenciadas existan."""
    return leer("""
        SELECT
            d.id AS deposito_id,
            d.sucursal_id,
            s.id AS sucursal_existente
        FROM sucio.deposito d
        LEFT JOIN sucio.sucursal s
            ON s.id = d.sucursal_id
        ORDER BY d.id;
    """)
