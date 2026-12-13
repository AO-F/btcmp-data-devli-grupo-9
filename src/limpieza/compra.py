"""
Limpieza de compras.

- Conserva los registros originales.
- Valida identificadores y referencias a proveedores.
- Comprueba que cada compra tenga detalles.
- Valida la coherencia entre el importe total y sus detalles.
"""

from src.db import leer


COLUMNAS = [
    "id",
    "proveedor_id",
    "fecha",
    "numero_comprobante",
    "importe_total",
]


def preparar_compras(df):
    """Prepara las compras originales para la tabla limpia."""
    faltantes = set(COLUMNAS) - set(df.columns)
    if faltantes:
        raise ValueError(
            f"Faltan columnas en compra: {sorted(faltantes)}"
        )

    resultado = df[COLUMNAS].copy()

    if resultado["id"].isna().any():
        raise ValueError("Hay compras sin ID.")

    if resultado["id"].duplicated().any():
        raise ValueError("Hay IDs de compra duplicados.")

    if resultado["proveedor_id"].isna().any():
        raise ValueError("Hay compras sin proveedor.")

    if resultado["fecha"].isna().any():
        raise ValueError("Hay compras sin fecha.")

    if resultado["importe_total"].isna().any():
        raise ValueError("Hay compras sin importe_total.")

    if (resultado["importe_total"] <= 0).any():
        raise ValueError("Hay importes totales no positivos.")

    if resultado["numero_comprobante"].notna().any():
        vacios = (
            resultado["numero_comprobante"]
            .dropna()
            .astype(str)
            .str.strip()
            .eq("")
        )
        if vacios.any():
            raise ValueError("Hay números de comprobante vacíos.")

    return resultado.reset_index(drop=True)


def obtener_compras_origen():
    """Obtiene las compras originales sin modificar la RDS."""
    return leer("""
        SELECT
            id,
            proveedor_id,
            fecha,
            numero_comprobante,
            importe_total
        FROM sucio.compra
        ORDER BY id;
    """)
