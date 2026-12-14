"""Orquestador completo de limpieza (`sucio` -> `limpio`), en orden de claves foráneas.

Ejecuta los 5 bloques sobre las 47 tablas del modelo transaccional:
  1. maestros_comerciales (14 tablas)
  2. productos_compras    (12 tablas, incl. producto comodín 'DESCONOCIDO')
  3. logistica            (7 tablas)
  4. preventa_pedidos     (6 tablas)
  5. financiero           (8 tablas, incl. rechazo y devolucion)

Es 100 % idempotente: empieza vaciando `limpio` y `auditoria` (`reiniciar_limpieza()`)
sin tocar jamás `sucio`.

Uso desde la raíz del repo:
  # Modo prueba general (valida las 47 tablas contra todas las reglas de `limpio` dentro
  # de una transacción única y hace ROLLBACK al final: no deja nada escrito en RDS):
  python src/run_limpieza.py --dry-run

  # Ejecución real y definitiva (deja `limpio` y `auditoria` poblados):
  python src/run_limpieza.py
"""

import argparse
import sys
import time
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from db import leer, reiniciar_limpieza, simulacro_transaccional  # noqa: E402
from limpieza import (  # noqa: E402
    financiero,
    logistica,
    maestros_comerciales,
    preventa_pedidos,
    productos_compras,
)


def _conciliar_conteos():
    """Verifica fila por fila las 47 tablas: sucio - descartes - duplicados (+ comodín) == limpio."""
    sql = """
    WITH tablas AS (
        SELECT table_name AS tabla, min(ordinal_position) AS ord
        FROM information_schema.columns
        WHERE table_schema = 'limpio'
          AND table_name IN (
              SELECT table_name FROM information_schema.tables
              WHERE table_schema = 'limpio' AND table_type = 'BASE TABLE'
          )
        GROUP BY 1
    ),
    desc_cnt AS (
        SELECT tabla, count(*) AS descartes
        FROM auditoria.descartes
        GROUP BY 1
    ),
    dup_cnt AS (
        SELECT entidad AS tabla, count(*) AS duplicados
        FROM auditoria.mapa_duplicados
        GROUP BY 1
    )
    SELECT t.tabla,
           COALESCE(d.descartes, 0)  AS descartes,
           COALESCE(m.duplicados, 0) AS duplicados
    FROM tablas t
    LEFT JOIN desc_cnt d USING (tabla)
    LEFT JOIN dup_cnt m USING (tabla)
    ORDER BY t.tabla;
    """
    aud = leer(sql)
    filas_resumen = []
    desfasadas = []

    for _, row in aud.iterrows():
        t = row["tabla"]
        n_sucio = int(leer(f"select count(*) as n from sucio.{t}").loc[0, "n"])
        n_limpio = int(leer(f"select count(*) as n from limpio.{t}").loc[0, "n"])
        n_desc = int(row["descartes"])
        n_dup = int(row["duplicados"])
        # En `producto` se agrega +1 fila sintética: el comodín 'DESCONOCIDO'
        extra = 1 if t == "producto" else 0
        dif = (n_sucio - n_desc - n_dup + extra) - n_limpio
        filas_resumen.append((t, n_sucio, n_desc, n_dup, extra, n_limpio, dif))
        if dif != 0:
            desfasadas.append((t, dif))

    print("\n" + "=" * 86)
    print(f"{'Tabla':<26} {'Sucio':>10} {'Descartes':>10} {'Duplic.':>9} {'Extra':>6} {'Limpio':>10} {'Dif':>6}")
    print("-" * 86)
    for t, ns, nd, nm, ex, nl, df_dif in filas_resumen:
        print(
            f"{t:<26} {ns:>10,} {nd:>10,} {nm:>9,} {ex:>6} {nl:>10,} {df_dif:>6}".replace(",", ".")
        )
    print("=" * 86)

    if desfasadas:
        detalle = ", ".join(f"{t} (dif={d})" for t, d in desfasadas)
        raise RuntimeError(f"Desfase contable en tablas: {detalle}")
    print(f"Control contable OK en las {len(filas_resumen)} tablas (diferencia = 0).")


def _ejecutar_pipeline():
    t0 = time.time()
    print(">> Reiniciando schemas `limpio` y `auditoria`...", flush=True)
    reiniciar_limpieza()

    bloques = [
        ("1/5 Maestros comerciales y de sistema (14 tablas)", maestros_comerciales.limpiar),
        ("2/5 Productos, catálogo y compras (12 tablas)", productos_compras.limpiar),
        ("3/5 Logística y stock (7 tablas)", logistica.limpiar),
        ("4/5 Preventa y pedidos (6 tablas)", preventa_pedidos.limpiar),
        ("5/5 Financiero y post-entrega (8 tablas)", financiero.limpiar),
    ]

    for titulo, fn in bloques:
        tb = time.time()
        print(f"\n>> [{titulo}]", flush=True)
        res = fn()
        if isinstance(res, dict) and titulo != "4/5 Preventa y pedidos (6 tablas)":
            ancho = max((len(str(k)) for k in res), default=10)
            for k, v in res.items():
                print(f"  {str(k):<{ancho}}  {f'{v:,}'.replace(',', '.'):>10}")
        print(f"   Completado en {time.time() - tb:.1f} s.", flush=True)

    _conciliar_conteos()
    print(f"\n>> Tiempo total: {time.time() - t0:.1f} s.", flush=True)


def correr(dry_run=False):
    if dry_run:
        print("=== MODO SIMULACRO (--dry-run): transacción única con ROLLBACK garantizado ===")
        with simulacro_transaccional():
            _ejecutar_pipeline()
        print("=== ROLLBACK ejecutado: `limpio` y `auditoria` quedaron intactos en RDS ===")
    else:
        print("=== EJECUCIÓN REAL: poblando `limpio` y `auditoria` en RDS ===")
        _ejecutar_pipeline()
        print("=== Limpieza finalizada y confirmada en RDS ===")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Orquestador completo de limpieza (47 tablas: sucio -> limpio)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Ejecuta y valida las 47 tablas reales en Postgres y hace ROLLBACK al final",
    )
    args = parser.parse_args()
    try:
        correr(dry_run=args.dry_run)
    except (RuntimeError, ValueError) as err:
        sys.exit(f"\nERROR: {err}")

