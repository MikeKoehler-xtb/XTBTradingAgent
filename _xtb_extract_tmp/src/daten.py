"""
Daten laden und Zeitebenen bilden.

Quelle: Yahoo Finance ueber yfinance.
1h-Kerzen werden geladen; 4h- und 1d-Kerzen entstehen daraus durch
Resampling. Damit passen die Kerzengrenzen zur Zeitzone Europe/Berlin.

Wichtig fuer den Backtest: Alle Zeitebenen werden so verschoben, dass die
Entscheidung auf einer Zeitebene erst dann sichtbar ist, wenn die Kerze
abgeschlossen ist. Das passiert in engine.py ueber `shift(1)`.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

AUSGABE_SPALTEN = ["open", "high", "low", "close"]


def lade_h1(ticker: str, tage: int, cache_ordner: Path | None = None) -> pd.DataFrame:
    """Laedt 1h-Kerzen fuer einen Yahoo-Ticker.

    `tage` ist die gewuenschte Historie in Tagen. Yahoo liefert bei 1h
    hoechstens etwa 730 Tage. Wird der Zeitraum groesser angefragt,
    liefert Yahoo trotzdem nur diesen Bereich.
    """
    import yfinance as yf  # erst hier, damit Tests ohne Installation laufen

    # Yahoo lehnt bei 1h-Kerzen jeden Zeitraum ueber 730 Tagen komplett ab.
    # Deshalb hier hart kappen, unabhaengig davon, was aufgerufen wurde.
    if tage > 730:
        tage = 730

    if cache_ordner is not None:
        cache_ordner.mkdir(parents=True, exist_ok=True)
        datei = cache_ordner / f"{ticker.replace('=', '_').replace('^', '_')}.parquet"
        if datei.exists():
            df = pd.read_parquet(datei)
            if not df.empty:
                return df

    roh = yf.download(
        ticker,
        period=f"{tage}d",
        interval="1h",
        auto_adjust=False,
        progress=False,
        threads=False,
    )

    if roh is None or roh.empty:
        raise RuntimeError(f"Keine Daten fuer {ticker} geladen.")

    # yfinance liefert bei einem einzelnen Ticker je nach Version
    # einen MultiIndex. Beides abfangen.
    if isinstance(roh.columns, pd.MultiIndex):
        roh.columns = roh.columns.get_level_values(0)

    roh = roh.rename(columns=str.lower)
    fehlend = [c for c in AUSGABE_SPALTEN if c not in roh.columns]
    if fehlend:
        raise RuntimeError(f"{ticker}: Spalten fehlen: {fehlend}")

    df = roh[AUSGABE_SPALTEN].copy()
    df.index = pd.to_datetime(df.index, utc=True)
    df = df[~df.index.duplicated(keep="last")].sort_index()

    # In die Handelszeitzone bringen, dann Kerzengrenzen korrekt bilden.
    df = df.tz_convert("Europe/Berlin").dropna()

    if cache_ordner is not None:
        datei = cache_ordner / f"{ticker.replace('=', '_').replace('^', '_')}.parquet"
        try:
            df.to_parquet(datei)
        except Exception:
            # Cache ist optional. Wenn parquet fehlt, laeuft alles weiter.
            pass

    return df


def resample(df: pd.DataFrame, regel: str, rechts_geschlossen: bool = True) -> pd.DataFrame:
    """Bildet aus 1h-Kerzen die gewuenschte Zeitebene.

    parameter `regel` ist ein pandas-Frequency-String: "4h" oder "1D".
    `label="left"` und `closed="left"` sorgen dafuer, dass die Kerze
    den Zeitstempel ihres Beginns traegt, wie in xStation.
    """
    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    out = df.resample(regel, label="left", closed="left").agg(agg).dropna()
    return out


def baue_zeitebenen(df_h1: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Liefert ein Dict mit den drei verwendeten Zeitebenen.

    "1h"  : roh
    "4h"  : aus 1h gebildet
    "1d"  : aus 1h gebildet (Tageskerze ab 00:00 Uhr deutscher Zeit)
    """
    return {
        "1h": df_h1,
        "4h": resample(df_h1, "4h"),
        "1d": resample(df_h1, "1D"),
    }


def lade_mit_rueckfall(meta: dict, tage: int, cache_ordner: Path | None = None):
    """Laedt einen Ticker, bei Misserfolg den Ersatz-Ticker.

    Rueckgabe: (DataFrame, verwendeter_ticker, Hinweis)

    Der Hinweis ist None, wenn der Hauptticker griff. Sonst nennt er den
    Ersatz und den Grund, damit im Protokoll sichtbar ist, woher die
    Kurse stammen.
    """
    haupt = meta["yahoo"]
    try:
        df = lade_h1(haupt, tage, cache_ordner)
        if not df.empty:
            return df, haupt, None
        grund = "keine Daten"
    except Exception as fehler:
        grund = str(fehler)

    ersatz = meta.get("yahoo_ersatz")
    if not ersatz:
        raise RuntimeError(f"{haupt}: {grund} und kein Ersatz-Ticker hinterlegt.")

    df = lade_h1(ersatz, tage, cache_ordner)
    if df.empty:
        raise RuntimeError(f"{haupt} und {ersatz}: keine Daten.")
    return df, ersatz, f"{haupt} nicht verfuegbar ({grund}), verwende {ersatz}"
