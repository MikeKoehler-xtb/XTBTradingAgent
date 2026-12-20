"""
Einstiegspunkt: Signale im H4 finden und als Chart-Bilder speichern.

Das Skript arbeitet auf allen Kursdateien, die im Datenordner liegen.
Egal ob eine oder fuenf Dateien: jede wird einzeln verarbeitet. Liegt
keine Datei vor, passiert nichts und das Skript endet ohne Fehler.

Aufruf:
    python scripts/finde_signale.py
    python scripts/finde_signale.py --daten daten --ausgabe ergebnisse
    python scripts/finde_signale.py --instrument EURUSD
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

WURZEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WURZEL))

from src import charts, signale  # noqa: E402


def lade_config(pfad: Path) -> dict:
    """Liest die Konfiguration.

    PyYAML ist in der Sandbox nicht installiert, deshalb hier ein
    schlichter Leser fuer die flache Struktur der Datei. Werte werden
    als Zahl, Wahrheitswert oder Text gelesen.
    """
    cfg: dict = {}
    abschnitt = None
    with open(pfad, "r", encoding="utf-8") as f:
        for roh in f:
            zeile = roh.split("#")[0].rstrip()
            if not zeile.strip():
                continue
            if not zeile.startswith(" ") and zeile.rstrip().endswith(":"):
                abschnitt = zeile.strip()[:-1]
                cfg.setdefault(abschnitt, {})
                continue
            if ":" not in zeile:
                continue
            schluessel, _, wert = zeile.strip().partition(":")
            wert = wert.strip()
            if wert.startswith("[") and wert.endswith("]"):
                inhalt = wert[1:-1].strip()
                ziel = [t.strip().strip('"').strip("'") for t in inhalt.split(",") if t.strip()]
            elif wert.lower() in ("true", "false"):
                ziel = wert.lower() == "true"
            elif wert == "":
                ziel = None
            else:
                try:
                    ziel = float(wert) if "." in wert else int(wert)
                except ValueError:
                    ziel = wert.strip('"').strip("'")

            if zeile.startswith(" ") and abschnitt and isinstance(cfg.get(abschnitt), dict):
                cfg[abschnitt][schluessel] = ziel
            else:
                cfg[schluessel] = ziel
                abschnitt = None
    return cfg


def lade_kurse(datei: Path, zeitzone: str) -> pd.DataFrame:
    """Liest eine Kursdatei und bringt den Zeitstempel in Form."""
    roh = pd.read_csv(datei)
    erste = roh.columns[0]
    zeiten = pd.to_datetime(roh[erste], utc=True, errors="coerce", format="mixed")
    df = roh.drop(columns=[erste])
    df.index = pd.DatetimeIndex(zeiten)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df.index.name = "zeit"
    if df.index.tz is None:
        df.index = df.index.tz_localize("UTC")
    df.index = df.index.tz_convert(zeitzone)
    return df.dropna()


def baue_h4(df_h1: pd.DataFrame) -> pd.DataFrame:
    """Bildet die 4h-Kerzen aus den Stundenkerzen.

    Kerzengrenzen um 00:00, 04:00, 08:00 Uhr usw. in der Handelszeitzone.
    """
    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    return df_h1.resample("4h", label="left", closed="left").agg(agg).dropna()


def main() -> int:
    ap = argparse.ArgumentParser(description="Signale im H4 finden")
    ap.add_argument("--config", default=str(WURZEL / "config.yaml"))
    ap.add_argument("--daten", default=None, help="Ordner mit den Kursdateien")
    ap.add_argument("--ausgabe", default=None, help="Ordner fuer die Bilder")
    ap.add_argument("--instrument", default=None, help="Nur dieses Instrument")
    args = ap.parse_args()

    cfg = lade_config(Path(args.config))

    daten_ordner = Path(args.daten or cfg["daten_ordner"])
    if not daten_ordner.is_absolute():
        daten_ordner = WURZEL / daten_ordner
    ausgabe = Path(args.ausgabe or cfg["ausgabe_ordner"])
    if not ausgabe.is_absolute():
        ausgabe = WURZEL / ausgabe
    bilder = ausgabe / "charts"
    bilder.mkdir(parents=True, exist_ok=True)

    print("=" * 66)
    print("Signale im H4 finden")
    print(f"Daten:   {daten_ordner}")
    print(f"Bilder:  {bilder}")
    print("=" * 66)

    if not daten_ordner.exists():
        print("Datenordner fehlt - nichts zu tun.")
        return 0

    dateien = sorted(daten_ordner.glob("*.csv"))
    dateien = [d for d in dateien if d.name.lower() != "uebersicht.csv"]
    if args.instrument:
        dateien = [d for d in dateien if d.stem.upper() == args.instrument.upper()]

    if not dateien:
        print("Keine Kursdateien gefunden - nichts zu tun.")
        return 0

    print(f"{len(dateien)} Kursdatei(en) gefunden.")
    print()

    zeitzone = cfg.get("zeitzone", "Europe/Berlin")
    alle = []
    gesamt_bilder = 0

    for datei in dateien:
        name = datei.stem
        try:
            df_h1 = lade_kurse(datei, zeitzone)
        except Exception as fehler:
            print(f"  {name}: Datei nicht lesbar ({fehler}) - uebersprungen.")
            continue

        df_h4 = baue_h4(df_h1)
        treffer = signale.finde_signale(df_h4, cfg)

        if treffer.empty:
            print(f"  {name}: {len(df_h4)} H4-Kerzen, keine Stelle mit allen drei Bedingungen.")
            continue

        print(f"  {name}: {len(df_h4)} H4-Kerzen, {len(treffer)} Stellen gefunden")
        for nummer, (_, s) in enumerate(treffer.iterrows(), start=1):
            ziel = bilder / f"signal_{name}_{nummer:03d}.png"
            try:
                if charts.ausschnitt_chart(ziel, name, df_h4, s, cfg):
                    gesamt_bilder += 1
            except Exception as fehler:
                print(f"    Bild {nummer} fehlgeschlagen: {fehler}")

            zeile = s.to_dict()
            zeile["instrument"] = name
            zeile["bild"] = f"signal_{name}_{nummer:03d}.png"
            alle.append(zeile)

    if alle:
        uebersicht = pd.DataFrame(alle)
        uebersicht = uebersicht[
            ["instrument", "zeit", "richtung", "kurs", "macd_hist", "macd_vorher",
             "rsi", "rsi_steigung", "stoch_k", "stoch_d", "bild"]
        ]
        ziel = ausgabe / "signale.csv"
        uebersicht.to_csv(ziel, index=False)
        print()
        print(f"{gesamt_bilder} Bilder in {bilder}")
        print(f"Uebersicht: {ziel}")
        print()
        print("Verteilung:")
        print(uebersicht.groupby(["instrument", "richtung"]).size().to_string())
    else:
        print()
        print("Keine Stellen gefunden. Keine Bilder erzeugt.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
