"""Limpieza del bloque 1: maestros comerciales y de sistema (`sucio` -> `limpio`).

Tablas, en orden de carga (padres antes que hijas, como en el DDL):
    sucursal, zona, vendedor, chofer, lista_precios, cliente, cliente_dia_visita,
    rol, rol_permiso, usuario, medio_pago, motivo_no_compra,
    configuracion_crediticia, comision

Reglas de nivel 1 (las decisiones y sus motivos van en docs/decisiones_limpieza.md):

- clientes de prueba (ids 4231, 4232 y 4233 / codigo '0'): se descartan y quedan en
  `auditoria.descartes`.
- clientes copia (codigo de 7 digitos = codigo original + 900.000): se conserva el original
  y el mapa copia -> original queda en `auditoria.mapa_duplicados` (entidad 'cliente').
  Ese mapa lo usan las tablas de otros bloques que apuntan a cliente (pedido, visita, ...).
- condicion_venta: las variantes se llevan a 'contado' o 'cuenta_corriente'.
- zona nula con vendedor: se completa con la zona del vendedor.
- vendedor nulo con zona: se completa con el vendedor de la zona si la zona tiene uno solo;
  si tiene varios, con el vendedor que mas pedidos le tomo al cliente (con los pedidos de
  sus copias ya reasignados).
- KIOSCO GARAGE (1446 / 1529) y GARCIA GUSTAVO (1886 / 1887) se revisaron y son clientes
  distintos: no se fusionan.
- El resto de las tablas pasa sin cambios (el perfilado y los controles de huerfanos dieron 0).

Nunca modifica `sucio`. Se puede correr de nuevo cuantas veces haga falta: antes de cargar
vacia solo sus tablas y sus filas de auditoria. Si alguna tabla de otro bloque que depende de
estas (por ejemplo `limpio.pedido`) tiene datos, no vacia nada y avisa, salvo con --forzar.

Uso, desde la raiz del repo:
    python src/limpieza/maestros_comerciales.py
    python src/limpieza/maestros_comerciales.py --forzar

Desde run_limpieza.py:
    from limpieza import maestros_comerciales
    maestros_comerciales.limpiar()
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

# Para poder correr el archivo directo y encontrar db.py y utils.py, que estan en src/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from db import conectar, copy_df, ejecutar, leer  # noqa: E402
from utils import descartes  # noqa: E402

# Orden de carga = orden del DDL de limpio
TABLAS = [
    "sucursal", "zona", "vendedor", "chofer", "lista_precios",
    "cliente", "cliente_dia_visita",
    "rol", "rol_permiso", "usuario", "medio_pago", "motivo_no_compra",
    "configuracion_crediticia", "comision",
]

CODIGO_PRUEBA = "0"
IDS_CLIENTE_PRUEBA = {4231, 4232, 4233}
DESPLAZAMIENTO_COPIA = 900_000

# Clave en minusculas y sin espacios en los extremos -> valor que acepta el CHECK de limpio
CONDICION_VENTA = {
    "contado": "contado",
    "efectivo": "contado",  # pagar en efectivo en el momento es vender al contado
    "cuenta_corriente": "cuenta_corriente",
    "cuenta corriente": "cuenta_corriente",
    "cta. cte.": "cuenta_corriente",
    "cta cte": "cuenta_corriente",
}


# ---------------------------------------------------------------------------
# Lectura y escritura
# ---------------------------------------------------------------------------

def _columnas_limpio(tabla):
    """Columnas de la tabla en limpio, en orden. Se leen de sucio solo esas."""
    df = leer(
        "select column_name from information_schema.columns "
        "where table_schema = 'limpio' and table_name = %(tabla)s order by ordinal_position",
        {"tabla": tabla},
    )
    return df["column_name"].tolist()


def _leer_sucio(tabla):
    columnas = ", ".join(_columnas_limpio(tabla))
    return leer(f"select {columnas} from sucio.{tabla} order by 1")


def _copiar_sin_cambios(tabla, resumen):
    df = _leer_sucio(tabla)
    resumen[f"{tabla}: filas cargadas (sin cambios)"] = copy_df(df, tabla)


def _ajustar_identidad(tabla):
    """Deja la secuencia del id en el maximo cargado, para que un insert futuro sin id no choque."""
    if "id" in _columnas_limpio(tabla):
        ejecutar(
            f"select setval(pg_get_serial_sequence('limpio.{tabla}', 'id'), "
            f"(select max(id) from limpio.{tabla}))"
        )


# ---------------------------------------------------------------------------
# Vaciado seguro (solo lo de este bloque)
# ---------------------------------------------------------------------------

def _tablas_hijas_de_otros():
    """Tablas de limpio que dependen, directa o indirectamente, de las de este bloque."""
    fks = leer(
        "select hija.relname as hija, padre.relname as padre "
        "from pg_constraint c "
        "join pg_class hija on hija.oid = c.conrelid "
        "join pg_class padre on padre.oid = c.confrelid "
        "where c.contype = 'f' and c.connamespace = 'limpio'::regnamespace"
    )
    alcanzadas = set(TABLAS)
    pendientes = list(TABLAS)
    while pendientes:
        padre = pendientes.pop()
        for hija in fks.loc[fks["padre"] == padre, "hija"]:
            if hija not in alcanzadas:
                alcanzadas.add(hija)
                pendientes.append(hija)
    return sorted(alcanzadas - set(TABLAS))


def vaciar(forzar=False):
    """Vacia las tablas de este bloque y sus filas de auditoria.

    Vaciar una tabla padre vacia tambien sus hijas (TRUNCATE ... CASCADE). Si alguna hija de
    otro bloque tiene datos, no toca nada y avisa, salvo que se pase forzar=True.
    """
    con_datos = {}
    for tabla in _tablas_hijas_de_otros():
        filas = int(leer(f"select count(*) as n from limpio.{tabla}").loc[0, "n"])
        if filas:
            con_datos[tabla] = filas

    if con_datos and not forzar:
        detalle = "\n".join(f"  - limpio.{t}: {n:,} filas" for t, n in con_datos.items())
        raise RuntimeError(
            "No se vacio nada. Estas tablas de otros bloques dependen de las de este bloque "
            "y tienen datos; si se sigue, se vacian:\n"
            f"{detalle}\n"
            "Avisar al equipo y volver a correr con --forzar."
        )

    with conectar() as con:
        con.execute(f"truncate {', '.join(f'limpio.{t}' for t in TABLAS)} cascade")
        con.execute("delete from auditoria.descartes where tabla = any(%s)", (TABLAS,))
        con.execute("delete from auditoria.mapa_duplicados where entidad = 'cliente'")

    if con_datos:
        print("Atencion: tambien se vaciaron estas tablas de otros bloques:")
        for tabla, filas in con_datos.items():
            print(f"  - limpio.{tabla} ({filas:,} filas)")


# ---------------------------------------------------------------------------
# cliente
# ---------------------------------------------------------------------------

def limpiar_cliente(vendedores, resumen):
    """Limpia cliente y lo carga. Devuelve los ids validos y el mapa {id_copia: id_original}."""
    cli = _leer_sucio("cliente")
    for col in ("zona_id", "vendedor_id", "lista_precios_id"):
        cli[col] = cli[col].astype("Int64")
    resumen["cliente: filas en sucio"] = len(cli)
    codigo = cli["codigo"].astype("string").str.strip()

    # 1. Registros de prueba (ids 4231, 4232, 4233 / codigo '0') -> descartes
    es_copia_raw = codigo.str.fullmatch(r"\d{7}").fillna(False).astype(bool)
    es_prueba = (codigo == CODIGO_PRUEBA) | cli["id"].isin(IDS_CLIENTE_PRUEBA)
    codigos_prueba = set(codigo[es_prueba & ~es_copia_raw].dropna().tolist())
    if codigos_prueba and es_copia_raw.any():
        cod_orig_copia = (codigo[es_copia_raw].astype("int64") - DESPLAZAMIENTO_COPIA).astype(str)
        es_prueba.loc[cod_orig_copia[cod_orig_copia.isin(codigos_prueba)].index] = True

    copy_df(
        descartes(cli[es_prueba], "cliente", "cliente de prueba"),
        "descartes", schema="auditoria",
    )
    resumen["cliente: descartados (clientes de prueba)"] = int(es_prueba.sum())
    cli, codigo = cli[~es_prueba], codigo[~es_prueba]

    # 2. Copias: codigo de 7 digitos = codigo del original + 900.000
    es_copia = codigo.str.fullmatch(r"\d{7}").fillna(False).astype(bool)
    id_por_codigo = pd.Series(cli.loc[~es_copia, "id"].to_numpy(), index=codigo[~es_copia].to_numpy())
    codigo_original = (codigo[es_copia].astype("int64") - DESPLAZAMIENTO_COPIA).astype(str)
    id_original = codigo_original.map(id_por_codigo)

    if id_original.isna().any():
        sin_original = cli.loc[es_copia, "id"][id_original.isna()].tolist()
        raise RuntimeError(f"Clientes copia sin original (revisar la regla +900.000): ids {sin_original}")

    mapa = dict(zip(cli.loc[es_copia, "id"].astype(int), id_original.astype(int)))
    copy_df(
        pd.DataFrame({"entidad": "cliente", "id_viejo": list(mapa.keys()), "id_bueno": list(mapa.values())}),
        "mapa_duplicados", schema="auditoria",
    )
    resumen["cliente: copias mapeadas al original"] = len(mapa)
    cli = cli[~es_copia].copy()

    # 3. condicion_venta -> 'contado' / 'cuenta_corriente'
    original = cli["condicion_venta"]
    nueva = original.astype("string").str.strip().str.lower().map(CONDICION_VENTA)
    if nueva.isna().any():
        raise RuntimeError(f"Valores de condicion_venta sin regla: {sorted(original[nueva.isna()].unique())}")
    resumen["cliente: condicion_venta normalizada"] = int((nueva != original).sum())
    cli["condicion_venta"] = nueva

    # 4. Zona nula -> zona de su vendedor
    zona_de_vendedor = vendedores.set_index("id")["zona_id"]
    sin_zona = cli["zona_id"].isna() & cli["vendedor_id"].notna()
    cli.loc[sin_zona, "zona_id"] = cli.loc[sin_zona, "vendedor_id"].map(zona_de_vendedor).astype("Int64")
    resumen["cliente: zona completada desde el vendedor"] = int(cli.loc[sin_zona, "zona_id"].notna().sum())

    # 5. Vendedor nulo -> el vendedor de su zona, si la zona tiene uno solo
    vendedores_por_zona = vendedores["zona_id"].value_counts()
    zonas_con_uno = vendedores_por_zona[vendedores_por_zona == 1].index
    vendedor_unico = vendedores[vendedores["zona_id"].isin(zonas_con_uno)].set_index("zona_id")["id"]
    sin_vendedor = cli["vendedor_id"].isna() & cli["zona_id"].notna()
    cli.loc[sin_vendedor, "vendedor_id"] = cli.loc[sin_vendedor, "zona_id"].map(vendedor_unico).astype("Int64")
    resumen["cliente: vendedor completado desde la zona"] = int(cli.loc[sin_vendedor, "vendedor_id"].notna().sum())

    # 6. Vendedor nulo en zonas con varios vendedores -> el que mas pedidos le tomo
    pendientes = set(cli.loc[cli["vendedor_id"].isna() & cli["zona_id"].notna(), "id"].astype(int))
    asignados = otra_zona = 0
    if pendientes:
        copias = {viejo for viejo, bueno in mapa.items() if bueno in pendientes}
        ped = leer(
            "select cliente_id, vendedor_id, count(*) as pedidos from sucio.pedido "
            "where vendedor_id is not null and cliente_id = any(%(ids)s) group by 1, 2",
            {"ids": sorted(pendientes | copias)},
        )
        if not ped.empty:
            ped["cliente_id"] = ped["cliente_id"].replace(mapa)  # los pedidos de la copia cuentan para el original
            ped = (ped.groupby(["cliente_id", "vendedor_id"], as_index=False)["pedidos"].sum()
                      .sort_values(["cliente_id", "pedidos", "vendedor_id"], ascending=[True, False, True]))
            moda = ped.drop_duplicates("cliente_id").set_index("cliente_id")["vendedor_id"]
            mask = cli["id"].isin(moda.index) & cli["vendedor_id"].isna()
            cli.loc[mask, "vendedor_id"] = cli.loc[mask, "id"].map(moda).astype("Int64")
            asignados = int(mask.sum())
            otra_zona = int((cli.loc[mask, "vendedor_id"].map(zona_de_vendedor) != cli.loc[mask, "zona_id"]).sum())
    resumen["cliente: vendedor completado por pedidos (zona con varios)"] = asignados
    resumen["  de ellos, con un vendedor de otra zona"] = otra_zona
    resumen["cliente: sin vendedor al final"] = int(cli["vendedor_id"].isna().sum())
    resumen["cliente: sin zona al final"] = int(cli["zona_id"].isna().sum())

    resumen["cliente: filas cargadas"] = copy_df(cli, "cliente")
    return set(cli["id"].astype(int)), mapa


def _hija_de_cliente(tabla, clave, ids_validos, mapa, resumen):
    """Carga una tabla que apunta a cliente: aplica el mapa, saca huerfanos y repetidos de la clave."""
    df = _leer_sucio(tabla)
    resumen[f"{tabla}: filas en sucio"] = len(df)

    resumen[f"{tabla}: reasignadas al cliente original"] = int(df["cliente_id"].isin(mapa.keys()).sum())
    df["cliente_id"] = df["cliente_id"].replace(mapa)

    df["_clave"] = df[clave].astype(str).agg("-".join, axis=1)
    sin_cliente = ~df["cliente_id"].isin(ids_validos)
    copy_df(
        descartes(df[sin_cliente], tabla, "cliente inexistente o descartado", id_col="_clave"),
        "descartes", schema="auditoria",
    )
    resumen[f"{tabla}: descartadas (sin cliente valido)"] = int(sin_cliente.sum())
    df = df[~sin_cliente]

    # Al pasar las filas de una copia a su original puede quedar la clave repetida: se deja una
    # y las demas quedan registradas (no se borra nada sin dejar rastro)
    repetidas = df.duplicated(subset=clave)
    copy_df(
        descartes(df[repetidas], tabla, "repetida al reasignar un cliente duplicado", id_col="_clave"),
        "descartes", schema="auditoria",
    )
    resumen[f"{tabla}: descartadas (repetidas al reasignar)"] = int(repetidas.sum())
    df = df[~repetidas].drop(columns="_clave")

    resumen[f"{tabla}: filas cargadas"] = copy_df(df, tabla)


# ---------------------------------------------------------------------------
# Bloque completo
# ---------------------------------------------------------------------------

def limpiar(forzar=False):
    """Limpia y carga las 14 tablas del bloque. Devuelve el resumen de filas afectadas."""
    resumen = {}
    vaciar(forzar)

    for tabla in ("sucursal", "zona", "vendedor", "chofer", "lista_precios"):
        _copiar_sin_cambios(tabla, resumen)

    vendedores = leer("select id, zona_id from limpio.vendedor")
    ids_validos, mapa = limpiar_cliente(vendedores, resumen)
    _hija_de_cliente("cliente_dia_visita", ["cliente_id", "dia_semana"], ids_validos, mapa, resumen)

    for tabla in ("rol", "rol_permiso", "usuario", "medio_pago", "motivo_no_compra"):
        _copiar_sin_cambios(tabla, resumen)

    _hija_de_cliente("configuracion_crediticia", ["cliente_id"], ids_validos, mapa, resumen)
    _copiar_sin_cambios("comision", resumen)

    for tabla in TABLAS:
        _ajustar_identidad(tabla)

    return resumen


def _imprimir(resumen):
    ancho = max(len(k) for k in resumen)
    print("\nResumen (estos numeros van a docs/decisiones_limpieza.md):")
    for clave, valor in resumen.items():
        numero = f"{valor:,}".replace(",", ".")  # separador de miles argentino
        print(f"  {clave:<{ancho}}  {numero:>8}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Limpieza de maestros comerciales y de sistema")
    parser.add_argument(
        "--forzar", action="store_true",
        help="vaciar aunque haya tablas de otros bloques con datos que dependen de estas",
    )
    args = parser.parse_args()
    try:
        _imprimir(limpiar(forzar=args.forzar))
    except RuntimeError as error:
        sys.exit(f"\n{error}")
