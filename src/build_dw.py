"""Construcción completa e idempotente del Modelo Estrella (`limpio` -> `dw`) — Fase 9.

Qué hace, en orden:
  1. Verifica que la sesión corra en hora argentina (`America/Argentina/Buenos_Aires`,
     fijada en `src/db.py`) y que las tablas base de `limpio` estén pobladas.
  2. Crea y carga `dw.ipc` desde `sql/dw/ipc_indec_2024_2025.csv` con `COPY`.
  3. Ejecuta en orden numérico todos los scripts de `sql/dw/NN_*.sql`:
       - Dimensiones: `dim_fecha`, `dim_territorio`, `dim_cliente`, `dim_producto`, `dim_vendedor`
       - Hechos: `fact_ventas_detalle`, `fact_pedidos`, `fact_visitas`, `fact_cartera_mensual`
     con sus claves primarias, las 17 claves foráneas explícitas e índices analíticos.
  4. Re-otorga permisos de solo lectura (`SELECT`) al rol `metabase_ro` si existe en la base,
     y ejecuta `ANALYZE` sobre todas las tablas del schema `dw`.
  5. Ejecuta 10 controles automáticos de integridad y conciliación (incluyendo cuadre al
     centavo y a la milésima de unidad entre `fact_ventas_detalle`, `fact_pedidos` y
     `fact_cartera_mensual`, alta efectiva y cobertura de claves foráneas).
  6. Prueba contra PostgreSQL las consultas reales de `sql/dashboard/` (quitando los bloques
     opcionales `[[...]]` de Metabase) para confirmar que las 4 pestañas corren sin errores.

Uso desde la raíz del repo:
  # Simulacro seguro (ejecuta todo en una transacción única y hace ROLLBACK al final):
  python src/build_dw.py --dry-run

  # Ejecución real y definitiva en RDS:
  python src/build_dw.py
"""

import argparse
import re
import sys
import time
from decimal import Decimal
from pathlib import Path

import pandas as pd
from psycopg import sql

_SRC_DIR = Path(__file__).resolve().parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from db import conectar, copy_df, simulacro_transaccional  # noqa: E402

RAIZ = _SRC_DIR.parent
DIR_SQL_DW = RAIZ / "sql" / "dw"
DIR_SQL_DASHBOARD = RAIZ / "sql" / "dashboard"
CSV_IPC = DIR_SQL_DW / "ipc_indec_2024_2025.csv"

TABLAS_LIMPIO_REQUERIDAS = (
    "sucursal",
    "zona",
    "vendedor",
    "lista_precios",
    "cliente",
    "familia_producto",
    "marca",
    "proveedor",
    "producto",
    "motivo_no_compra",
    "pedido",
    "pedido_detalle",
    "visita",
    "rechazo",
)

TABLAS_DW_ORDEN = (
    "ipc",
    "dim_fecha",
    "dim_territorio",
    "dim_cliente",
    "dim_producto",
    "dim_vendedor",
    "fact_ventas_detalle",
    "fact_pedidos",
    "fact_visitas",
    "fact_cartera_mensual",
)


def _fmt_int(n):
    return f"{int(n):,}".replace(",", ".")


def _fmt_dec(val, dec=2):
    num = float(val) if isinstance(val, (Decimal, int, float)) else float(str(val))
    entero, frac = f"{num:,.{dec}f}".split(".")
    return f"{entero.replace(',', '.')},{frac}"


def _dividir_sentencias_sql(texto):
    """Separa un archivo `.sql` en sentencias individuales respetando comentarios y comillas."""
    sentencias = []
    actual = []
    i = 0
    n = len(texto)
    en_cadena = False
    en_comentario_linea = False
    en_comentario_bloque = False

    while i < n:
        ch = texto[i]
        sig = texto[i + 1] if i + 1 < n else ""

        if en_comentario_linea:
            if ch == "\n":
                en_comentario_linea = False
                actual.append(ch)
            i += 1
            continue

        if en_comentario_bloque:
            if ch == "*" and sig == "/":
                en_comentario_bloque = False
                i += 2
            else:
                i += 1
            continue

        if en_cadena:
            actual.append(ch)
            if ch == "'":
                if sig == "'":
                    actual.append(sig)
                    i += 2
                    continue
                en_cadena = False
            i += 1
            continue

        if ch == "-" and sig == "-":
            en_comentario_linea = True
            i += 2
            continue

        if ch == "/" and sig == "*":
            en_comentario_bloque = True
            i += 2
            continue

        if ch == "'":
            en_cadena = True
            actual.append(ch)
            i += 1
            continue

        if ch == ";":
            stmt = "".join(actual).strip()
            if stmt:
                sentencias.append(stmt)
            actual = []
            i += 1
            continue

        actual.append(ch)
        i += 1

    resto = "".join(actual).strip()
    if resto:
        sentencias.append(resto)
    return sentencias


def _ejecutar_archivo_sql(con, ruta_sql):
    """Ejecuta todas las sentencias de `ruta_sql` sobre la conexión activa."""
    texto = ruta_sql.read_text(encoding="utf-8")
    sentencias = _dividir_sentencias_sql(texto)
    if not sentencias:
        raise ValueError(f"El archivo SQL está vacío: {ruta_sql}")
    for idx, stmt in enumerate(sentencias, 1):
        try:
            con.execute(stmt)
        except Exception as exc:
            raise RuntimeError(
                f"Fallo en {ruta_sql.name} (sentencia #{idx}): {exc}"
            ) from exc


def _verificar_prerequisitos(con):
    """Confirma zona horaria Argentina, archivo IPC y carga previa de `limpio`."""
    tz = con.execute("select current_setting('TimeZone')").fetchone()[0]
    if tz != "America/Argentina/Buenos_Aires":
        raise RuntimeError(
            f"Zona horaria de sesión inesperada: {tz!r}. "
            "Debe ser 'America/Argentina/Buenos_Aires' (usar siempre src/db.py)."
        )

    if not CSV_IPC.is_file():
        raise RuntimeError(f"No se encontró el archivo IPC: {CSV_IPC}")

    existentes = {
        t
        for (t,) in con.execute(
            """
            select table_name
            from information_schema.tables
            where table_schema = 'limpio' and table_type = 'BASE TABLE'
            """
        ).fetchall()
    }
    faltan = [t for t in TABLAS_LIMPIO_REQUERIDAS if t not in existentes]
    if faltan:
        raise RuntimeError(
            f"Faltan tablas en `limpio`: {faltan}. "
            "Ejecutar primero `ddl_limpio.sql` y `python src/run_limpieza.py`."
        )

    vacias = []
    for t in TABLAS_LIMPIO_REQUERIDAS:
        cnt = con.execute(
            sql.SQL("select count(*) from limpio.{}").format(sql.Identifier(t))
        ).fetchone()[0]
        if cnt == 0:
            vacias.append(t)
    if vacias:
        raise RuntimeError(
            f"Hay tablas requeridas vacías en `limpio`: {vacias}. "
            "Ejecutar primero `python src/run_limpieza.py`."
        )


def _cargar_ipc():
    """Ejecuta `00_ipc.sql` y carga los 24 meses del CSV oficial con `copy_df`."""
    ruta_00 = DIR_SQL_DW / "00_ipc.sql"
    if not ruta_00.is_file():
        raise RuntimeError(f"Falta {ruta_00}")

    df_ipc = pd.read_csv(
        CSV_IPC,
        dtype={"mes": "string"},
    )
    cols_esperadas = ["mes", "variacion_mensual_pct", "indice_base_dic2023_100"]
    if list(df_ipc.columns) != cols_esperadas:
        raise ValueError(
            f"Columnas inesperadas en {CSV_IPC.name}: {list(df_ipc.columns)} "
            f"(esperadas: {cols_esperadas})"
        )
    df_ipc["mes"] = df_ipc["mes"].str.strip()
    if len(df_ipc) != 24 or "2025-12" not in set(df_ipc["mes"]):
        raise ValueError(
            f"{CSV_IPC.name} debe contener los 24 meses 2024-01..2025-12 "
            f"(filas leídas: {len(df_ipc)})."
        )

    with conectar() as con:
        _ejecutar_archivo_sql(con, ruta_00)
    return copy_df(df_ipc, "ipc", schema="dw")


def _tabla_objetivo_de_script(nombre_archivo):
    """`03_dim_cliente.sql` -> `dim_cliente`."""
    sin_ext = nombre_archivo[:-4] if nombre_archivo.endswith(".sql") else nombre_archivo
    partes = sin_ext.split("_", 1)
    return partes[1] if len(partes) == 2 else sin_ext


def _otorgar_permisos_y_analizar(con, dry_run=False):
    """Otorga `SELECT` a `metabase_ro` (si existe) y actualiza estadísticas con `ANALYZE`."""
    existe_rol = con.execute(
        "select 1 from pg_roles where rolname = 'metabase_ro'"
    ).fetchone()
    if existe_rol:
        con.execute("grant usage on schema dw to metabase_ro")
        con.execute("grant select on all tables in schema dw to metabase_ro")
        print("   Permisos SELECT otorgados a `metabase_ro` sobre todas las tablas de `dw`.")
    else:
        print("   Aviso: el rol `metabase_ro` no existe en esta instancia (se omite GRANT).")

    if not dry_run:
        for tabla in TABLAS_DW_ORDEN:
            con.execute(sql.SQL("analyze dw.{}").format(sql.Identifier(tabla)))
        print("   Estadísticas actualizadas (`ANALYZE` en las 10 tablas de `dw`).")


def _verificar_dw(con):
    """Verifica invariantes estructurales, FKs y conciliación exacta entre hechos."""
    print("\n>> Verificando integridad y conciliación del schema `dw`...", flush=True)
    errores = []

    # 1. IPC y dim_fecha
    n_ipc = con.execute("select count(*) from dw.ipc").fetchone()[0]
    n_fecha, min_f, max_f, factor_dic25 = con.execute(
        """
        select
            count(*),
            min(fecha),
            max(fecha),
            max(factor_a_dic2025) filter (where anio_mes = '2025-12')
        from dw.dim_fecha
        """
    ).fetchone()
    if n_ipc != 24:
        errores.append(f"dw.ipc tiene {n_ipc} filas (esperadas: 24)")
    if n_fecha != 731 or str(min_f) != "2024-01-01" or str(max_f) != "2025-12-31":
        errores.append(
            f"dw.dim_fecha fuera de rango: filas={n_fecha}, rango={min_f}..{max_f}"
        )
    if Decimal(str(factor_dic25)) != Decimal("1.000000"):
        errores.append(f"factor_a_dic2025 en 2025-12 = {factor_dic25} (esperado: 1.000000)")

    # 2. Conteo 1:1 de dimensiones contra `limpio`
    pares_dims = [
        ("dim_territorio", "zona"),
        ("dim_cliente", "cliente"),
        ("dim_producto", "producto"),
        ("dim_vendedor", "vendedor"),
    ]
    for t_dw, t_lim in pares_dims:
        c_dw = con.execute(
            sql.SQL("select count(*) from dw.{}").format(sql.Identifier(t_dw))
        ).fetchone()[0]
        c_lim = con.execute(
            sql.SQL("select count(*) from limpio.{}").format(sql.Identifier(t_lim))
        ).fetchone()[0]
        if c_dw != c_lim:
            errores.append(f"dw.{t_dw} ({c_dw}) != limpio.{t_lim} ({c_lim})")

    # 3. Claves foráneas declaradas en `dw` (17 esperadas)
    n_fks = con.execute(
        """
        select count(*)
        from pg_constraint c
        join pg_namespace n on n.oid = c.connamespace
        where n.nspname = 'dw' and c.contype = 'f'
        """
    ).fetchone()[0]
    if n_fks != 17:
        errores.append(f"Se encontraron {n_fks} FKs en `dw` (esperadas: 17)")

    # 4. Cuadre exacto por construcción entre los 3 hechos comerciales
    v_det_nom, v_det_real, u_det = con.execute(
        """
        select
            coalesce(sum(importe_neto_nominal), 0),
            coalesce(sum(importe_neto_real), 0),
            coalesce(sum(cantidad_unidades), 0)
        from dw.fact_ventas_detalle
        """
    ).fetchone()

    v_ped_nom, v_ped_real, u_ped, ped_ent = con.execute(
        """
        select
            coalesce(sum(venta_neta_nominal), 0),
            coalesce(sum(venta_neta_real), 0),
            coalesce(sum(cantidad_unidades), 0),
            count(*) filter (where es_entregado)
        from dw.fact_pedidos
        """
    ).fetchone()

    v_car_nom, v_car_real, ped_car = con.execute(
        """
        select
            coalesce(sum(venta_neta_nominal), 0),
            coalesce(sum(venta_neta_real), 0),
            coalesce(sum(cantidad_pedidos_entregados), 0)
        from dw.fact_cartera_mensual
        """
    ).fetchone()

    if v_det_real != v_ped_real or v_ped_real != v_car_real:
        errores.append(
            f"Desfase en venta_neta_real: detalle={v_det_real}, "
            f"pedidos={v_ped_real}, cartera={v_car_real}"
        )
    if v_det_nom != v_ped_nom or v_ped_nom != v_car_nom:
        errores.append(
            f"Desfase en venta_neta_nominal: detalle={v_det_nom}, "
            f"pedidos={v_ped_nom}, cartera={v_car_nom}"
        )
    if u_det != u_ped:
        errores.append(
            f"Desfase en cantidad_unidades: detalle={u_det} != pedidos={u_ped}"
        )
    if ped_ent != ped_car:
        errores.append(
            f"Desfase en pedidos entregados: fact_pedidos={ped_ent} != fact_cartera_mensual={ped_car}"
        )

    # 5. Alta efectiva y ventanas de `fact_cartera_mensual`
    filas_antes_alta = con.execute(
        """
        select count(*)
        from dw.fact_cartera_mensual fcm
        join dw.dim_cliente dc on dc.cliente_id = fcm.cliente_id
        where dc.fecha_alta is not null
          and fcm.mes_fecha < date_trunc('month', dc.fecha_alta)::date
        """
    ).fetchone()[0]
    if filas_antes_alta != 0:
        errores.append(
            f"fact_cartera_mensual tiene {filas_antes_alta} filas anteriores al mes de alta"
        )

    act_antes_alta = con.execute(
        """
        select
            (select count(*)
             from dw.fact_pedidos fp
             join dw.dim_cliente dc on dc.cliente_id = fp.cliente_id
             where dc.fecha_alta is not null and fp.fecha < dc.fecha_alta)
          + (select count(*)
             from dw.fact_visitas fv
             join dw.dim_cliente dc on dc.cliente_id = fv.cliente_id
             where dc.fecha_alta is not null and fv.fecha < dc.fecha_alta)
        """
    ).fetchone()[0]
    if act_antes_alta != 0:
        errores.append(
            f"Existen {act_antes_alta} pedidos/visitas con fecha anterior a dim_cliente.fecha_alta"
        )

    clientes_alta_ajustada = con.execute(
        """
        select count(*)
        from dw.dim_cliente dc
        join limpio.cliente lc on lc.id = dc.cliente_id
        where dc.fecha_alta is distinct from lc.fecha_alta
        """
    ).fetchone()[0]

    # 6. Consistencia de `origen` anonimizado y flags de cartera
    origenes_invalidos = con.execute(
        """
        select count(*)
        from dw.fact_pedidos
        where origen not in ('preventa', 'whatsapp', 'telefono', 'oficina', 'sin_dato')
        """
    ).fetchone()[0]
    if origenes_invalidos != 0:
        errores.append(f"fact_pedidos tiene {origenes_invalidos} filas con origen inválido")

    inconsistencias_cartera = con.execute(
        """
        select count(*)
        from dw.fact_cartera_mensual
        where (fue_visitado_por_asignado and not fue_visitado_en_mes)
           or ((compro_en_mes or fue_visitado_en_mes) and not es_activo_cartera)
        """
    ).fetchone()[0]
    if inconsistencias_cartera != 0:
        errores.append(
            f"fact_cartera_mensual tiene {inconsistencias_cartera} filas con flags inconsistentes"
        )

    print(f"   - Venta neta real (dic-2025) conciliada en los 3 hechos : $ {_fmt_dec(v_ped_real)}")
    print(f"   - Venta neta nominal conciliada en los 3 hechos         : $ {_fmt_dec(v_ped_nom)}")
    print(f"   - Unidades netas entregadas (detalle == pedidos)        : {_fmt_dec(u_ped, 3)}")
    print(f"   - Pedidos entregados (fact_pedidos == cartera_mensual)  : {_fmt_int(ped_ent)}")
    print(f"   - Clientes con fecha_alta ajustada por actividad previa : {_fmt_int(clientes_alta_ajustada)}")
    print(f"   - Claves foráneas activas en schema `dw`                : {n_fks}/17")

    if errores:
        detalle = "\n  - ".join(errores)
        raise RuntimeError(f"Fallaron controles del DW:\n  - {detalle}")
    print("   Controles de integridad y conciliación del DW: OK.")


def _validar_consultas_dashboard(con):
    """Prueba todas las consultas SQL de `sql/dashboard/` quitando bloques `[[...]]`."""
    if not DIR_SQL_DASHBOARD.is_dir():
        return

    archivos = sorted(DIR_SQL_DASHBOARD.rglob("*.sql"))
    if not archivos:
        return

    print(f"\n>> Probando las {len(archivos)} consultas de `sql/dashboard/` contra `dw`...", flush=True)
    fallidas = []
    for idx, ruta in enumerate(archivos, 1):
        rel = ruta.relative_to(RAIZ)
        texto = ruta.read_text(encoding="utf-8")
        limpio_sql = re.sub(r"\[\[[\s\S]*?\]\]", "", texto).strip().rstrip(";").strip()
        sp = f"sp_dash_{idx}"
        con.execute(f"savepoint {sp}")
        try:
            con.execute(f"select * from (\n{limpio_sql}\n) as _q_check limit 5").fetchall()
        except Exception as exc:
            con.execute(f"rollback to savepoint {sp}")
            fallidas.append((str(rel), str(exc).strip()))
        finally:
            con.execute(f"release savepoint {sp}")

    if fallidas:
        detalle = "\n".join(f"  - {r}: {msg}" for r, msg in fallidas)
        raise RuntimeError(
            f"Fallaron {len(fallidas)}/{len(archivos)} consultas de `sql/dashboard/`:\n{detalle}"
        )
    print(f"   {len(archivos)}/{len(archivos)} consultas del dashboard ejecutadas sin errores.")


def _construir_dw(dry_run=False, validar_dashboard=True):
    t0 = time.time()
    archivos_sql = sorted(
        p for p in DIR_SQL_DW.glob("[0-9][0-9]_*.sql") if p.name != "00_ipc.sql"
    )
    if not archivos_sql:
        raise RuntimeError(f"No se encontraron scripts `NN_*.sql` en {DIR_SQL_DW}")

    print(">> Verificando prerequisitos (`TimeZone`, `limpio` e IPC)...", flush=True)
    with conectar() as con:
        _verificar_prerequisitos(con)

    print("\n>> [00_ipc.sql] Cargando `dw.ipc` desde CSV...", flush=True)
    t_ipc = time.time()
    filas_ipc = _cargar_ipc()
    print(f"   dw.ipc: {_fmt_int(filas_ipc)} filas ({time.time() - t_ipc:.1f} s)", flush=True)

    resumen_filas = [("ipc", filas_ipc)]
    for ruta in archivos_sql:
        tb = time.time()
        tabla = _tabla_objetivo_de_script(ruta.name)
        print(f"\n>> [{ruta.name}] Construyendo `dw.{tabla}`...", flush=True)
        with conectar() as con:
            _ejecutar_archivo_sql(con, ruta)
            n_filas = con.execute(
                sql.SQL("select count(*) from dw.{}").format(sql.Identifier(tabla))
            ).fetchone()[0]
        resumen_filas.append((tabla, n_filas))
        print(
            f"   dw.{tabla}: {_fmt_int(n_filas)} filas ({time.time() - tb:.1f} s)",
            flush=True,
        )

    print("\n>> Aplicando permisos y estadísticas...", flush=True)
    with conectar() as con:
        _otorgar_permisos_y_analizar(con, dry_run=dry_run)

    with conectar() as con:
        _verificar_dw(con)
        if validar_dashboard:
            _validar_consultas_dashboard(con)

    print("\n" + "=" * 54)
    print(f"{'Tabla en schema dw':<32} {'Filas cargadas':>20}")
    print("-" * 54)
    for tabla, filas in resumen_filas:
        print(f"{'dw.' + tabla:<32} {_fmt_int(filas):>20}")
    print("=" * 54)
    print(f">> Tiempo total de construcción del DW: {time.time() - t0:.1f} s.", flush=True)


def correr(dry_run=False, validar_dashboard=True):
    if dry_run:
        print("=== MODO SIMULACRO (--dry-run): transacción única con ROLLBACK garantizado ===")
        with simulacro_transaccional():
            _construir_dw(dry_run=True, validar_dashboard=validar_dashboard)
        print("=== ROLLBACK ejecutado: el schema `dw` en RDS quedó sin cambios ===")
    else:
        print("=== EJECUCIÓN REAL: construyendo y poblando el schema `dw` en RDS ===")
        _construir_dw(dry_run=False, validar_dashboard=validar_dashboard)
        print("=== Schema `dw` construido, validado y confirmado en RDS ===")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Construcción del Modelo Estrella (schema limpio -> schema dw)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Construye y valida todo `dw` + consultas del dashboard y hace ROLLBACK al final",
    )
    parser.add_argument(
        "--sin-validar-dashboard",
        action="store_true",
        help="Omite la prueba automática de las consultas SQL de `sql/dashboard/`",
    )
    args = parser.parse_args()
    try:
        correr(
            dry_run=args.dry_run,
            validar_dashboard=not args.sin_validar_dashboard,
        )
    except (RuntimeError, ValueError) as err:
        sys.exit(f"\nERROR: {err}")
