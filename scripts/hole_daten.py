"""
Einstiegspunkt: Kurse holen und lokal speichern.

Aufruf:
    python scripts/hole_daten.py
    python scripts/hole_daten.py --config config.yaml
    python scripts/hole_daten.py --tage 400
    python scripts/hole_daten.py --instrument EURUSD GOLD

Der Datenordner wird bei jedem Lauf geleert. Danach werden die Kurse
frisch geholt und als CSV gespeichert: eine Datei je Instrument.

Am Ende entsteht zusaetzlich daten/uebersicht.csv mit einer Zeile je
Instrument, damit im Protokoll und im Repository nachvollziehbar ist,
was geholt wurde.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

WURZEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WURZEL))

from src import daten  # noqa: E402


def lade_config(pfad: Path) -> dict:
    with open(pfad, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main() -> int:
    ap = argparse.ArgumentParser(description="Kursdaten holen")
    ap.add_argument("--config", default=str(WURZEL / "config.yaml"))
    ap.add_argument("--tage", type=int, default=None, help="Historie in Tagen")
    ap.add_argument("--instrument", nargs="*", default=None,
                    help="Nur diese Instrumente, z. B. EURUSD GOLD")
    args = ap.parse_args()

    cfg = lade_config(Path(args.config))

    if args.tage:
        cfg["zeitraum_tage"] = args.tage
    if args.instrument:
        gewuenscht = {n.upper() for n in args.instrument}
        cfg["instrumente"] = [
            i for i in cfg["instrumente"] if i["name"].upper() in gewuenscht
        ]
        if not cfg["instrumente"]:
            print("Keine passenden Instrumente gefunden.")
            return 2

    ordner = Path(cfg["daten_ordner"])
    if not ordner.is_absolute():
        ordner = WURZEL / ordner
    cfg["daten_ordner"] = str(ordner)

    print("=" * 66)
    print("Kursdaten holen")
    print("Quelle:     Yahoo Finance")
    print(f"Zeitraum:   {cfg['zeitraum_tage']} Tage")
    print(f"Zeitzone:   {cfg['zeitzone']}")
    print(f"Zielordner: {ordner}")
    print("=" * 66)
    print()

    ergebnis = daten.hole_alle(cfg)

    ok = [e for e in ergebnis if e.get("ok")]
    fehler = [e for e in ergebnis if not e.get("ok")]

    if ok:
        uebersicht = pd.DataFrame(
            [
                {
                    "instrument": e["name"],
                    "ticker": e["ticker"],
                    "kerzen": e["kerzen"],
                    "von": e["von"].strftime("%Y-%m-%d %H:%M"),
                    "bis": e["bis"].strftime("%Y-%m-%d %H:%M"),
                    "datei": e["datei"],
                }
                for e in ok
            ]
        )
        ziel = ordner / "uebersicht.csv"
        uebersicht.to_csv(ziel, index=False)
        print()
        print(uebersicht.to_string(index=False))

    print()
    print(f"Fertig: {len(ok)} von {len(ergebnis)} Instrumenten gespeichert.")
    if fehler:
        for e in fehler:
            print(f"  ohne Daten: {e['name']} ({e['grund']})")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
