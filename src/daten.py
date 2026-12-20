"""
Kursdaten von Yahoo Finance holen und als CSV speichern.

Bewusst einfach gehalten:

* Bei jedem Lauf wird der Datenordner geleert und frisch gefuellt.
* Je Instrument entsteht eine CSV mit den Spalten
  Datetime, open, high, low, close
* Die Zeitstempel stehen in der Handelszeitzone (Europe/Berlin),
  damit die Kerzengrenzen zu den Charts bei XTB passen.
"""

from __future__ import annotations

import time
from pathlib import Path

import pandas as pd

SPALTEN = ["open", "high", "low", "close"]


def leere_ordner(ordner: Path) -> int:
    """Loescht alle CSV-Dateien im Datenordner.

    Rueckgabe: Anzahl der geloeschten Dateien.
    """
    if not ordner.exists():
        ordner.mkdir(parents=True, exist_ok=True)
        return 0

    geloescht = 0
    for datei in sorted(ordner.glob("*.csv")):
        datei.unlink()
        geloescht += 1
    return geloescht


def hole_kurse(ticker: str, tage: int, zeitzone: str) -> pd.DataFrame:
    """Holt Stundenkerzen fuer einen Yahoo-Ticker.

    Yahoo liefert bei 1h hoechstens etwa 730 Tage. Wird mehr angefragt,
    lehnt es den kompletten Abruf ab, deshalb wird hier hart gekappt.
    """
    import yfinance as yf  # erst hier, damit Tests ohne Installation laufen

    if tage > 730:
        tage = 730

    roh = yf.download(
        ticker,
        period=f"{tage}d",
        interval="1h",
        auto_adjust=False,
        progress=False,
        threads=False,
    )

    if roh is None or roh.empty:
        raise RuntimeError(f"Keine Daten fuer {ticker}.")

    # yfinance liefert je nach Version einen MultiIndex in den Spalten.
    if isinstance(roh.columns, pd.MultiIndex):
        roh.columns = roh.columns.get_level_values(0)

    roh = roh.rename(columns=str.lower)
    fehlend = [c for c in SPALTEN if c not in roh.columns]
    if fehlend:
        raise RuntimeError(f"{ticker}: Spalten fehlen: {fehlend}")

    df = roh[SPALTEN].copy()
    df.index = pd.to_datetime(df.index, utc=True)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df = df.tz_convert(zeitzone).dropna()

    if df.empty:
        raise RuntimeError(f"{ticker}: keine verwertbaren Kerzen.")

    return df


def hole_mit_ersatz(meta: dict, tage: int, zeitzone: str) -> tuple[pd.DataFrame, str, str | None]:
    """Holt ein Instrument, bei Misserfolg mit dem Ersatz-Ticker.

    Rueckgabe: (Kurse, verwendeter_ticker, hinweis)
    """
    haupt = meta["yahoo"]
    grund = ""

    try:
        df = hole_kurse(haupt, tage, zeitzone)
        return df, haupt, None
    except Exception as fehler:
        grund = str(fehler)

    ersatz = meta.get("ersatz")
    if not ersatz:
        raise RuntimeError(f"{haupt}: {grund} und kein Ersatz hinterlegt.")

    df = hole_kurse(ersatz, tage, zeitzone)
    return df, ersatz, f"{haupt} nicht verfuegbar ({grund}), verwende {ersatz}"


def speichere(df: pd.DataFrame, ordner: Path, name: str) -> Path:
    """Schreibt die Kurse als CSV und gibt den Pfad zurueck."""
    ordner.mkdir(parents=True, exist_ok=True)
    ziel = ordner / f"{name}.csv"
    ausgabe = df.copy()
    ausgabe.index.name = "Datetime"
    ausgabe.to_csv(ziel)
    return ziel


def hole_alle(cfg: dict) -> list[dict]:
    """Holt alle Instrumente, leert vorher den Ordner.

    Rueckgabe: Liste mit je einem Eintrag pro Instrument, damit das
    Protokoll genau zeigt, was passiert ist.
    """
    ordner = Path(cfg["daten_ordner"])
    tage = int(cfg["zeitraum_tage"])
    zeitzone = cfg["zeitzone"]
    pause = float(cfg.get("pause_sekunden", 1.0))

    geloescht = leere_ordner(ordner)
    if geloescht:
        print(f"Alte Daten geloescht: {geloescht} Dateien in {ordner}/")

    ergebnis = []
    for meta in cfg["instrumente"]:
        name = meta["name"]
        try:
            df, ticker, hinweis = hole_mit_ersatz(meta, tage, zeitzone)
        except Exception as fehler:
            print(f"  {name}: FEHLER {fehler}")
            ergebnis.append({"name": name, "ok": False, "grund": str(fehler)})
            continue

        ziel = speichere(df, ordner, name)
        ergebnis.append(
            {
                "name": name,
                "ok": True,
                "ticker": ticker,
                "hinweis": hinweis,
                "kerzen": len(df),
                "von": df.index.min(),
                "bis": df.index.max(),
                "datei": ziel.name,
            }
        )
        print(
            f"  {name}: {len(df)} Kerzen ({ticker}) "
            f"{df.index.min():%Y-%m-%d} bis {df.index.max():%Y-%m-%d} -> {ziel.name}"
        )
        if hinweis:
            print(f"    HINWEIS {hinweis}")
        time.sleep(pause)

    return ergebnis
