
"""
Limpieza de familia_producto.

Responsabilidades:
- Unificar las cuatro familias duplicadas aprobadas.
- Conservar los IDs canónicos.
- Generar el mapa de equivalencias para auditoría.
- Validar el resultado antes de cargarlo en PostgreSQL.

Este módulo todavía no realiza escrituras en la base de datos.
"""

import re
import unicodedata
from src.db import leer
import pandas as pd


# IDs de familias que se reemplazan y sus respectivos IDs canónicos.
MAPA_FAMILIAS = {
    30: 14,  # Galletitas -> GALLETITAS
    33: 8,   # CERVEZAS -> CERVEZA
    31: 13,  # FIDEOS SECOS -> FIDEOS
    29: 32,  # YERBAS -> YERBA MATE
}

DESCRIPCIONES_ESPERADAS = {
    30: ("GALLETITAS", "GALLETITAS"),
    33: ("CERVEZAS", "CERVEZA"),
    31: ("FIDEOS SECOS", "FIDEOS"),
    29: ("YERBAS", "YERBA MATE"),
}


def normalizar_descripcion(descripcion):
    """
    Normaliza una descripción únicamente para comparar duplicados.

    No modifica el texto original que se guardará en limpio.
    """
    texto = unicodedata.normalize("NFKC", str(descripcion))
    texto = texto.strip().upper()
    texto = re.sub(r"\s+", " ", texto)

    return texto


def preparar_familias(df):
    """
    Recibe las familias originales y devuelve:

    1. DataFrame con las familias canónicas.
    2. DataFrame con las equivalencias para auditoría.

    No realiza operaciones sobre la base de datos.
    """

    # 1. Verificar que existan las columnas necesarias.
    columnas_requeridas = {"id", "descripcion"}

    if not columnas_requeridas.issubset(df.columns):
        raise ValueError(
            "El DataFrame debe contener las columnas: id y descripcion."
        )

    familias = df[["id", "descripcion"]].copy()

    # 2. Validar valores nulos.
    if familias.isnull().any().any():
        raise ValueError(
            "Se encontraron valores nulos en id o descripcion."
        )

    # 3. Validar que los IDs sean únicos.
    if familias["id"].duplicated().any():
        raise ValueError(
            "Se encontraron IDs duplicados en familia_producto."
        )

    # 4. Verificar que estén presentes todos los IDs involucrados.
    ids_disponibles = set(familias["id"])

    for id_viejo, id_bueno in MAPA_FAMILIAS.items():
        if id_viejo not in ids_disponibles:
            raise ValueError(
                f"No se encontró la familia con ID {id_viejo}."
            )

        if id_bueno not in ids_disponibles:
            raise ValueError(
                f"No se encontró la familia canónica con ID {id_bueno}."
            )

    # Verificar que las descripciones coincidan con las decisiones aprobadas.
    for id_viejo, id_bueno in MAPA_FAMILIAS.items():

        descripcion_vieja, descripcion_canonica = (
            DESCRIPCIONES_ESPERADAS[id_viejo]
        )

        descripcion_real_vieja = familias.loc[
            familias["id"] == id_viejo, "descripcion"
        ].iloc[0]

        descripcion_real_canonica = familias.loc[
            familias["id"] == id_bueno, "descripcion"
        ].iloc[0]

        if normalizar_descripcion(descripcion_real_vieja) != descripcion_vieja:
            raise ValueError(
                f"La descripción de la familia {id_viejo} "
                "no coincide con lo esperado."
            )

        if normalizar_descripcion(descripcion_real_canonica) != descripcion_canonica:
            raise ValueError(
                f"La descripción de la familia canónica {id_bueno} "
                "no coincide con lo esperado."
            )

    # 5. Generar el mapa de equivalencias para auditoría.
    mapa_duplicados = pd.DataFrame(
        [
            {
                "entidad": "familia_producto",
                "id_viejo": id_viejo,
                "id_bueno": id_bueno,
            }
            for id_viejo, id_bueno in MAPA_FAMILIAS.items()
        ]
    )

    # 6. Eliminar las familias que serán reemplazadas.
    familias_limpias = familias[
        ~familias["id"].isin(MAPA_FAMILIAS.keys())
    ].copy()

    # 7. Validar que no existan descripciones vacías.
    descripciones = familias_limpias["descripcion"].astype(str)

    if descripciones.str.strip().eq("").any():
        raise ValueError(
            "Se encontraron descripciones vacías."
        )

    # 8. Validar descripciones duplicadas después de normalizar.
    descripciones_normalizadas = (
        familias_limpias["descripcion"].apply(normalizar_descripcion)
    )

    if descripciones_normalizadas.duplicated().any():
        duplicadas = familias_limpias[
            descripciones_normalizadas.duplicated(keep=False)
        ]

        raise ValueError(
            "Se encontraron descripciones duplicadas después "
            f"de normalizar:\n{duplicadas}"
        )

    # 9. Ordenar por ID.
    familias_limpias = familias_limpias.sort_values(
        "id"
    ).reset_index(drop=True)

    mapa_duplicados = mapa_duplicados.sort_values(
        "id_viejo"
    ).reset_index(drop=True)

    return familias_limpias, mapa_duplicados


def obtener_familias_origen():
    """
    Lee las familias originales desde PostgreSQL.
    Esta función solamente ejecuta un SELECT.
    """

    sql = """
        SELECT id, descripcion
        FROM sucio.familia_producto
        ORDER BY id;
    """

    return leer(sql)
