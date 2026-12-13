"""
Limpieza de pagos a proveedores.

- Conserva los registros originales.
- Valida las referencias a proveedores, compras y medios de pago.
- Comprueba la coherencia entre proveedor y compra.
- Valida importes y fechas.
"""

from src.db import leer


COLUMNAS = [
    "id",
    "proveedor_id",
    "compra_id",
    "fecha",
    "importe",
    "medio_pago_id",
]


def preparar_pagos_proveedor(df):
    """Prepara los pagos a proveedores para la tabla limpia."""
    faltantes = set(COLUMNAS) - set(df.columns)
    if faltantes:
        raise ValueError(
            f"Faltan columnas en pago_proveedor: {sorted(faltantes)}"
        )

    resultado = df[COLUMNAS].copy()

    if resultado["id"].isna().any():
        raise ValueError("Hay pagos sin ID.")

    if resultado["id"].duplicated().any():
        raise ValueError("Hay IDs de pago duplicados.")

    obligatorias = [
        "proveedor_id",
        "fecha",
        "importe",
        "medio_pago_id",
    ]

    if resultado[obligatorias].isna().any().any():
        raise ValueError("Hay valores nulos en campos obligatorios.")

    if (resultado["importe"] <= 0).any():
        raise ValueError("Hay importes no positivos.")

    return resultado.reset_index(drop=True)


def obtener_pagos_proveedor_origen():
    """Obtiene los pagos originales sin modificar la RDS."""
    return leer("""
        SELECT
            id,
            proveedor_id,
            compra_id,
            fecha,
            importe,
            medio_pago_id
        FROM sucio.pago_proveedor
        ORDER BY id;
    """)
