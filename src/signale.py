"""
Die drei Bedingungen im H4 finden.

Gesucht werden Kerzen, an denen alle drei zusammenkommen:

1. MACD - Richtungswechsel des Histogramms (Abbau <-> Aufbau).
   Der Farbwechsel spielt keine Rolle, nur die Richtung.
2. RSI  - deutlich in dieselbe Richtung ausgerichtet.
3. Stochastik - Kreuzung von %K ueber %D in dieselbe Richtung,
   und zwar im ueberkauften bzw. ueberverkauften Bereich je nach Richtung.

Alle drei muessen in dieselbe Richtung zeigen. Gibt es an einer Kerze
beide Richtungen, wird nichts gefunden - die Stelle ist dann uneindeutig.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import indikatoren as ind


def tages_trend(df: pd.DataFrame, cfg: dict) -> pd.Series:
    """Uebergeordneter Trend aus dem Tageschart.

    Rueckgabe je H4-Kerze: 1 = Aufwaertstrend, -1 = Abwaertstrend, 0 = unklar.

    Der Trend wird aus dem Schlusskurs des Tagescharts gegenueber dem EMA
    bestimmt. Wichtig: Es zaehlt nur der letzte ABGESCHLOSSENE Tag, damit
    die laufende Tageskerze nicht vorweggenommen wird.
    """
    c = cfg.get("trendfilter", {})
    if not c.get("aktiv", False):
        return pd.Series(1.0, index=df.index)

    laenge = int(c.get("ema_laenge", 200))
    tag = df["close"].resample("1D", label="left", closed="left").last().dropna()
    if len(tag) < laenge + 2:
        return pd.Series(0.0, index=df.index)

    ema_tag = ind.ema(tag, laenge)
    trend_tag = pd.Series(0.0, index=tag.index)
    trend_tag[tag > ema_tag] = 1.0
    trend_tag[tag < ema_tag] = -1.0
    trend_tag[ema_tag.isna()] = 0.0
    # Erst nach Abschluss des Tages verfuegbar.
    trend_tag = trend_tag.shift(1).fillna(0.0)

    # Auf die H4-Kerzen uebertragen: es gilt der zuletzt bekannte Tagestrend.
    uebernommen = trend_tag.reindex(df.index, method="ffill")
    return uebernommen.fillna(0.0)


def finde_signale(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Rueckgabe: DataFrame mit einer Zeile je gefundener Stelle.

    Spalten: zeit, index, kurs, richtung, und die Werte der drei
    Indikatoren zum Zeitpunkt der Kerze.
    """
    c_macd = cfg["macd"]
    c_rsi = cfg["rsi"]
    c_sto = cfg["stochastik"]

    m = ind.macd(df["close"], c_macd["fast"], c_macd["slow"], c_macd["signal"])["hist"]
    r = ind.rsi(df["close"], c_rsi["laenge"])
    st = ind.stochastik(df, c_sto["k_periode"], c_sto["k_glaettung"], c_sto["d_periode"])
    k, d = st["k"], st["d"]

    # --- 1. MACD: Richtungswechsel des Histogramms -----------------------
    auf = m.diff() > 0      # Balken waechst
    ab = m.diff() < 0       # Balken schrumpft
    kippt_nach_oben = auf & (~auf.shift(1).fillna(False))
    kippt_nach_unten = ab & (~ab.shift(1).fillna(False))

    # --- 2. RSI: deutlich in Richtung ausgerichtet -----------------------
    kerzen = int(c_rsi["steigung_kerzen"])
    punkte = float(c_rsi["steigung_punkte"])
    steigung = r.diff(kerzen)
    rsi_long = (steigung >= punkte) & (r.diff() > 0)
    rsi_short = (steigung <= -punkte) & (r.diff() < 0)

    # --- 3. Stochastik: Kreuzung in der Zone ----------------------------
    kreuz_auf = (k > d) & (k.shift(1) <= d.shift(1))
    kreuz_ab = (k < d) & (k.shift(1) >= d.shift(1))

    if c_sto.get("beide_linien_in_zone", False):
        zone_long = (k < c_sto["untergrenze"]) & (d < c_sto["untergrenze"])
        zone_short = (k > c_sto["obergrenze"]) & (d > c_sto["obergrenze"])
    else:
        zone_long = d < c_sto["untergrenze"]
        zone_short = d > c_sto["obergrenze"]

    stoch_long = kreuz_auf & zone_long
    stoch_short = kreuz_ab & zone_short

    # --- Alle drei in dieselbe Richtung ---------------------------------
    long_alle = kippt_nach_oben & rsi_long & stoch_long
    short_alle = kippt_nach_unten & rsi_short & stoch_short

    # --- Trendfilter: nur in Richtung des uebergeordneten Trends ---------
    trend = tages_trend(df, cfg)
    if cfg.get("trendfilter", {}).get("aktiv", False):
        long_alle = long_alle & (trend > 0)
        short_alle = short_alle & (trend < 0)

    # Uneindeutige Kerzen (beide Richtungen) fallen heraus.
    beide = long_alle & short_alle
    long_alle = long_alle & ~beide
    short_alle = short_alle & ~beide

    zeilen = []
    for i in np.flatnonzero((long_alle | short_alle).to_numpy()):
        richtung = "long" if long_alle.iloc[i] else "short"
        zeilen.append(
            {
                "index": int(i),
                "zeit": df.index[i],
                "kurs": float(df["close"].iloc[i]),
                "richtung": richtung,
                "macd_hist": float(m.iloc[i]),
                "macd_vorher": float(m.iloc[i - 1]) if i > 0 else np.nan,
                "rsi": float(r.iloc[i]) if np.isfinite(r.iloc[i]) else np.nan,
                "rsi_steigung": float(steigung.iloc[i]) if np.isfinite(steigung.iloc[i]) else np.nan,
                "stoch_k": float(k.iloc[i]) if np.isfinite(k.iloc[i]) else np.nan,
                "stoch_d": float(d.iloc[i]) if np.isfinite(d.iloc[i]) else np.nan,
            }
        )

    spalten = ["index", "zeit", "kurs", "richtung", "macd_hist", "macd_vorher",
               "rsi", "rsi_steigung", "stoch_k", "stoch_d"]
    if not zeilen:
        return pd.DataFrame(columns=spalten)
    return pd.DataFrame(zeilen)
