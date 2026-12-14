"""
Limpieza de producto.

- Corrige pesos negativos.
- Reconstruye unidades por bulto faltantes o inválidas.
- Unifica seis pares de productos duplicados.
- Reasigna familias y marcas a sus IDs canónicos.
- Clasifica los diez productos que no tenían familia.
"""

from db import leer
from limpieza.familia_producto import MAPA_FAMILIAS
from limpieza.marca import MAPA_MARCAS
import pandas as pd
import re
import unicodedata


MAPA_PRODUCTOS = {
    991: 217,
    992: 363,
    993: 515,
    994: 875,
    995: 893,
    996: 967,
}

UNIDADES_POR_BULTO = {
    34: 6,
    49: 12,
    675: 12,
    761: 12,
}

FAMILIAS_NULAS = {
    39: 28,
    72: 8,
    76: 8,
    125: 19,
    133: 19,
    143: 19,
    209: 13,
    457: 11,
    583: 14,
    977: 12,
}

DESCRIPCIONES_DUPLICADOS = {
    991: "FIDEOS LUCCHETTI MUNICION 500G x20",
    992: "YERBA LA MERCED DE CAMPO 1KG x10",
    993: "DOS ANCLAS PIMIENTA NEGRA 25G x20",
    994: "CIF LIMPIADOR VIDRIOS x12",
    995: "MISTOL DETERGENTE LIMON 500ML x12",
    996: "PAÑAL BABYSEC PREMIUM xXG PACK x4",
}


def normalizar_descripcion(descripcion):
    texto = unicodedata.normalize("NFKD", str(descripcion))
    texto = "".join(
        c for c in texto if not unicodedata.combining(c)
    )
    return re.sub(r"\s+", " ", texto.strip().upper())


def preparar_productos(df):
    requeridas = {
        "id", "codigo", "descripcion", "familia_id", "marca_id",
        "proveedor_id", "costo", "peso_kg", "unidades_por_bulto",
        "bultos_por_pallet", "activo",
    }

    if not requeridas.issubset(df.columns):
        raise ValueError("Faltan columnas requeridas en producto.")

    if df["id"].isna().any() or df["id"].duplicated().any():
        raise ValueError("Hay IDs nulos o duplicados en producto.")

    productos = df.copy()

    # Verificar que los seis duplicados aprobados sigan presentes.
    for id_viejo, id_bueno in MAPA_PRODUCTOS.items():
        filas = productos[productos["id"].isin([id_viejo, id_bueno])]

        if len(filas) != 2:
            raise ValueError(
                f"No se encontraron los productos {id_viejo} y {id_bueno}."
            )

        vieja = filas.loc[
            filas["id"] == id_viejo, "descripcion"
        ].iloc[0]

        if vieja != DESCRIPCIONES_DUPLICADOS[id_viejo]:
            raise ValueError(
                f"Cambió la descripción del producto {id_viejo}."
            )

    # Eliminar los IDs duplicados, conservando los canónicos.
    productos = productos[
        ~productos["id"].isin(MAPA_PRODUCTOS)
    ].copy()

    # Normalizar descripciones (mayúsculas, sin espacios dobles ni en extremos).
    productos["descripcion"] = (
        productos["descripcion"]
        .astype("string")
        .str.normalize("NFKC")
        .str.upper()
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    # Corregir pesos negativos.
    productos["peso_kg"] = productos["peso_kg"].abs()

    # Reconstruir unidades por bulto.
    for id_producto, unidades in UNIDADES_POR_BULTO.items():
        if id_producto not in productos["id"].values:
            raise ValueError(f"No se encontró el producto {id_producto}.")

        productos.loc[
            productos["id"] == id_producto,
            "unidades_por_bulto"
        ] = unidades

    # Verificar que no queden unidades inválidas.
    if (
        productos["unidades_por_bulto"].isna().any()
        or (productos["unidades_por_bulto"] <= 0).any()
    ):
        raise ValueError("Quedaron unidades por bulto nulas o no positivas.")

    # Reasignar familias duplicadas a sus IDs canónicos.
    productos["familia_id"] = productos["familia_id"].replace(
        MAPA_FAMILIAS
    )

    # Asignar las diez familias que estaban nulas.
    for id_producto, id_familia in FAMILIAS_NULAS.items():
        if id_producto not in productos["id"].values:
            raise ValueError(f"No se encontró el producto {id_producto}.")

        productos.loc[
            productos["id"] == id_producto,
            "familia_id"
        ] = id_familia

    # Reasignar marcas duplicadas a sus IDs canónicos.
    productos["marca_id"] = productos["marca_id"].replace(
        MAPA_MARCAS
    )

    # Reconstruir pesos en cero (peso_kg == 0) usando productos hermanos equivalentes.
    pesos_cero = productos["peso_kg"].notna() & (productos["peso_kg"] == 0)
    if pesos_cero.any():
        sanos = productos[productos["peso_kg"] > 0]
        med_fmu = sanos.groupby(["familia_id", "marca_id", "unidades_por_bulto"])["peso_kg"].median()
        med_fu = sanos.groupby(["familia_id", "unidades_por_bulto"])["peso_kg"].median()
        med_f = sanos.groupby("familia_id")["peso_kg"].median()
        for idx in productos.index[pesos_cero]:
            r = productos.loc[idx]
            nuevo_peso = med_fmu.get((r["familia_id"], r["marca_id"], r["unidades_por_bulto"]))
            if pd.isna(nuevo_peso):
                nuevo_peso = med_fu.get((r["familia_id"], r["unidades_por_bulto"]))
            if pd.isna(nuevo_peso):
                nuevo_peso = med_f.get(r["familia_id"])
            productos.at[idx, "peso_kg"] = round(float(nuevo_peso), 3)

    # Verificar pesos y descripciones duplicadas restantes.
    if (productos["peso_kg"].dropna() <= 0).any():
        raise ValueError("Quedaron pesos nulos/cero o negativos.")

    normalizadas = productos["descripcion"].apply(
        normalizar_descripcion
    )

    if normalizadas.duplicated().any():
        duplicadas = productos[
            normalizadas.duplicated(keep=False)
        ]
        raise ValueError(
            "Quedaron descripciones duplicadas:\n"
            + duplicadas.to_string(index=False)
        )

    productos = productos.sort_values("id").reset_index(drop=True)

    mapa = pd.DataFrame([
        {
            "entidad": "producto",
            "id_viejo": viejo,
            "id_bueno": bueno,
        }
        for viejo, bueno in MAPA_PRODUCTOS.items()
    ])

    return productos, mapa


def obtener_productos_origen():
    return leer("""
        SELECT id, codigo, descripcion, familia_id, marca_id,
               proveedor_id, costo, peso_kg, unidades_por_bulto,
               bultos_por_pallet, activo
        FROM sucio.producto
        ORDER BY id;
    """)
