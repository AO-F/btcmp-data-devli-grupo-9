"""
Limpieza de marca.

Unifica marcas duplicadas por diferencias de mayúsculas,
conservando el ID canónico aprobado.
"""

from src.db import leer
import pandas as pd
import re
import unicodedata


MAPA_MARCAS = {
    111: 64,  # Marolio -> MAROLIO
}

DESCRIPCIONES_ESPERADAS = {
    111: ("Marolio", "MAROLIO"),
}


def normalizar_descripcion(descripcion):
    texto = unicodedata.normalize("NFKD", str(descripcion))
    texto = "".join(
        c for c in texto if not unicodedata.combining(c)
    )
    return re.sub(r"\s+", " ", texto.strip().upper())


def preparar_marcas(df):
    requeridas = {"id", "descripcion"}

    if not requeridas.issubset(df.columns):
        raise ValueError("Faltan columnas requeridas en marca.")

    if df["id"].isna().any() or df["descripcion"].isna().any():
        raise ValueError("Hay IDs o descripciones nulas.")

    if df["id"].duplicated().any():
        raise ValueError("Hay IDs duplicados en marca.")

    marcas = df.copy()

    for id_viejo, id_bueno in MAPA_MARCAS.items():
        filas = marcas[marcas["id"].isin([id_viejo, id_bueno])]

        if len(filas) != 2:
            raise ValueError(
                f"No se encontraron las marcas {id_viejo} y {id_bueno}."
            )

        descripcion_vieja, descripcion_buena = DESCRIPCIONES_ESPERADAS[id_viejo]

        vieja = filas.loc[filas["id"] == id_viejo, "descripcion"].iloc[0]
        buena = filas.loc[filas["id"] == id_bueno, "descripcion"].iloc[0]

        if vieja != descripcion_vieja or buena != descripcion_buena:
            raise ValueError(
                f"Las descripciones de los IDs {id_viejo} y {id_bueno} cambiaron."
            )

    marcas = marcas[~marcas["id"].isin(MAPA_MARCAS)].copy()

    marcas["normalizada"] = marcas["descripcion"].apply(
        normalizar_descripcion
    )

    if marcas["normalizada"].duplicated().any():
        duplicadas = marcas[
            marcas["normalizada"].duplicated(keep=False)
        ]
        raise ValueError(
            "Quedaron marcas duplicadas tras la limpieza:\n"
            + duplicadas.to_string(index=False)
        )

    marcas = marcas.drop(columns=["normalizada"]).sort_values("id")
    mapa = pd.DataFrame([
        {
            "entidad": "marca",
            "id_viejo": viejo,
            "id_bueno": bueno,
        }
        for viejo, bueno in MAPA_MARCAS.items()
    ])

    return marcas.reset_index(drop=True), mapa


def obtener_marcas_origen():
    return leer("""
        SELECT id, descripcion
        FROM sucio.marca
        ORDER BY id;
    """)
