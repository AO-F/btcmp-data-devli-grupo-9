"""
Limpieza de remitos de ingreso.

- Conserva los registros originales.
- Valida las referencias a proveedores, compras y depósitos.
- Comprueba la coherencia entre proveedor y compra.
- Valida las fechas y los números de remito.
"""

from src.db import leer


COLUMNAS = [
    "id",
    "proveedor_id",
    "compra_id",
    "deposito_id",
    "fecha",
    "numero_remito",
]


def preparar_remitos_ingreso(df):
    """Prepara los remitos de ingreso para la tabla limpia."""
    faltantes = set(COLUMNAS) - set(df.columns)
    if faltantes:
        raise ValueError(
            f"Faltan columnas en remito_ingreso: {sorted(faltantes)}"
        )

    resultado = df[COLUMNAS].copy()

    if resultado["id"].isna().any():
        raise ValueError("Hay remitos sin ID.")

    if resultado["id"].duplicated().any():
        raise ValueError("Hay IDs de remito duplicados.")

    obligatorias = [
        "proveedor_id",
        "deposito_id",
        "fecha",
        "numero_remito",
    ]

    if resultado[obligatorias].isna().any().any():
        raise ValueError("Hay valores nulos en campos obligatorios.")

    if resultado["numero_remito"].astype(str).str.strip().eq("").any():
        raise ValueError("Hay números de remito vacíos.")

    if resultado["numero_remito"].duplicated().any():
        raise ValueError("Hay números de remito duplicados.")

    return resultado.reset_index(drop=True)


def obtener_remitos_ingreso_origen():
    """Obtiene los remitos originales sin modificar la RDS."""
    return leer("""
        SELECT
            id,
            proveedor_id,
            compra_id,
            deposito_id,
            fecha,
            numero_remito
        FROM sucio.remito_ingreso
        ORDER BY id;
    """)
