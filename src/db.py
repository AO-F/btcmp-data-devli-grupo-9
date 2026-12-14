"""Conexión a la base y escritura rápida en `limpio`.

Es el único lugar donde se arma la conexión: todos los scripts la toman de acá.
Los datos de conexión salen del archivo `.env` de la raíz del repo (ver `.env.example`).

Uso típico:

    from db import engine, leer_por_bloques, copy_df

    for bloque in leer_por_bloques("pedido_detalle", tamano=200_000):
        ...                                   # limpiar el bloque
        copy_df(bloque_limpio, "pedido_detalle")
"""

import contextlib
import io
import os
import sys
from pathlib import Path

import pandas as pd
import psycopg
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# Evita que `import db` e `import src.db` creen dos instancias separadas del módulo
sys.modules.setdefault("db", sys.modules[__name__])
sys.modules.setdefault("src.db", sys.modules[__name__])

_engine = None
_sa_con_simulacro = None
_raw_con_simulacro = None


class _ConexionSimulacroProxy:
    """Envuelve la conexión psycopg activa durante `simulacro_transaccional()`.

    Al salir de `with conectar() as con:` NO hace commit ni cierra la conexión,
    para que todo el pipeline corra dentro de una única transacción que al final
    hace ROLLBACK garantizado.
    """

    def __init__(self, raw_con):
        self._raw_con = raw_con

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def commit(self):
        pass

    def close(self):
        pass

    def __getattr__(self, nombre):
        return getattr(self._raw_con, nombre)


def _param(nombre, defecto=None):
    valor = os.environ.get(nombre, defecto)
    if valor is None:
        raise RuntimeError(f"Falta {nombre} en el .env (copiar .env.example a .env y completarlo)")
    return valor


def conn_info():
    """Parámetros de conexión para psycopg, leídos del .env."""
    return {
        "host": _param("PGHOST"),
        "port": int(_param("PGPORT", "5432")),
        "dbname": _param("PGDATABASE", "distribudata"),
        "user": _param("PGUSER", "postgres"),
        "password": _param("PGPASSWORD"),
        "sslmode": _param("PGSSLMODE", "require"),
        # Las fechas sin zona del dataset son hora argentina: así se leen y se escriben bien
        # aunque la base tenga otra zona configurada.
        "options": "-c timezone=America/Argentina/Buenos_Aires",
    }


def conectar(autocommit=False):
    """Conexión directa de psycopg. Se usa con `with conectar() as con: ...`."""
    if _raw_con_simulacro is not None:
        if autocommit:
            raise RuntimeError("No se puede usar autocommit=True dentro de simulacro_transaccional()")
        return _ConexionSimulacroProxy(_raw_con_simulacro)
    return psycopg.connect(**conn_info(), autocommit=autocommit)


def engine():
    """Engine de SQLAlchemy para pandas (`pd.read_sql`). Se crea una sola vez."""
    global _engine
    if _engine is None:
        p = conn_info()
        url = URL.create(
            "postgresql+psycopg",
            username=p["user"], password=p["password"],
            host=p["host"], port=p["port"], database=p["dbname"],
        )
        _engine = create_engine(url, connect_args={"sslmode": p["sslmode"], "options": p["options"]})
    return _engine


@contextlib.contextmanager
def simulacro_transaccional():
    """Ejecuta todas las operaciones (`leer`, `ejecutar`, `copy_df`) en una sola
    transacción de PostgreSQL y hace ROLLBACK garantizado al salir.

    Permite probar `run_limpieza.py --dry-run` validando todas las restricciones
    reales del DDL de `limpio` (PK, FK, UNIQUE, CHECK, NOT NULL, COPY) sin dejar
    ningún cambio persistido en RDS.
    """
    global _sa_con_simulacro, _raw_con_simulacro
    if _sa_con_simulacro is not None:
        yield
        return

    sa_con = engine().connect()
    trans = sa_con.begin()
    raw_con = getattr(sa_con.connection, "driver_connection", None)
    if raw_con is None:
        raw_con = sa_con.connection.dbapi_connection

    _sa_con_simulacro = sa_con
    _raw_con_simulacro = raw_con
    try:
        yield
    finally:
        _sa_con_simulacro = None
        _raw_con_simulacro = None
        try:
            trans.rollback()
        except Exception:
            try:
                raw_con.rollback()
            except Exception:
                pass
        finally:
            sa_con.close()


def ejecutar(sql, params=None):
    """Ejecuta una sentencia SQL suelta (DDL, TRUNCATE, INSERT...) y confirma."""
    with conectar() as con:
        con.execute(sql, params)


def leer(sql, params=None):
    """Devuelve el resultado de una consulta como DataFrame."""
    destino = _sa_con_simulacro if _sa_con_simulacro is not None else engine()
    return pd.read_sql(sql, destino, params=params)


def leer_por_bloques(tabla, schema="sucio", tamano=200_000, id_col="id", columnas="*"):
    """Lee una tabla grande de a bloques, por rangos de id, para no llenar la memoria de la EC2.

    Devuelve un DataFrame por bloque. Recorre del id más chico al más grande.
    """
    lim = leer(f"select min({id_col}) as lo, max({id_col}) as hi from {schema}.{tabla}")
    lo, hi = lim.loc[0, "lo"], lim.loc[0, "hi"]
    if pd.isna(lo):
        return
    desde = int(lo)
    while desde <= int(hi):
        hasta = desde + tamano - 1
        yield leer(
            f"select {columnas} from {schema}.{tabla} "
            f"where {id_col} between %(desde)s and %(hasta)s order by {id_col}",
            {"desde": desde, "hasta": hasta},
        )
        desde = hasta + 1


def _tipos_destino(con, schema, tabla):
    filas = con.execute(
        "select column_name, data_type from information_schema.columns "
        "where table_schema = %s and table_name = %s",
        (schema, tabla),
    ).fetchall()
    if not filas:
        raise ValueError(f"No existe la tabla {schema}.{tabla}")
    return dict(filas)


def copy_df(df, tabla, schema="limpio"):
    """Escribe un DataFrame en `schema.tabla` con COPY (mucho más rápido que `to_sql`).

    - Escribe solo las columnas del DataFrame; las que falten quedan con su valor por defecto.
    - Los nulos de pandas (NaN, NaT, None, pd.NA) se escriben como NULL.
    - Las columnas enteras de destino se convierten a entero aunque pandas las tenga como
      decimales (pasa cuando una columna de ids tiene nulos: 15 queda como 15.0).
    - Si una fila no cumple una regla de la tabla, Postgres rechaza todo el COPY y el error
      dice qué regla y qué fila. No se escribe nada de ese llamado.
    """
    if df.empty:
        return 0
    df = df.copy()
    with conectar() as con:
        tipos = _tipos_destino(con, schema, tabla)
        faltan = [c for c in df.columns if c not in tipos]
        if faltan:
            raise ValueError(f"Columnas que no existen en {schema}.{tabla}: {faltan}")
        for col in df.columns:
            if tipos[col] in ("integer", "bigint", "smallint") and pd.api.types.is_float_dtype(df[col]):
                df[col] = df[col].round().astype("Int64")
        buf = io.StringIO()
        df.to_csv(buf, index=False, header=False, na_rep="\\N")
        buf.seek(0)
        cols = ", ".join(df.columns)
        with con.cursor() as cur:
            with cur.copy(
                f"copy {schema}.{tabla} ({cols}) from stdin with (format csv, null '\\N')"
            ) as cp:
                while datos := buf.read(1 << 20):
                    cp.write(datos)
    return len(df)


def reiniciar_limpieza():
    """Deja `limpio` y las tablas de `auditoria` vacías para volver a correr la limpieza desde cero.

    No toca `sucio` ni `dw`. Lo usa `run_limpieza.py` al empezar.
    """
    with conectar() as con:
        tablas = con.execute(
            "select table_name from information_schema.tables "
            "where table_schema = 'limpio' and table_type = 'BASE TABLE'"
        ).fetchall()
        lista = ", ".join(f"limpio.{t}" for (t,) in tablas)
        if lista:
            con.execute(f"truncate {lista} restart identity cascade")
        con.execute("truncate auditoria.descartes, auditoria.mapa_duplicados restart identity")
