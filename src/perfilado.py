"""Perfilado del schema `sucio`: una ficha por columna y los controles contra las reglas de `limpio`.

Qué hace:
  1. Recorre todas las tablas de `sucio` y le saca a cada columna una ficha: nulos, vacíos,
     valores distintos, mínimo y máximo, los valores más frecuentes (si son pocos) y las
     "formas" del texto (cada dígito se cambia por 9 y cada letra por A).
  2. Compara los datos de `sucio` con las reglas de `limpio` (sql/transaccional/ddl_limpio.sql):
     obligatorios (NOT NULL), únicos (UNIQUE), valores permitidos (CHECK) y referencias
     a otras tablas (claves foráneas, para encontrar huérfanos).
  3. Escribe todo en `reportes/perfilado.md`.

Toda la cuenta la hace la base: el script solo manda consultas y arma el informe, así que
no ocupa memoria en la EC2. Solo lee: no modifica nada en la base.

Uso (desde la raíz del repo, con el entorno activado y el .env completo):

    python src/perfilado.py                          # todas las tablas
    python src/perfilado.py --tablas cliente,pedido  # solo algunas
    python src/perfilado.py --salida /tmp/prueba.md  # otro archivo de salida

Requiere que existan los schemas `sucio` y `limpio` (Fases 4 y 5 del plan).
"""

import argparse
import time
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import psycopg
from psycopg import sql

from db import conectar

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "reportes" / "perfilado.md"

MAX_CATEGORICA = 30     # hasta cuántos valores distintos se listan todos
MAX_FORMAS = 15         # con más formas que esto, la columna se toma como texto libre
TOP_FORMAS = 12         # cuántas formas se muestran

TEXTO = {"text", "character varying", "character"}
NUMERO = {"integer", "bigint", "smallint", "numeric", "real", "double precision"}
FECHA = {"date", "timestamp without time zone", "timestamp with time zone"}

# Claves "de negocio" que no están como UNIQUE en limpio pero el plan pide revisar
# (Fase 6): duplicados de clientes y productos escritos de otra forma.
CLAVES_EXTRA = {
    "cliente": [("razon_social", "direccion")],
    "producto": [("descripcion",)],
}

FORMA_SQL = ("regexp_replace(regexp_replace({c}, '[0-9]', '9', 'g'), "
             "'[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]', 'A', 'g')")
# En columnas que tienen que ser números, la cantidad de dígitos no importa: '1234,5' y
# '12,75' tienen la misma forma ('9,9'). Así quedan a la vista los separadores y símbolos.
FORMA_NUM_SQL = "regexp_replace(" + FORMA_SQL + ", '9+', '9', 'g')"
NORM_SQL = ("translate(upper(btrim(regexp_replace({c}::text, '\\s+', ' ', 'g'))), "
            "'ÁÉÍÓÚÜ', 'AEIOUU')")


# --------------------------------------------------------------------------- consultas

def q(con, consulta, params=None):
    return con.execute(consulta, params).fetchall()


def q1(con, consulta, params=None):
    return con.execute(consulta, params).fetchone()


def ident(*partes):
    return sql.Identifier(*partes)


def tablas_de(con, schema):
    return [t for (t,) in q(con, """
        select c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
        where n.nspname = %s and c.relkind = 'r' order by c.oid""", (schema,))]


def columnas_de(con, schema):
    """{tabla: [(columna, tipo, admite_nulos)]} en el orden del DDL."""
    out = {}
    for t, c, tipo, nul in q(con, """
            select table_name, column_name, data_type, is_nullable = 'YES'
            from information_schema.columns where table_schema = %s
            order by table_name, ordinal_position""", (schema,)):
        out.setdefault(t, []).append((c, tipo, nul))
    return out


def restricciones_limpio(con):
    """Reglas de limpio: [(tabla, tipo, nombre, columnas, definición, tabla_padre, columnas_padre)]."""
    filas = q(con, """
        select cl.relname, co.contype, co.conname,
               array(select a.attname from unnest(co.conkey) with ordinality k(n, i)
                     join pg_attribute a on a.attrelid = co.conrelid and a.attnum = k.n order by k.i),
               pg_get_constraintdef(co.oid),
               fcl.relname,
               array(select a.attname from unnest(co.confkey) with ordinality k(n, i)
                     join pg_attribute a on a.attrelid = co.confrelid and a.attnum = k.n order by k.i)
        from pg_constraint co
        join pg_class cl on cl.oid = co.conrelid
        join pg_namespace n on n.oid = cl.relnamespace
        left join pg_class fcl on fcl.oid = co.confrelid
        where n.nspname = 'limpio' and co.contype in ('u', 'c', 'f')
        order by cl.relname, co.contype, co.conname""")
    return filas


# --------------------------------------------------------------------------- fichas

def stats_basicas(con, tabla, cols):
    """Una sola pasada por la tabla: filas, y por columna nulos, vacíos y distintos."""
    partes = [sql.SQL("count(*)")]
    for c, tipo, _ in cols:
        partes.append(sql.SQL("count(*) filter (where {} is null)").format(ident(c)))
        if tipo in TEXTO:
            partes.append(sql.SQL("count(*) filter (where btrim({}) = '')").format(ident(c)))
        else:
            partes.append(sql.SQL("0"))
        partes.append(sql.SQL("count(distinct {})").format(ident(c)))
    fila = q1(con, sql.SQL("select {} from {}").format(sql.SQL(", ").join(partes), ident("sucio", tabla)))
    filas = fila[0]
    out = {}
    for i, (c, _, _) in enumerate(cols):
        out[c] = {"nulos": fila[1 + 3 * i], "vacios": fila[2 + 3 * i], "distintos": fila[3 + 3 * i]}
    return filas, out


def rango(con, tabla, col, tipo):
    agg = "min({c}), max({c})" + (", avg({c})" if tipo in NUMERO else ", null")
    return q1(con, sql.SQL("select " + agg + " from {t}").format(c=ident(col), t=ident("sucio", tabla)))


def valores(con, tabla, col):
    return q(con, sql.SQL("select {c}::text, count(*) from {t} group by 1 order by 2 desc, 1")
             .format(c=ident(col), t=ident("sucio", tabla)))


def formas(con, tabla, col, numerica=False):
    forma = sql.SQL(FORMA_NUM_SQL if numerica else FORMA_SQL).format(c=ident(col))
    return q(con, sql.SQL("""
        select {f} as forma, count(*), min({c}), min(id), max(id), count(*) over ()
        from {t} where {c} is not null group by 1 order by 2 desc limit %s""")
             .format(f=forma, c=ident(col), t=ident("sucio", tabla)), (TOP_FORMAS,))


# --------------------------------------------------------------------------- reglas

def control(con, consulta, params=None):
    """Devuelve (filas que no cumplen, None) o (None, motivo si no se pudo evaluar)."""
    try:
        return q1(con, consulta, params)[0], None
    except psycopg.Error as e:
        return None, str(e).splitlines()[0]


def ctl_unico(con, tabla, cols, normalizado=False):
    """Filas que sobran: si un valor aparece 3 veces, sobran 2."""
    if normalizado:
        expr = [sql.SQL(NORM_SQL).format(c=ident(c)) for c in cols]
    else:
        expr = [ident(c) for c in cols]
    no_nulos = sql.SQL(" and ").join(sql.SQL("{} is not null").format(ident(c)) for c in cols)
    return control(con, sql.SQL("""
        select coalesce(sum(n - 1), 0) from (
            select count(*) n from {t} where {nn} group by {g} having count(*) > 1) x""")
                   .format(t=ident("sucio", tabla), nn=no_nulos, g=sql.SQL(", ").join(expr)))


def ctl_huerfanos(con, tabla, cols, padre, cols_padre):
    hijo_no_nulo = sql.SQL(" and ").join(sql.SQL("h.{} is not null").format(ident(c)) for c in cols)
    cruce = sql.SQL(" and ").join(
        sql.SQL("p.{}::text = h.{}::text").format(ident(pc), ident(c)) for c, pc in zip(cols, cols_padre))
    return control(con, sql.SQL("""
        select count(*) from {t} h where {nn}
        and not exists (select 1 from {tp} p where {cruce})""")
                   .format(t=ident("sucio", tabla), nn=hijo_no_nulo,
                           tp=ident("sucio", padre), cruce=cruce))


def ctl_check(con, tabla, definicion):
    expr = definicion.removeprefix("CHECK ").removesuffix(" NOT VALID")
    return control(con, sql.SQL("select count(*) from {t} where not " + expr.replace("{", "{{").replace("}", "}}"))
                   .format(t=ident("sucio", tabla)))


# --------------------------------------------------------------------------- informe

def num(n):
    return "—" if n is None else f"{n:,}".replace(",", ".")


def pct(n, total):
    return "" if not total or not n else f" ({100 * n / total:.1f} %)".replace(".", ",")


def celda(v, largo=40):
    if v is None:
        return "*(nulo)*"
    s = str(v)
    if isinstance(v, Decimal):
        v = float(v)
    if isinstance(v, float):
        s = f"{v:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    s = s.replace("|", "\\|").replace("\n", " ")
    if s.strip() == "":
        return f"`'{s}'` *(vacío)*"
    return (s[:largo] + "…") if len(s) > largo else s


def celda_forma(f):
    if f is None or f.strip() == "":
        return celda(f)
    return "`" + celda(f).replace("`", "'") + "`"


def perfilar(tablas_pedidas=None, salida=SALIDA):
    t0 = time.time()
    with conectar(autocommit=True) as con:
        con.execute("set statement_timeout = '10min'")
        tablas = tablas_de(con, "sucio")
        if not tablas:
            raise SystemExit("El schema sucio no tiene tablas: falta la carga (Fase 4).")
        if tablas_pedidas:
            faltan = set(tablas_pedidas) - set(tablas)
            if faltan:
                raise SystemExit(f"No existen en sucio: {', '.join(sorted(faltan))}")
            tablas = [t for t in tablas if t in tablas_pedidas]
        cols_sucio = columnas_de(con, "sucio")
        cols_limpio = columnas_de(con, "limpio")
        if not cols_limpio:
            raise SystemExit("El schema limpio no existe: correr sql/transaccional/ddl_limpio.sql (Fase 5).")
        reglas = restricciones_limpio(con)

        hallazgos = []      # (tabla, columnas, regla, filas que no cumplen)
        no_evaluables = []  # (tabla, regla, motivo)
        resumen = []        # (tabla, filas, columnas)
        fichas = []         # texto markdown por tabla

        for tabla in tablas:
            print(f"  {tabla}...", flush=True)
            cols = cols_sucio[tabla]
            limpio = {c: (tipo, nul) for c, tipo, nul in cols_limpio.get(tabla, [])}
            filas, st = stats_basicas(con, tabla, cols)
            resumen.append((tabla, filas, len(cols)))

            # --- ficha de cada columna
            md = [f"### `{tabla}` — {num(filas)} filas", "",
                  "| Columna | Tipo en sucio | Tipo en limpio | Obligatoria | Nulos | Vacíos | Distintos | Mínimo | Máximo | Promedio |",
                  "| --- | --- | --- | :---: | ---: | ---: | ---: | --- | --- | ---: |"]
            detalle = []
            for c, tipo, _ in cols:
                s = st[c]
                tipo_l, nul_l = limpio.get(c, (None, True))
                obligatoria = "sí" if tipo_l and not nul_l else ""
                mn = mx = prom = None
                es_clave = c == "id" or c.endswith("_id")
                if not es_clave and (tipo in NUMERO or tipo in FECHA) and s["distintos"]:
                    mn, mx, prom = rango(con, tabla, c, tipo)
                tipo_l_txt = tipo_l or "*(no existe)*"
                if tipo_l and tipo_l != tipo:
                    tipo_l_txt = f"**{tipo_l}**"
                md.append(
                    f"| `{c}` | {tipo} | {tipo_l_txt} | {obligatoria} | {num(s['nulos'])}{pct(s['nulos'], filas)} "
                    f"| {num(s['vacios']) if tipo in TEXTO else ''} | {num(s['distintos'])} "
                    f"| {celda(mn, 25) if mn is not None else ''} | {celda(mx, 25) if mx is not None else ''} "
                    f"| {celda(round(float(prom), 2)) if prom is not None else ''} |")

                if tipo_l and not nul_l and s["nulos"]:
                    hallazgos.append((tabla, c, "obligatoria (NOT NULL) y tiene nulos", s["nulos"]))

                if es_clave or not s["distintos"]:
                    continue
                if (tipo in TEXTO or tipo == "boolean") and s["distintos"] <= MAX_CATEGORICA:
                    vals = valores(con, tabla, c)
                    detalle += [f"**`{c}`: valores y cuántas veces aparece cada uno**", "",
                                "| Valor | Filas |", "| --- | ---: |"]
                    detalle += [f"| {celda(v)} | {num(n)} |" for v, n in vals] + [""]
                elif tipo in TEXTO:
                    debe_ser = tipo_l if tipo_l and tipo_l != tipo else None
                    fs = formas(con, tabla, c, numerica=debe_ser in NUMERO)
                    n_formas = fs[0][5] if fs else 0
                    if n_formas > MAX_FORMAS and not debe_ser:
                        detalle += [f"**`{c}`**: texto libre, {num(n_formas)} formas distintas.", ""]
                        continue
                    titulo = f"**`{c}`: formas del texto**"
                    if debe_ser:
                        titulo += f" (en limpio es `{debe_ser}`: hay que convertirlo)"
                    if debe_ser in NUMERO:
                        titulo += ". Cada grupo de dígitos se muestra como un solo 9"
                    detalle += [titulo + f" — {num(n_formas)} formas distintas", "",
                                "| Forma | Filas | Menor valor (orden alfabético) | Id mínimo | Id máximo |",
                                "| --- | ---: | --- | ---: | ---: |"]
                    detalle += [f"| {celda_forma(f)} | {num(n)} | {celda(ej)} | {num(lo)} | {num(hi)} |"
                                for f, n, ej, lo, hi, _ in fs]
                    if n_formas > TOP_FORMAS:
                        detalle.append(f"| *(otras {num(n_formas - TOP_FORMAS)})* | | | | |")
                    detalle.append("")
            fichas += md + [""] + detalle

            # --- reglas de limpio que afectan a esta tabla
            for t, tipo_r, nombre, rcols, defi, padre, pcols in reglas:
                if t != tabla:
                    continue
                if tipo_r == "u":
                    n, err = ctl_unico(con, tabla, rcols)
                    etiqueta = f"único: {', '.join(rcols)}"
                    if err:
                        no_evaluables.append((tabla, etiqueta, err))
                    elif n:
                        hallazgos.append((tabla, ", ".join(rcols), "único (UNIQUE) y tiene repetidos", n))
                    if any(limpio.get(c, ("",))[0] in TEXTO for c in rcols):
                        n2, err2 = ctl_unico(con, tabla, rcols, normalizado=True)
                        if not err2 and n2 and n2 != (n or 0):
                            hallazgos.append((tabla, ", ".join(rcols),
                                              "repetidos al normalizar mayúsculas, espacios y acentos", n2))
                elif tipo_r == "f":
                    n, err = ctl_huerfanos(con, tabla, rcols, padre, pcols)
                    if err:
                        no_evaluables.append((tabla, f"referencia a {padre}", err))
                    elif n:
                        hallazgos.append((tabla, ", ".join(rcols), f"huérfanos: apunta a un `{padre}` que no existe", n))
                elif tipo_r == "c":
                    n, err = ctl_check(con, tabla, defi)
                    if err:
                        no_evaluables.append((tabla, f"`{defi}`", err))
                    elif n:
                        hallazgos.append((tabla, ", ".join(rcols), f"no cumple `{defi}`", n))

            for claves in CLAVES_EXTRA.get(tabla, []):
                if all(c in st for c in claves):
                    n, err = ctl_unico(con, tabla, claves, normalizado=True)
                    if not err and n:
                        hallazgos.append((tabla, ", ".join(claves),
                                          "posibles duplicados: mismo valor al normalizar (revisar a mano)", n))

    # ----------------------------------------------------------------------- escribir
    duracion = time.time() - t0
    por_tabla = {}
    for t, *_ in hallazgos:
        por_tabla[t] = por_tabla.get(t, 0) + 1

    out = [
        "# Perfilado del schema `sucio`", "",
        f"Generado el {datetime.now():%Y-%m-%d %H:%M} con `src/perfilado.py` ({duracion:.0f} segundos).",
        "",
        "Cómo leerlo: la primera parte compara los datos con las reglas de `limpio` "
        "(`sql/transaccional/ddl_limpio.sql`) y lista lo que no las cumple. La segunda tiene "
        "una ficha por tabla: un renglón por columna y, debajo, los valores de las columnas con "
        "pocos valores distintos y las \"formas\" del texto (cada dígito pasa a 9 y cada letra a A). "
        "Lo que no aparece como hallazgo igual puede estar mal: los duplicados escritos distinto, "
        "los valores fuera de escala y los formatos mezclados se ven en las fichas.",
        "",
        "## Resumen", "",
        "| Tabla | Filas | Columnas | Reglas de limpio que no se cumplen |",
        "| --- | ---: | ---: | ---: |",
    ]
    out += [f"| [`{t}`](#{t}--{num(f).replace('.', '')}-filas) | {num(f)} | {c} | {por_tabla.get(t, '')} |"
            for t, f, c in resumen]
    out += ["", "## Hallazgos contra las reglas de `limpio`", "",
            "Filas de `sucio` que hoy no entrarían en `limpio`, o que el plan pide revisar. "
            "Cada una tiene que terminar en una decisión de `docs/decisiones_limpieza.md`.", "",
            "| Tabla | Columnas | Regla | Filas que no cumplen |",
            "| --- | --- | --- | ---: |"]
    out += [f"| `{t}` | `{c}` | {r} | {num(n)} |" for t, c, r, n in hallazgos] or ["| — | — | sin hallazgos | |"]
    if no_evaluables:
        out += ["", "### Reglas que no se pueden controlar sobre `sucio`", "",
                "Casi siempre es porque la columna es texto en `sucio` y la regla compara números o fechas. "
                "Se controlan después de convertir la columna, al cargar en `limpio`.", "",
                "| Tabla | Regla | Motivo |", "| --- | --- | --- |"]
        out += [f"| `{t}` | {r} | {celda(m, 90)} |" for t, r, m in no_evaluables]
    out += ["", "## Fichas por tabla", ""] + fichas

    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Listo: {salida} ({len(hallazgos)} hallazgos, {duracion:.0f} s)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Perfilado del schema sucio")
    ap.add_argument("--tablas", help="lista separada por comas (por defecto, todas)")
    ap.add_argument("--salida", default=str(SALIDA), help="archivo markdown de salida")
    args = ap.parse_args()
    pedidas = [t.strip() for t in args.tablas.split(",")] if args.tablas else None
    perfilar(pedidas, args.salida)
