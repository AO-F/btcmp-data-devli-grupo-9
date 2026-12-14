"""
Limpieza de marca.

Unifica marcas duplicadas por diferencias de mayúsculas, signos de puntuación
(apóstrofes) o encoding roto (Ã‘ -> Ñ), conservando el ID canónico aprobado.
"""

import re
import unicodedata

import pandas as pd

from db import leer

MAPA_MARCAS = {
    111: 64,  # Marolio -> MAROLIO
    112: 44,  # HELLMANNS -> HELLMANN'S
    113: 58,  # LAYS -> LAY'S
    114: 15,  # CAÃ‘UELAS -> CAÑUELAS
}


def _reparar_mojibake(texto):
    s = str(texto)
    if "Ã" in s:
        try:
            s = s.encode("latin1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return s.replace("Ã‘", "Ñ").replace("Ã±", "ñ")


def normalizar_descripcion(descripcion):
    texto = _reparar_mojibake(descripcion).strip().upper()
    # Preservar Ñ antes de quitar tildes/puntuación para comparar equivalencias
    texto = texto.replace("Ñ", "__ENIE__")
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = texto.replace("__ENIE__", "Ñ")
    texto = re.sub(r"[^A-Z0-9Ñ ]", "", texto)
    return re.sub(r"\s+", " ", texto).strip()


def preparar_marcas(df):
    requeridas = {"id", "descripcion"}

    if not requeridas.issubset(df.columns):
        raise ValueError("Faltan columnas requeridas en marca.")

    if df["id"].isna().any() or df["descripcion"].isna().any():
        raise ValueError("Hay IDs o descripciones nulas.")

    if df["id"].duplicated().any():
        raise ValueError("Hay IDs duplicados en marca.")

    marcas = df.copy()
    marcas["descripcion"] = (
        marcas["descripcion"]
        .map(_reparar_mojibake)
        .str.upper()
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    for id_viejo, id_bueno in MAPA_MARCAS.items():
        filas = marcas[marcas["id"].isin([id_viejo, id_bueno])]
        if len(filas) != 2:
            raise ValueError(f"No se encontraron las marcas {id_viejo} y {id_bueno}.")
        clave_v = normalizar_descripcion(filas.loc[filas["id"] == id_viejo, "descripcion"].iloc[0])
        clave_b = normalizar_descripcion(filas.loc[filas["id"] == id_bueno, "descripcion"].iloc[0])
        if clave_v != clave_b:
            raise ValueError(
                f"Las marcas {id_viejo} ({clave_v}) y {id_bueno} ({clave_b}) no son equivalentes."
            )

    marcas = marcas[~marcas["id"].isin(MAPA_MARCAS)].copy()
    marcas["normalizada"] = marcas["descripcion"].apply(normalizar_descripcion)

    if marcas["normalizada"].duplicated().any():
        duplicadas = marcas[marcas["normalizada"].duplicated(keep=False)]
        raise ValueError(
            "Quedaron marcas duplicadas tras la limpieza:\n"
            + duplicadas.to_string(index=False)
        )

    marcas = marcas.drop(columns=["normalizada"]).sort_values("id")
    mapa = pd.DataFrame(
        [
            {"entidad": "marca", "id_viejo": viejo, "id_bueno": bueno}
            for viejo, bueno in sorted(MAPA_MARCAS.items())
        ]
    )

    return marcas.reset_index(drop=True), mapa


def obtener_marcas_origen():
    return leer("""
        SELECT id, descripcion
        FROM sucio.marca
        ORDER BY id;
    """)
