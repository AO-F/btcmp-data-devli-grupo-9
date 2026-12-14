"""Limpieza de Preventa y pedidos: sucio -> limpio.

Tablas: registro_gps, visita, pedido, pedido_detalle, autorizacion_crediticia y
autorizacion_bonificacion. Cada regla aplica una decisión de docs/decisiones_limpieza.md.

Requisitos antes de correrlo (ver la sección "Dependencias entre grupos" de ese documento):
  - En limpio ya tienen que estar vendedor, cliente, usuario, motivo_no_compra, producto,
    bonificacion y carga.
  - En limpio.producto tiene que existir el producto comodín con descripción "DESCONOCIDO".
  - Si hay clientes o productos fusionados, sus mapas tienen que estar en
    auditoria.mapa_duplicados con entidad 'cliente' y 'producto'.

Uso, desde la raíz del repo:

    python src/limpieza/preventa_pedidos.py

Se puede correr de nuevo: primero borra lo que esta sección cargó en limpio y en auditoria.
Al final imprime cuántas filas tocó cada regla, para completar "Filas afectadas".
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from db import conectar, copy_df, ejecutar, leer, leer_por_bloques  # noqa: E402
from utils import descartes, parse_fecha, parse_monto  # noqa: E402

TABLAS = ["autorizacion_bonificacion", "autorizacion_crediticia", "pedido_detalle",
          "pedido", "visita", "registro_gps"]   # en orden de borrado (hijas primero)

conteo = Counter()   # (tabla, regla) -> filas


def anotar(tabla, regla, n):
    n = int(n)
    if n:
        conteo[(tabla, regla)] += n


# --------------------------------------------------------------------------- utilidades

def ids(tabla, schema="limpio"):
    return set(leer(f"select id from {schema}.{tabla}")["id"])


def mapa(entidad):
    m = leer("select id_viejo, id_bueno from auditoria.mapa_duplicados where entidad = %(e)s",
             {"e": entidad})
    return dict(zip(m.id_viejo, m.id_bueno))


def aplicar_mapa(serie, m):
    """Reemplaza los ids viejos por los buenos según un mapa de duplicados."""
    if not m:
        return serie
    return serie.map(lambda x: m.get(x, x) if pd.notna(x) else x).astype(serie.dtype)


def exigir_cargadas(*tablas):
    vacias = [t for t in tablas if leer(f"select exists (select 1 from limpio.{t}) as hay").hay[0] is False]
    if vacias:
        raise SystemExit(f"Faltan cargar en limpio: {', '.join(vacias)}. Son de otros grupos y van antes.")


def descartar(df, tabla, motivo, id_col="id"):
    if len(df):
        copy_df(descartes(df, tabla, motivo, id_col=id_col), "descartes", schema="auditoria")
        anotar(tabla, f"descartado: {motivo}", len(df))


def vaciar(forzar=False):
    """Vacía lo que esta sección cargó antes, para poder correr de nuevo desde cero.

    Usa TRUNCATE y no DELETE: borrar fila por fila obliga a Postgres a revisar, por cada fila,
    las tablas que la referencian, y con cientos de miles de visitas tarda horas.
    TRUNCATE exige vaciar también las tablas de otros grupos que apuntan a estas
    (comprobante, rechazo, devolucion...). Solo se hace si esas tablas están vacías,
    salvo con `forzar=True`.
    """
    otras = leer("""select distinct cl.relname as tabla
                    from pg_constraint co
                    join pg_class cl on cl.oid = co.conrelid
                    join pg_class ref on ref.oid = co.confrelid
                    join pg_namespace n on n.oid = cl.relnamespace
                    where co.contype = 'f' and n.nspname = 'limpio'
                      and ref.relname = any(%(t)s) and not cl.relname = any(%(t)s)""", {"t": TABLAS}).tabla
    con_filas = [t for t in otras if leer(f"select exists (select 1 from limpio.{t}) as hay").hay[0]]
    if con_filas and not forzar:
        raise SystemExit(f"No se puede rehacer Preventa y pedidos sola: {', '.join(con_filas)} ya tienen datos "
                         "y apuntan a estas tablas. Pasar --forzar o correr run_limpieza.py.")
    with conectar() as con:
        con.execute(f"truncate {', '.join('limpio.' + t for t in TABLAS)} cascade")
        con.execute("delete from auditoria.descartes where tabla = any(%s)", (TABLAS,))
        con.execute(
            "delete from auditoria.mapa_duplicados where entidad = any(%s)",
            (["pedido", "pedido_detalle", "registro_gps"],),
        )


def valido_o_nulo(serie, validos, tabla, regla):
    """Para claves foráneas opcionales: si el id no existe en limpio, queda vacío."""
    malo = serie.notna() & ~serie.isin(validos)
    anotar(tabla, regla, malo.sum())
    return serie.where(~malo)


# --------------------------------------------------------------------------- clientes

def clientes_de_pedidos(clientes_validos, m_cli):
    """Cliente correcto de cada pedido de sucio: el propio; si no existe, el de su visita;
    si tampoco, el de su comprobante. Devuelve (Series pedido_id -> cliente_id, fuente)."""
    p = leer("select id, cliente_id, visita_id from sucio.pedido")
    v = leer("select id, cliente_id from sucio.visita").set_index("id").cliente_id
    c = leer("select distinct on (pedido_id) pedido_id, cliente_id "
             "from sucio.comprobante where pedido_id is not null order by pedido_id, id")
    c = c.set_index("pedido_id").cliente_id

    propio = aplicar_mapa(p.cliente_id, m_cli)
    de_visita = aplicar_mapa(p.visita_id.map(v), m_cli)
    de_comprobante = aplicar_mapa(p.id.map(c), m_cli)

    ok = lambda s: s.notna() & s.isin(clientes_validos)  # noqa: E731
    cliente = propio.where(ok(propio))
    fuente = pd.Series(np.where(ok(propio), "propio", None), index=p.index, dtype=object)
    usar = cliente.isna() & ok(de_visita)
    cliente, fuente = cliente.mask(usar, de_visita), fuente.mask(usar, "visita")
    usar = cliente.isna() & ok(de_comprobante)
    cliente, fuente = cliente.mask(usar, de_comprobante), fuente.mask(usar, "comprobante")
    return (pd.Series(cliente.values, index=p.id), pd.Series(fuente.values, index=p.id))


# --------------------------------------------------------------------------- tablas

def limpiar_registro_gps():
    """Descarta puntos sin señal (0, 0) y deduplica puntos idénticos (vendedor, fecha_hora, lat, lon)."""
    vendedores = ids("vendedor")
    for b in leer_por_bloques("registro_gps", tamano=200_000):
        sin_vend = ~b.vendedor_id.isin(vendedores)
        descartar(b[sin_vend], "registro_gps", "vendedor inexistente")
        b = b[~sin_vend]

        en_cero = (b.latitud == 0) & (b.longitud == 0)
        descartar(b[en_cero], "registro_gps", "coordenadas en (0, 0) sin señal")
        b = b[~en_cero]

        copy_df(b, "registro_gps")

    dups = leer("""
        WITH g AS (
            SELECT id,
                   min(id) OVER (PARTITION BY vendedor_id, fecha_hora, latitud, longitud) AS id_bueno,
                   row_number() OVER (
                       PARTITION BY vendedor_id, fecha_hora, latitud, longitud ORDER BY id
                   ) AS rn
            FROM limpio.registro_gps
        )
        SELECT id AS id_viejo, id_bueno FROM g WHERE rn > 1 ORDER BY id
    """)
    if not dups.empty:
        ejecutar(
            "delete from limpio.registro_gps where id = any(%(ids)s)",
            {"ids": dups["id_viejo"].astype(int).tolist()},
        )
        dups.insert(0, "entidad", "registro_gps")
        copy_df(dups, "mapa_duplicados", schema="auditoria")
        anotar("registro_gps", "punto duplicado -> auditoria.mapa_duplicados", len(dups))

    n_final = int(leer("select count(*) as n from limpio.registro_gps").n[0])
    anotar("registro_gps", "cargadas", n_final)


def limpiar_visita(clientes_validos, m_cli, cliente_pedido):
    v = leer("select * from sucio.visita")
    t = "visita"

    # Duración negativa: es el signo invertido (misma distribución que las normales).
    neg = v.duracion_seg < 0
    v["duracion_seg"] = v.duracion_seg.abs()
    anotar(t, "duracion_seg negativa -> valor absoluto", neg.sum())

    # Cliente: mapa de duplicados; si no existe, el del pedido que salió de la visita.
    v["cliente_id"] = aplicar_mapa(v.cliente_id, m_cli)
    huerf = ~v.cliente_id.isin(clientes_validos)
    p = leer("select id, visita_id from sucio.pedido where visita_id is not null order by id")
    p = p.drop_duplicates("visita_id")
    desde_pedido = v.id.map(pd.Series(p.id.map(cliente_pedido).values, index=p.visita_id))
    recupera = huerf & desde_pedido.notna()
    v.loc[recupera, "cliente_id"] = desde_pedido[recupera]
    anotar(t, "cliente_id huérfano -> cliente del pedido", recupera.sum())
    sigue = huerf & ~recupera
    descartar(v[sigue], t, "cliente inexistente, sin forma de recuperarlo")
    v = v[~sigue]

    malo = ~v.vendedor_id.isin(ids("vendedor"))
    descartar(v[malo], t, "vendedor inexistente")
    v = v[~malo]
    v["motivo_no_compra_id"] = valido_o_nulo(v.motivo_no_compra_id, ids("motivo_no_compra"),
                                             t, "motivo_no_compra inexistente -> vacío")
    v["cliente_id"] = v.cliente_id.astype("int64")
    copy_df(v, t)
    anotar(t, "cargadas", len(v))


def _reparar_anio_texto(textos, fe_ref, entrega_es_posterior=True):
    """Reemplaza años corruptos (2014, 2052, 2205, 2502) en el texto original usando el año
    de la otra fecha del pedido, antes de volver a parsear (evita que pandas convierta 2502
    o 2205-02-29 a NaT por overflow de nanosegundos o año no bisiesto).
    """
    import re

    reparados = []
    for txt, ref in zip(textos, fe_ref):
        if pd.isna(txt) or pd.isna(ref):
            reparados.append(txt)
            continue
        s = str(txt).strip()
        mes = None
        m1 = re.match(r"^\d{4}([-/])(\d{2})(.*)$", s)
        m2 = re.match(r"^(\d{2})([-/])(\d{2})([-/])\d{4}(.*)$", s)
        m3 = re.match(r"^(?:2014|2052|2205|2502)(\d{2})(\d{2})(.*)$", s)
        m4 = re.match(r"^(\d{2})(\d{2})(?:2014|2052|2205|2502)(.*)$", s)
        if m1:
            mes = int(m1.group(2))
        elif m2:
            mes = int(m2.group(3))
        elif m3:
            mes = int(m3.group(1))
        elif m4:
            mes = int(m4.group(2))

        if mes is None:
            reparados.append(txt)
            continue

        anio = int(ref.year)
        if entrega_es_posterior and mes == 12 and ref.month == 1:
            anio -= 1
        elif not entrega_es_posterior and ref.month == 12 and mes == 1:
            anio += 1

        if m1:
            reparados.append(f"{anio:04d}{m1.group(1)}{m1.group(2)}{m1.group(3)}")
        elif m2:
            reparados.append(
                f"{m2.group(1)}{m2.group(2)}{m2.group(3)}{m2.group(4)}{anio:04d}{m2.group(5)}"
            )
        elif m3:
            reparados.append(f"{anio:04d}{m3.group(1)}{m3.group(2)}{m3.group(3)}")
        else:
            reparados.append(f"{m4.group(1)}{m4.group(2)}{anio:04d}{m4.group(3)}")
    return parse_fecha(pd.Series(reparados, index=textos.index))


def limpiar_pedido(clientes_validos, cliente_pedido, fuente_cliente):
    p = leer("select * from sucio.pedido order by id")
    t = "pedido"

    # 1. Pedidos de prueba (número con T) y copias de pedidos cargados dos veces.
    prueba = p.numero.str.startswith("T", na=False)
    descartar(p[prueba], t, "pedido de prueba")
    p = p[~prueba]
    copia = p.numero.duplicated(keep="first")
    original = p.groupby("numero").id.transform("min")
    if copia.any():
        copy_df(pd.DataFrame({"entidad": "pedido", "id_viejo": p.id[copia], "id_bueno": original[copia]}),
                "mapa_duplicados", schema="auditoria")
    anotar(t, "pedido duplicado (copia) -> auditoria.mapa_duplicados", copia.sum())
    p = p[~copia].copy()

    # 2. Cliente: propio, de la visita o del comprobante.
    p["cliente_id"] = p.id.map(cliente_pedido)
    fuente = p.id.map(fuente_cliente)
    anotar(t, "cliente_id huérfano -> cliente de la visita", (fuente == "visita").sum())
    anotar(t, "cliente_id huérfano -> cliente del comprobante", (fuente == "comprobante").sum())
    sin_cliente = p.cliente_id.isna()
    descartar(p[sin_cliente], t, "cliente inexistente, sin forma de recuperarlo")
    p = p[~sin_cliente].copy()

    # 3. Vendedor y origen se deducen de la visita ANTES de tocar visita_id.
    vs = leer("select id, vendedor_id from sucio.visita").set_index("id").vendedor_id
    vendedores = ids("vendedor")
    cartera = leer("select id, vendedor_id from limpio.cliente").set_index("id").vendedor_id
    vacio = p.vendedor_id.isna()
    de_visita = p.visita_id.map(vs).where(lambda s: s.isin(vendedores))
    de_cartera = p.cliente_id.map(cartera).where(lambda s: s.isin(vendedores))
    usa_visita = vacio & de_visita.notna()
    usa_cartera = vacio & ~usa_visita & de_cartera.notna()
    p.loc[usa_visita, "vendedor_id"] = de_visita[usa_visita]
    p.loc[usa_cartera, "vendedor_id"] = de_cartera[usa_cartera]
    anotar(t, "vendedor_id vacío -> vendedor de la visita", usa_visita.sum())
    anotar(t, "vendedor_id vacío -> vendedor de la cartera del cliente", usa_cartera.sum())
    malo = p.vendedor_id.isna() | ~p.vendedor_id.isin(vendedores)
    descartar(p[malo], t, "vendedor vacío o inexistente, sin forma de recuperarlo")
    p = p[~malo].copy()

    origen = p.origen.str.strip().str.lower()
    anotar(t, "origen en mayúsculas -> minúscula", (p.origen.notna() & (origen != p.origen)).sum())
    a_vendo = origen.isna() & p.visita_id.notna()
    origen = origen.mask(a_vendo, "vendo")
    anotar(t, "origen vacío con visita -> vendo", a_vendo.sum())
    p["origen"] = origen

    # 4. Claves foráneas opcionales.
    p["visita_id"] = valido_o_nulo(p.visita_id, ids("visita"), t, "visita descartada o inexistente -> vacío")
    p["carga_id"] = valido_o_nulo(p.carga_id, ids("carga"), t, "carga inexistente -> vacío")
    p["vendedor_atribuido_id"] = valido_o_nulo(p.vendedor_atribuido_id, vendedores, t,
                                               "vendedor atribuido inexistente -> vacío")

    # 5. Fechas: día/mes/año; el año mal escrito (incl. 2502 y 2205-02-29) se toma de la entrega.
    fh, fe = parse_fecha(p.fecha_hora), parse_fecha(p.fecha_entrega)
    fe_ok = fe.notna() & fe.dt.year.isin([2024, 2025, 2026])
    fh_mala = fh.isna() | ~fh.dt.year.isin([2024, 2025, 2026])
    candidata_fh = mal_anio = fh_mala & fe_ok
    if candidata_fh.any():
        reparada = _reparar_anio_texto(
            p.loc[candidata_fh, "fecha_hora"], fe.loc[candidata_fh], entrega_es_posterior=True
        )
        ok_rep = reparada.notna() & reparada.dt.year.isin([2024, 2025, 2026])
        fh.loc[candidata_fh] = fh.loc[candidata_fh].where(~ok_rep, reparada)
        anotar(t, "fecha_hora con año mal escrito -> año de la entrega", int(ok_rep.sum()))

    # Reparar también fecha_entrega solo si tenía año corrupto (<2023 o >2026, ej. 2014/2052/2205/2502)
    fh_ok = fh.notna() & fh.dt.year.isin([2024, 2025, 2026])
    fe_mala = (fe.isna() & p.fecha_entrega.notna()) | (
        fe.notna() & ((fe.dt.year < 2023) | (fe.dt.year > 2026))
    )
    candidata_fe = fe_mala & fh_ok
    if candidata_fe.any():
        rep_fe = _reparar_anio_texto(
            p.loc[candidata_fe, "fecha_entrega"], fh.loc[candidata_fe], entrega_es_posterior=False
        )
        ok_fe = rep_fe.notna() & rep_fe.dt.year.isin([2024, 2025, 2026])
        fe.loc[candidata_fe] = fe.loc[candidata_fe].where(~ok_fe, rep_fe)
        anotar(t, "fecha_entrega con año mal escrito -> año del pedido", int(ok_fe.sum()))

    sin_fecha = fh.isna() | ~fh.dt.year.isin([2024, 2025, 2026])
    descartar(p[sin_fecha], t, "fecha_hora ilegible")
    p, fh, fe = p[~sin_fecha].copy(), fh[~sin_fecha], fe[~sin_fecha]

    # Fecha de entrega anterior al pedido: reconstruir desde la fecha del reparto de su carga (o NULL)
    fecha_reparto = leer(
        "select c.id as carga_id, r.fecha from limpio.carga c "
        "join limpio.reparto r on r.id = c.reparto_id"
    ).set_index("carga_id")["fecha"]
    fe_date = fe.dt.date
    fh_date = fh.dt.date
    entrega_invertida = fe.notna() & (fe_date < fh_date)
    if entrega_invertida.any():
        desde_rep = p.loc[entrega_invertida, "carga_id"].map(fecha_reparto)
        desde_rep = desde_rep.where(desde_rep.notna() & (desde_rep >= fh_date[entrega_invertida]))
        fe_date = fe_date.copy()
        fe_date.loc[entrega_invertida] = desde_rep
        anotar(
            t,
            "fecha_entrega anterior al pedido -> fecha del reparto (o vacía)",
            int(entrega_invertida.sum()),
        )

    p["fecha_hora"], p["fecha_entrega"] = fh, fe_date

    # 6. Importes: basura -> vacío; bonificación sin signo; reconstrucción.
    b, bo, n = (parse_monto(p[c]).astype("float64")
                for c in ["importe_bruto", "importe_bonificacion", "importe_neto"])
    anotar(t, "importe_bonificacion negativa -> valor absoluto", (bo < 0).sum())
    bo = bo.abs()
    rotos = b.isna().astype(int) + bo.isna().astype(int) + n.isna().astype(int)
    uno = rotos == 1
    n = n.where(~(uno & n.isna()), b - bo)
    b = b.where(~(uno & b.isna()), n + bo)
    bo = bo.where(~(uno & bo.isna()), b - n)
    anotar(t, "un importe roto -> calculado con neto = bruto - bonificación", uno.sum())

    dos = rotos == 2
    if dos.any():
        lineas = leer("select pedido_id, cantidad, precio_unitario, subtotal from sucio.pedido_detalle "
                      "where pedido_id = any(%(ids)s)", {"ids": p.id[dos].tolist()})
        lineas["bruto"] = parse_monto(lineas.cantidad).abs() * parse_monto(lineas.precio_unitario)
        lineas["neto"] = parse_monto(lineas.subtotal)
        suma = lineas.groupby("pedido_id")[["bruto", "neto"]].sum()
        n = n.where(~(dos & n.isna()), p.id.map(suma.neto))
        b = b.where(~(dos & b.isna()), p.id.map(suma.bruto))
        bo = bo.where(~(dos & bo.isna()), b - n)
        anotar(t, "dos importes rotos -> reconstruidos desde los renglones", dos.sum())

    # Neto que no cierra con bruto - bonificación: bruto y bonificación coinciden con los
    # renglones, el neto no. Se recalcula.
    no_cierra = b.notna() & bo.notna() & n.notna() & ((n - (b - bo)).abs() > 0.05)
    n = n.where(~no_cierra, b - bo)
    anotar(t, "importe_neto distinto de bruto - bonificación -> recalculado", no_cierra.sum())

    p["importe_bruto"], p["importe_bonificacion"], p["importe_neto"] = b.round(2), bo.round(2), n.round(2)
    sin_importe = p[["importe_bruto", "importe_bonificacion", "importe_neto"]].isna().any(axis=1)
    descartar(p[sin_importe], t, "importes irrecuperables")
    p = p[~sin_importe].copy()
    p["peso_kg"] = parse_monto(p.peso_kg).round(3)

    # 7. Valores escritos de varias formas.
    estado = p.estado.str.strip().str.lower()
    anotar(t, "estado con mayúsculas o espacios -> normalizado", (estado != p.estado).sum())
    p["estado"] = estado
    cond = p.condicion_venta.str.strip().str.lower().replace({"cta cte": "cuenta_corriente"})
    anotar(t, "condicion_venta -> contado / cuenta_corriente", (cond != p.condicion_venta).sum())
    p["condicion_venta"] = cond

    for c in ["cliente_id", "vendedor_id"]:
        p[c] = p[c].astype("int64")
    copy_df(p, t)
    anotar(t, "cargadas", len(p))


UNIDADES = {"unidad": "unidad", "unid": "unidad", "u": "unidad", "un": "unidad",
            "bulto": "bulto", "bto": "bulto", "bultos": "bulto",
            "pallet": "pallet", "pal": "pallet"}


def _formula(q, p, b):
    return q * p * (1 - b / 100)


def rescatar_renglones_huerfanos(pedidos, descartados):
    """Recupera renglones cuyo `pedido_id` quedó corrupto (apunta a un pedido que no existe).

    Los renglones de un pedido se cargan con ids consecutivos, así que un renglón huérfano
    queda entre los renglones de su pedido. Se le devuelve el pedido de sus vecinos válidos
    solo si, además, la cabecera tiene lugar para él: `importe_neto` del pedido menos la
    suma de sus renglones (sin repetidos) tiene que alcanzar para el subtotal del renglón.
    Si hay dudas (vecinos de pedidos distintos sin que la cabecera desempate, o subtotal
    ilegible), el renglón sigue descartándose. Devuelve {id_renglon: pedido_id}.
    """
    todo = leer("select id, pedido_id from sucio.pedido_detalle order by id")
    valido = todo.pedido_id.isin(pedidos)
    huerfanos = todo[~valido & ~todo.pedido_id.isin(descartados)]
    if huerfanos.empty:
        return {}
    vid = todo.id[valido].to_numpy()
    vped = todo.pedido_id[valido].to_numpy()

    candidatos = {}
    for k in huerfanos.id.to_numpy():
        pos = int(np.searchsorted(vid, k))
        cands = []
        if pos > 0 and k - vid[pos - 1] <= 5:
            cands.append(int(vped[pos - 1]))
        if pos < len(vid) and vid[pos] - k <= 5:
            cands.append(int(vped[pos]))
        cands = list(dict.fromkeys(cands))
        if len(cands) == 2 and cands[1] - cands[0] == 2 and (cands[0] + 1) in pedidos:
            cands.append(cands[0] + 1)
        if cands:
            candidatos[int(k)] = cands
    if not candidatos:
        return {}

    peds = sorted({c for cs in candidatos.values() for c in cs})
    lineas = leer("select id, pedido_id, producto_id, cantidad, subtotal from sucio.pedido_detalle "
                  "where pedido_id = any(%(p)s) or id = any(%(i)s)",
                  {"p": peds, "i": list(candidatos)})
    lineas["s"] = parse_monto(lineas.subtotal).astype("float64")
    lineas["q"] = parse_monto(lineas.cantidad).astype("float64")
    subtotal = lineas.set_index("id").s
    propias = (lineas[lineas.pedido_id.isin(peds) & lineas.s.notna()]
               .drop_duplicates(["pedido_id", "producto_id", "q", "s"]))
    suma = propias.groupby("pedido_id").s.sum()
    neto = leer("select id, importe_neto from limpio.pedido where id = any(%(p)s)", {"p": peds})
    neto = neto.set_index("id").importe_neto.astype("float64")
    hueco = {p: neto.get(p, np.nan) - suma.get(p, 0.0) for p in peds}

    rescate = {}
    for k in sorted(candidatos):
        cands = candidatos[k]
        s = subtotal.get(k, np.nan)
        if pd.isna(s):
            if len(cands) == 1:
                rescate[k] = cands[0]
            continue
        if s <= 0:   # renglón de anulación: se acepta si el vecino es inequívoco
            if len(cands) == 1:
                rescate[k] = cands[0]
            continue
        entran = [c for c in cands if pd.notna(hueco[c]) and hueco[c] >= s - max(1.0, 0.01 * s)]
        if not entran:
            continue
        elegido = min(entran, key=lambda c: abs(hueco[c] - s))
        rescate[k] = elegido
        hueco[elegido] -= s
    return rescate


def renglones_anulados(m_prod, rescate=None):
    """Ids de los renglones anulados: cada renglón con subtotal negativo (aunque cantidad venga
    rota o su producto_id sea huérfano) y el renglón positivo del mismo pedido que lo anula."""
    negativos = []
    for b in leer_por_bloques("pedido_detalle", tamano=300_000,
                              columnas="id, pedido_id, producto_id, cantidad, subtotal"):
        q, s = parse_monto(b.cantidad), parse_monto(b.subtotal)
        m = (s < 0).fillna(False)
        if m.any():
            negativos.append(b[m].assign(q=q[m], s=s[m]))
    if not negativos:
        return set()
    neg = pd.concat(negativos, ignore_index=True)
    if rescate:
        neg["pedido_id"] = neg.id.map(rescate).fillna(neg.pedido_id).astype("int64")
    neg["prod"] = aplicar_mapa(neg.producto_id, m_prod)
    anulados = set(neg.id)
    cand = leer("select id, pedido_id, producto_id, cantidad, subtotal from sucio.pedido_detalle "
                "where pedido_id = any(%(ids)s) order by id", {"ids": neg.pedido_id.unique().tolist()})
    cand["q"] = parse_monto(cand.cantidad)
    cand["s"] = parse_monto(cand.subtotal)
    cand["prod"] = aplicar_mapa(cand.producto_id, m_prod)
    cand = cand[(cand.q > 0) | (cand.q.isna() & (cand.s > 0))]
    for _, r in neg.iterrows():
        en_ped = cand[(cand.pedido_id == r.pedido_id) & ~cand.id.isin(anulados)]
        if pd.notna(r.q):
            par = en_ped[(en_ped.prod == r.prod) & (en_ped.q == abs(r.q))]
            if par.empty:
                par = en_ped[(en_ped.q == abs(r.q)) & ((en_ped.s - abs(r.s)).abs() <= 0.05)]
        else:
            par = en_ped[(en_ped.prod == r.prod) & ((en_ped.s - abs(r.s)).abs() <= 0.05)]
            if par.empty:
                par = en_ped[(en_ped.s - abs(r.s)).abs() <= 0.05]
        if len(par):
            anulados.add(par.id.iloc[0])
    return anulados


def limpiar_pedido_detalle():
    t = "pedido_detalle"
    pedidos = ids("pedido")
    descartados = set(leer(
        "select registro_id::bigint as id from auditoria.descartes where tabla = 'pedido' "
        "union select id_viejo as id from auditoria.mapa_duplicados where entidad = 'pedido'"
    ).id)
    productos = ids("producto")
    m_prod = mapa("producto")
    comodin = leer("select id from limpio.producto where upper(btrim(descripcion)) = 'DESCONOCIDO'")
    if len(comodin) != 1:
        raise SystemExit("Falta (o está repetido) el producto 'DESCONOCIDO' en limpio.producto: "
                         "lo crea el grupo de Productos.")
    desconocido = int(comodin.id[0])
    upb = leer("select id, unidades_por_bulto from limpio.producto").set_index("id").unidades_por_bulto
    bonificaciones = ids("bonificacion")

    rescate = rescatar_renglones_huerfanos(pedidos, descartados)
    anulados = renglones_anulados(m_prod, rescate)

    for d in leer_por_bloques(t, tamano=200_000):
        # Renglones con pedido_id corrupto que se pueden devolver a su pedido.
        if rescate:
            nuevo = d.id.map(rescate)
            recuperado = nuevo.notna()
            if recuperado.any():
                d.loc[recuperado, "pedido_id"] = nuevo[recuperado].astype(d.pedido_id.dtype)
                anotar(t, "renglón con pedido_id huérfano -> pedido de sus vecinos", recuperado.sum())
        # Renglones de pedidos que no están en limpio.
        fuera = ~d.pedido_id.isin(pedidos)
        de_descartado = fuera & d.pedido_id.isin(descartados)
        descartar(d[de_descartado], t, "su pedido se descartó (prueba, copia u otro)")
        descartar(d[fuera & ~de_descartado], t, "pedido inexistente")
        d = d[~fuera].copy()

        # Renglones anulados: pares +N / -N del mismo producto en el mismo pedido.
        es_anulado = d.id.isin(anulados)
        descartar(d[es_anulado], t, "renglón anulado (par positivo y negativo)")
        d = d[~es_anulado].copy()
        if d.empty:
            continue

        # float64 y no el tipo entero que a veces devuelve parse_monto: los cálculos dan decimales.
        q, cu, pu, b, s = (parse_monto(d[c]).astype("float64") for c in
                           ["cantidad", "cantidad_unidades", "precio_unitario", "porcentaje_bonificacion", "subtotal"])

        # Signo invertido en la cantidad (el subtotal es positivo).
        neg_q = q < 0
        anotar(t, "cantidad negativa -> valor absoluto", neg_q.sum())
        q, cu = q.abs(), cu.abs()

        # Unidades escritas de varias formas.
        um = d.unidad_medida.str.strip().str.lower().map(UNIDADES)
        anotar(t, "unidad_medida -> unidad / bulto / pallet", (um != d.unidad_medida).sum())

        completos = q.notna() & pu.notna() & b.notna() & s.notna()
        en_rango = b.between(0, 100)

        # Cantidad multiplicada por 100.
        implicita = s / (pu * (1 - b / 100))
        x100 = (completos & en_rango & (pu > 0) & ((_formula(q, pu, b) - s).abs() > 0.05)
                & ((q - 100 * implicita).abs() < 0.01) & ((implicita - implicita.round()).abs() < 0.01))
        q = q.where(~x100, q / 100)
        anotar(t, "cantidad x100 -> dividida por 100", x100.sum())

        # Precio en cero con subtotal: se perdió el precio.
        p0 = completos & en_rango & (pu == 0) & (s > 0) & (q > 0)
        pu = pu.where(~p0, s / (q * (1 - b / 100)))
        anotar(t, "precio_unitario en 0 -> reconstruido con la fórmula", p0.sum())

        # Bonificación fuera de 0-100: se recalcula confiando en el subtotal.
        fuera_rango = completos & ~en_rango & (q * pu > 0)
        b = b.where(~fuera_rango, (1 - s / (q * pu)) * 100)
        anotar(t, "porcentaje_bonificacion fuera de 0-100 -> recalculado", fuera_rango.sum())

        # Un valor roto entre cantidad, precio, bonificación y subtotal: se despeja.
        rotos = q.isna().astype(int) + pu.isna().astype(int) + b.isna().astype(int) + s.isna().astype(int)
        uno = rotos == 1
        s = s.where(~(uno & s.isna()), _formula(q, pu, b))
        q = q.where(~(uno & q.isna()), s / (pu * (1 - b / 100)))
        pu = pu.where(~(uno & pu.isna()), s / (q * (1 - b / 100)))
        b = b.where(~(uno & b.isna()), (1 - s / (q * pu)) * 100)
        anotar(t, "un valor roto -> despejado de la fórmula", uno.sum())

        # cantidad_unidades = cantidad x unidades por bulto (si el producto tiene ese dato).
        prod = aplicar_mapa(d.producto_id, m_prod)
        fac = prod.map(upb)
        calculable = q.notna() & ((um == "unidad") | ((um == "bulto") & (fac > 0)))
        nuevo_cu = np.where(um == "unidad", q, q * fac)
        cambia = calculable & ((cu - nuevo_cu).abs() >= 0.001)
        anotar(t, "cantidad_unidades recalculada", (cambia & cu.notna()).sum())
        anotar(t, "cantidad_unidades vacía -> calculada", (calculable & cu.isna()).sum())
        cu = cu.where(~calculable, nuevo_cu)

        # Producto: mapa de duplicados; si no existe, el comodín DESCONOCIDO.
        sin_producto = ~prod.isin(productos)
        prod = prod.where(~sin_producto, desconocido)
        anotar(t, "producto inexistente -> DESCONOCIDO", sin_producto.sum())

        q, cu, pu, b, s = (x.where(np.isfinite(x)) for x in (q, cu, pu, b, s))
        d["unidad_medida"] = um
        d["producto_id"] = prod.astype("int64")
        d["cantidad"], d["cantidad_unidades"] = q.round(3), cu.round(3)
        d["precio_unitario"], d["subtotal"] = pu.round(2), s.round(2)
        d["porcentaje_bonificacion"] = b.round(2).clip(lower=0).where(b.notna())
        d["bonificacion_id"] = valido_o_nulo(d.bonificacion_id, bonificaciones, t,
                                             "bonificacion inexistente -> vacío")

        malo = (d[["cantidad", "cantidad_unidades", "precio_unitario", "porcentaje_bonificacion", "subtotal"]]
                .isna().any(axis=1) | ~(d.cantidad > 0) | ~d.porcentaje_bonificacion.between(0, 100)
                | d.unidad_medida.isna())
        descartar(d[malo], t, "valores irrecuperables")
        d = d[~malo]
        copy_df(d, t)

    # Deduplicación cross-bloque de renglones idénticos dentro del mismo pedido,
    # solo cuando su eliminación acerca la suma del detalle al importe de cabecera
    # (protege pedidos reales con dos renglones iguales legítimos).
    cand_dups = leer("""
        WITH grupos AS (
            SELECT d.id,
                   d.pedido_id,
                   d.subtotal::float8 AS subtotal,
                   (d.cantidad * d.precio_unitario)::float8 AS bruto_linea,
                   row_number() OVER (
                       PARTITION BY d.pedido_id, d.producto_id, d.cantidad, d.unidad_medida,
                                    d.precio_unitario, d.porcentaje_bonificacion, d.subtotal
                       ORDER BY
                           EXISTS (
                               SELECT 1 FROM sucio.autorizacion_bonificacion ab
                               WHERE ab.pedido_detalle_id = d.id
                           ) DESC,
                           d.id ASC
                   ) AS rn,
                   first_value(d.id) OVER (
                       PARTITION BY d.pedido_id, d.producto_id, d.cantidad, d.unidad_medida,
                                    d.precio_unitario, d.porcentaje_bonificacion, d.subtotal
                       ORDER BY
                           EXISTS (
                               SELECT 1 FROM sucio.autorizacion_bonificacion ab
                               WHERE ab.pedido_detalle_id = d.id
                           ) DESC,
                           d.id ASC
                   ) AS id_bueno
            FROM limpio.pedido_detalle d
        ),
        tot AS (
            SELECT p.id AS pedido_id,
                   p.importe_neto::float8 AS p_neto,
                   p.importe_bruto::float8 AS p_bruto,
                   sum(d.subtotal)::float8 AS sum_neto,
                   sum(d.cantidad * d.precio_unitario)::float8 AS sum_bruto
            FROM limpio.pedido p
            JOIN limpio.pedido_detalle d ON d.pedido_id = p.id
            WHERE p.id IN (SELECT DISTINCT pedido_id FROM grupos WHERE rn > 1)
            GROUP BY p.id, p.importe_neto, p.importe_bruto
        )
        SELECT g.id AS id_viejo, g.id_bueno, g.pedido_id, g.subtotal, g.bruto_linea,
               t.p_neto, t.p_bruto, t.sum_neto, t.sum_bruto
        FROM grupos g
        JOIN tot t ON t.pedido_id = g.pedido_id
        WHERE g.rn > 1
        ORDER BY g.pedido_id, g.id DESC
    """)

    if not cand_dups.empty:
        a_borrar = []
        estado_ped = {}
        for row in cand_dups.itertuples(index=False):
            pid = row.pedido_id
            if pid not in estado_ped:
                estado_ped[pid] = [row.sum_neto, row.sum_bruto]
            cur_neto, cur_bruto = estado_ped[pid]
            if row.subtotal > 0:
                es_copia = abs((cur_neto - row.subtotal) - row.p_neto) < abs(cur_neto - row.p_neto) - 0.01
            else:
                es_copia = abs((cur_bruto - row.bruto_linea) - row.p_bruto) < abs(cur_bruto - row.p_bruto) - 0.01
            if es_copia:
                a_borrar.append((int(row.id_viejo), int(row.id_bueno)))
                estado_ped[pid][0] = cur_neto - row.subtotal
                estado_ped[pid][1] = cur_bruto - row.bruto_linea

        if a_borrar:
            ids_borrar = [v for v, _ in a_borrar]
            ejecutar(
                "delete from limpio.pedido_detalle where id = any(%(ids)s)",
                {"ids": ids_borrar},
            )
            df_mapa_det = pd.DataFrame(
                [{"entidad": "pedido_detalle", "id_viejo": v, "id_bueno": b} for v, b in a_borrar]
            )
            copy_df(df_mapa_det, "mapa_duplicados", schema="auditoria")
            anotar(t, "renglón duplicado -> auditoria.mapa_duplicados", len(a_borrar))

    # Segunda pasada solo sobre pedidos donde el detalle todavía supera la cabecera (> $1):
    # cubre colisiones de 2 errores en la misma fila (x100 + subtotal despejado, o copia duplicada
    # que además cayó en DESCONOCIDO o difiere en centavos por redondeo al despejar la fórmula).
    inflados = leer("""
        WITH ped_inf AS (
            SELECT p.id AS pedido_id,
                   p.importe_neto::float8 AS p_neto,
                   p.importe_bruto::float8 AS p_bruto,
                   sum(d.subtotal)::float8 AS sum_neto,
                   sum(d.cantidad * d.precio_unitario)::float8 AS sum_bruto
            FROM limpio.pedido p
            JOIN limpio.pedido_detalle d ON d.pedido_id = p.id
            GROUP BY p.id, p.importe_neto, p.importe_bruto
            HAVING sum(d.subtotal) - p.importe_neto > 1.0
                OR sum(d.cantidad * d.precio_unitario) - p.importe_bruto > 1.0
        )
        SELECT d.id, d.pedido_id, d.producto_id, d.unidad_medida,
               d.cantidad::float8 AS cantidad,
               d.cantidad_unidades::float8 AS cantidad_unidades,
               d.precio_unitario::float8 AS precio_unitario,
               d.subtotal::float8 AS subtotal,
               EXISTS (
                   SELECT 1 FROM sucio.autorizacion_bonificacion ab
                   WHERE ab.pedido_detalle_id = d.id
               ) AS tiene_aut,
               EXISTS (
                   SELECT 1
                   FROM sucio.pedido_detalle sd
                   JOIN auditoria.descartes ad
                     ON ad.tabla = 'pedido_detalle' AND ad.registro_id = sd.id::text
                   WHERE sd.pedido_id = pi.pedido_id
                     AND ad.motivo = 'valores irrecuperables'
               ) AS tiene_desc_irrec,
               pi.p_neto, pi.p_bruto, pi.sum_neto, pi.sum_bruto
        FROM limpio.pedido_detalle d
        JOIN ped_inf pi ON pi.pedido_id = d.pedido_id
        ORDER BY d.pedido_id, d.id ASC
    """)

    if not inflados.empty:
        ids_x100 = []
        dups_extra = []
        for _, grp in inflados.groupby("pedido_id", sort=False):
            p_neto = float(grp["p_neto"].iloc[0])
            p_bruto = float(grp["p_bruto"].iloc[0])
            cur_neto = float(grp["sum_neto"].iloc[0])
            cur_bruto = float(grp["sum_bruto"].iloc[0])
            tiene_desc = bool(grp["tiene_desc_irrec"].iloc[0])
            filas = [dict(r._asdict()) for r in grp.itertuples(index=False)]

            # 2a. Renglón con cantidad x100 cuyo subtotal fue despejado (ambos quedaron x100)
            for r in filas:
                q_val = r["cantidad"]
                if q_val >= 100 and abs(q_val / 100.0 - round(q_val / 100.0)) < 1e-6:
                    sub_100 = round(r["subtotal"] / 100.0, 2)
                    bru_100 = (q_val / 100.0) * r["precio_unitario"]
                    nuevo_neto = cur_neto - r["subtotal"] + sub_100
                    cierra_exacto = (
                        abs(nuevo_neto - p_neto) <= max(1.0, 0.005 * p_neto)
                        and abs(nuevo_neto - p_neto) < abs(cur_neto - p_neto) - 1.0
                    )
                    cierra_con_descarte = (
                        nuevo_neto <= p_neto + 1.0
                        and abs(nuevo_neto - p_neto) < 0.1 * abs(cur_neto - p_neto)
                    )
                    if cierra_exacto or cierra_con_descarte:
                        ids_x100.append(int(r["id"]))
                        cur_neto = nuevo_neto
                        cur_bruto = cur_bruto - (q_val * r["precio_unitario"]) + bru_100
                        r["cantidad"] = q_val / 100.0
                        r["subtotal"] = sub_100

            # 2b. Renglones mellizos con diferencia de redondeo o par (producto_real, DESCONOCIDO)
            vivos = sorted(
                filas,
                key=lambda r: (
                    r["producto_id"] == desconocido,
                    not bool(r["tiene_aut"]),
                    r["cantidad"],
                    r["id"],
                ),
            )
            eliminados = set()
            for idx_b in range(len(vivos) - 1, -1, -1):
                rb = vivos[idx_b]
                if rb["id"] in eliminados:
                    continue
                for idx_a in range(idx_b):
                    ra = vivos[idx_a]
                    if ra["id"] in eliminados or ra["unidad_medida"] != rb["unidad_medida"]:
                        continue
                    mismo_prod = (
                        ra["producto_id"] == rb["producto_id"]
                        or ra["producto_id"] == desconocido
                        or rb["producto_id"] == desconocido
                    )
                    if not mismo_prod:
                        continue
                    qa, qb = ra["cantidad"], rb["cantidad"]
                    misma_q = (
                        abs(qa - qb) <= 0.02
                        or abs(qa - 100.0 * qb) <= 0.02
                        or abs(100.0 * qa - qb) <= 0.02
                    )
                    if not misma_q:
                        continue
                    tol_sub = max(0.10, 0.002 * max(ra["subtotal"], rb["subtotal"]))
                    if abs(ra["subtotal"] - rb["subtotal"]) > tol_sub:
                        continue
                    bru_b = rb["cantidad"] * rb["precio_unitario"]
                    if rb["subtotal"] > 0:
                        mejora = (
                            abs((cur_neto - rb["subtotal"]) - p_neto) < abs(cur_neto - p_neto) - 0.05
                            or (tiene_desc and cur_neto > p_neto + 1.0)
                        )
                    else:
                        mejora = (
                            abs((cur_bruto - bru_b) - p_bruto) < abs(cur_bruto - p_bruto) - 0.05
                            or (tiene_desc and cur_bruto > p_bruto + 1.0)
                        )
                    if mejora:
                        eliminados.add(rb["id"])
                        dups_extra.append((int(rb["id"]), int(ra["id"])))
                        cur_neto -= rb["subtotal"]
                        cur_bruto -= bru_b
                        break

        if ids_x100:
            ejecutar(
                """
                UPDATE limpio.pedido_detalle
                SET cantidad = round((cantidad / 100)::numeric, 3),
                    cantidad_unidades = round((cantidad_unidades / 100)::numeric, 3),
                    subtotal = round((subtotal / 100)::numeric, 2)
                WHERE id = any(%(ids)s)
                """,
                {"ids": ids_x100},
            )
            anotar(t, "cantidad x100 -> dividida por 100", len(ids_x100))

        if dups_extra:
            ejecutar(
                "delete from limpio.pedido_detalle where id = any(%(ids)s)",
                {"ids": [v for v, _ in dups_extra]},
            )
            copy_df(
                pd.DataFrame(
                    [{"entidad": "pedido_detalle", "id_viejo": v, "id_bueno": b} for v, b in dups_extra]
                ),
                "mapa_duplicados",
                schema="auditoria",
            )
            anotar(t, "renglón duplicado -> auditoria.mapa_duplicados", len(dups_extra))

    n_det_final = int(leer("select count(*) as n from limpio.pedido_detalle").n[0])
    anotar(t, "cargadas", n_det_final)


def limpiar_autorizacion_crediticia(clientes_validos, m_cli):
    t = "autorizacion_crediticia"
    a = leer("select * from sucio.autorizacion_crediticia")
    pedidos = leer("select id, cliente_id from limpio.pedido").set_index("id").cliente_id
    sin_pedido = ~a.pedido_id.isin(pedidos.index)
    descartar(a[sin_pedido], t, "su pedido se descartó o no existe")
    a = a[~sin_pedido].copy()

    a["cliente_id"] = aplicar_mapa(a.cliente_id, m_cli)
    invalido = ~a.cliente_id.isin(clientes_validos)
    a.loc[invalido, "cliente_id"] = a.pedido_id[invalido].map(pedidos)
    anotar(t, "cliente inexistente -> cliente del pedido", invalido.sum())
    anotar(t, "control: cliente distinto al del pedido (revisar)",
           (a.cliente_id != a.pedido_id.map(pedidos)).sum())
    a["usuario_id"] = valido_o_nulo(a.usuario_id, ids("usuario"), t, "usuario inexistente -> vacío")
    copy_df(a, t)
    anotar(t, "cargadas", len(a))


def limpiar_autorizacion_bonificacion():
    t = "autorizacion_bonificacion"
    a = leer("select * from sucio.autorizacion_bonificacion")
    a["pedido_detalle_id"] = aplicar_mapa(a.pedido_detalle_id, mapa("pedido_detalle"))
    renglones = ids("pedido_detalle")
    sin_renglon = ~a.pedido_detalle_id.isin(renglones)
    descartar(a[sin_renglon], t, "su renglón se descartó o no existe")
    a = a[~sin_renglon].copy()
    a["usuario_id"] = valido_o_nulo(a.usuario_id, ids("usuario"), t, "usuario inexistente -> vacío")
    copy_df(a, t)
    anotar(t, "cargadas", len(a))
    # Control: el porcentaje del renglón tiene que coincidir con el autorizado.
    dif = leer("""select count(*) as n from limpio.autorizacion_bonificacion a
                  join limpio.pedido_detalle d on d.id = a.pedido_detalle_id
                  where a.estado in ('aprobada', 'corregida')
                    and abs(d.porcentaje_bonificacion - a.porcentaje_autorizado) >= 0.01""").n[0]
    anotar(t, "control: renglón con bonificación distinta a la autorizada (revisar)", dif)


# --------------------------------------------------------------------------- todo junto

def _ajustar_identidades():
    for tabla in TABLAS:
        ejecutar(
            f"select setval(pg_get_serial_sequence('limpio.{tabla}', 'id'), "
            f"coalesce((select max(id) from limpio.{tabla}), 1), "
            f"(select count(*) > 0 from limpio.{tabla}))"
        )


def limpiar(forzar=False):
    exigir_cargadas("vendedor", "cliente", "usuario", "motivo_no_compra", "producto",
                    "bonificacion", "carga")
    conteo.clear()
    vaciar(forzar=forzar)
    clientes_validos = ids("cliente")
    m_cli = mapa("cliente")
    cliente_pedido, fuente_cliente = clientes_de_pedidos(clientes_validos, m_cli)

    pasos = [
        ("registro_gps", limpiar_registro_gps, ()),
        ("visita", limpiar_visita, (clientes_validos, m_cli, cliente_pedido)),
        ("pedido", limpiar_pedido, (clientes_validos, cliente_pedido, fuente_cliente)),
        ("pedido_detalle", limpiar_pedido_detalle, ()),
        ("autorizacion_crediticia", limpiar_autorizacion_crediticia, (clientes_validos, m_cli)),
        ("autorizacion_bonificacion", limpiar_autorizacion_bonificacion, ()),
    ]
    for nombre, funcion, args in pasos:
        print(f"  {nombre}...", flush=True)
        funcion(*args)

    _ajustar_identidades()

    print("\nFilas por regla (para 'Filas afectadas' en docs/decisiones_limpieza.md):")
    for (tabla, regla), n in conteo.items():
        print(f"  {tabla:26} {regla:70} {format(n, ',').replace(',', '.'):>10}")
    return dict(conteo)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Limpieza de Preventa y pedidos")
    parser.add_argument("--forzar", action="store_true", help="Vaciar aunque haya tablas hijas con datos")
    args = parser.parse_args()
    limpiar(forzar=args.forzar)
