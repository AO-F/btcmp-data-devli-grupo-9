"""Herramientas de limpieza que usan todos los scripts.

Todas reciben una columna de pandas (Series) y devuelven otra del mismo largo, sin
modificar la original. Lo que no se puede convertir queda nulo: quien llama decide
si eso se descarta (y se anota en `auditoria.descartes`) o se reconstruye de otro dato.
"""

import pandas as pd

# Textos que en la práctica significan "sin dato"
BASURA = {"", "N/A", "NA", "NULL", "NONE", "-", "--", "S/D", "SIN DATO", "NAN"}

_ACENTOS = str.maketrans("ÁÉÍÓÚÜáéíóúü", "AEIOUUaeiouu")


def norm_texto(serie, sin_acentos=False):
    """Mayúsculas, un solo espacio entre palabras y sin espacios en los extremos.

    Con `sin_acentos=True` también saca los acentos (sirve para comparar y encontrar
    duplicados; para guardar conviene dejarlos). La Ñ se mantiene.
    Los textos vacíos o "basura" (N/A, NULL, -, ...) quedan nulos.
    """
    s = (serie.astype("string")
         .str.normalize("NFKC")
         .str.upper()
         .str.replace(r"\s+", " ", regex=True)
         .str.strip())
    if sin_acentos:
        s = s.str.translate(_ACENTOS)
    return s.mask(s.isin(BASURA))


def parse_monto(serie):
    """Convierte montos o cantidades escritos como texto a número.

    Acepta '1234.56', '1234,56', '1.234,56', '1,234.56', '$ 1234' y '-12,5'.
    Cuando hay punto y coma, el que aparece último es el separador decimal.
    Lo que no se puede leer como número queda nulo.
    """
    s = (serie.astype("string")
         .str.upper()
         .str.replace(r"[\s$]", "", regex=True)
         .str.replace("ARS", "", regex=False))
    s = s.mask(s.isin(BASURA))

    ult_coma = s.str.rfind(",")
    ult_punto = s.str.rfind(".")
    coma_decimal = (ult_coma > ult_punto).fillna(False)

    # 1.234,56 -> 1234.56
    s = s.where(~coma_decimal, s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False))
    # 1,234.56 -> 1234.56
    s = s.where(coma_decimal, s.str.replace(",", "", regex=False))
    return pd.to_numeric(s, errors="coerce")


# Formatos de fecha que se prueban, en orden. Día antes que mes: es el uso argentino.
FORMATOS_FECHA = [
    "%Y-%m-%d %H:%M:%S%z", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d",
    "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y",
    "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M", "%d-%m-%Y",
    "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y/%m/%d",
    "%d/%m/%y", "%Y%m%d", "%d%m%Y",
]


def parse_fecha(serie, formatos=FORMATOS_FECHA):
    """Convierte fechas escritas como texto, probando cada formato en orden.

    Cada fila se queda con el primer formato que la puede leer. Lo que ningún formato
    lee queda nulo. No descarta fechas fuera de rango: para eso está `fuera_de_rango`.
    Devuelve fechas sin zona horaria.
    """
    s = serie.astype("string").str.strip()
    s = s.mask(s.str.upper().isin(BASURA))
    # Microsegundos y no nanosegundos: con nanosegundos pandas no acepta años después de 2262,
    # y en los datos hay años mal escritos como 2502 que hay que poder leer para corregirlos.
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[us]")
    for formato in formatos:
        falta = out.isna() & s.notna()
        if not falta.any():
            break
        conv = pd.to_datetime(s[falta], format=formato, errors="coerce", utc="%z" in formato)
        if "%z" in formato:
            conv = conv.dt.tz_convert("America/Argentina/Buenos_Aires").dt.tz_localize(None)
        out[falta] = conv.astype("datetime64[us]")
    return out


def fuera_de_rango(fechas, desde="2024-01-01", hasta="2026-03-31"):
    """Marca con True las fechas que caen fuera del período esperado (las nulas dan False)."""
    return fechas.notna() & ((fechas < pd.Timestamp(desde)) | (fechas > pd.Timestamp(hasta)))


def descartes(df, tabla, motivo, id_col="id", detalle=None):
    """Arma las filas para `auditoria.descartes` a partir de las filas que se descartan.

    Uso:  copy_df(descartes(malos, "pedido", "pedido de prueba"), "descartes", schema="auditoria")
    """
    return pd.DataFrame({
        "tabla": tabla,
        "registro_id": df[id_col].astype("string"),
        "motivo": motivo,
        "detalle": detalle,
    })
