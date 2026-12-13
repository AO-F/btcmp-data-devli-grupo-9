"""
Limpieza de proveedores.

- Conserva los registros originales.
- Valida identificadores y datos comerciales.
- Comprueba unicidad de códigos, razones sociales y CUIT.
- Valida el formato de CUIT y los plazos de pago.
"""

from src.db import leer


COLUMNAS = [
    "id",
    "codigo",
    "razon_social",
    "cuit",
    "plazo_pago_dias",
    "condiciones_comerciales",
]


def preparar_proveedores(df):
    """Prepara los proveedores originales para la tabla limpia."""
    faltantes = set(COLUMNAS) - set(df.columns)
    if faltantes:
        raise ValueError(
            f"Faltan columnas en proveedor: {sorted(faltantes)}"
        )

    resultado = df[COLUMNAS].copy()

    if resultado["id"].isna().any():
        raise ValueError("Hay proveedores sin ID.")

    if resultado["id"].duplicated().any():
        raise ValueError("Hay IDs de proveedores duplicados.")

    obligatorias = ["codigo", "razon_social"]

    if resultado[obligatorias].isna().any().any():
        raise ValueError("Hay proveedores sin código o razón social.")

    for columna in obligatorias:
        vacios = resultado[columna].astype(str).str.strip().eq("")
        if vacios.any():
            raise ValueError(f"Hay valores vacíos en {columna}.")

    if resultado["codigo"].duplicated().any():
        raise ValueError("Hay códigos de proveedor duplicados.")

    razones = resultado["razon_social"].astype(str).str.strip().str.upper()
    if razones.duplicated().any():
        raise ValueError("Hay razones sociales duplicadas.")

    if resultado["cuit"].isna().any():
        raise ValueError("Hay proveedores sin CUIT.")

    cuit = resultado["cuit"].astype(str).str.strip()

    if not cuit.str.fullmatch(r"\d{2}-\d{8}-\d").all():
        raise ValueError("Hay CUIT con formato inválido.")

    if cuit.duplicated().any():
        raise ValueError("Hay CUIT duplicados.")

    if resultado["plazo_pago_dias"].notna().any():
        invalidos = resultado["plazo_pago_dias"].notna() & (
            resultado["plazo_pago_dias"] <= 0
        )
        if invalidos.any():
            raise ValueError("Hay plazos de pago no positivos.")

    return resultado.reset_index(drop=True)


def obtener_proveedores_origen():
    """Obtiene los proveedores originales sin modificar la RDS."""
    return leer("""
        SELECT
            id,
            codigo,
            razon_social,
            cuit,
            plazo_pago_dias,
            condiciones_comerciales
        FROM sucio.proveedor
        ORDER BY id;
    """)
