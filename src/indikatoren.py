"""
Indikatoren fuer die Chart-Analyse im H4.

Alle selbst berechnet, ohne zusaetzliche Indikator-Bibliothek.
Erwartet einen DataFrame mit open, high, low, close und DatetimeIndex.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def ema(serie: pd.Series, laenge: int) -> pd.Series:
    """Exponentieller gleitender Durchschnitt."""
    return serie.ewm(span=laenge, adjust=False).mean()


def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """Rueckgabe: macd, signal, hist."""
    macd_linie = ema(close, fast) - ema(close, slow)
    signal_linie = ema(macd_linie, signal)
    hist = macd_linie - signal_linie
    return pd.DataFrame(
        {"macd": macd_linie, "signal": signal_linie, "hist": hist}, index=close.index
    )


def rsi(close: pd.Series, laenge: int = 14) -> pd.Series:
    """RSI nach Wilder (alpha = 1/laenge)."""
    delta = close.diff()
    gewinn = delta.clip(lower=0.0)
    verlust = -delta.clip(upper=0.0)
    avg_gewinn = gewinn.ewm(alpha=1.0 / laenge, adjust=False, min_periods=laenge).mean()
    avg_verlust = verlust.ewm(alpha=1.0 / laenge, adjust=False, min_periods=laenge).mean()
    rs = avg_gewinn / avg_verlust.replace(0.0, np.nan)
    out = 100.0 - (100.0 / (1.0 + rs))
    return out.where(avg_verlust != 0.0, 100.0)


def stochastik(
    df: pd.DataFrame,
    k_periode: int = 15,
    k_glaettung: int = 3,
    d_periode: int = 3,
) -> pd.DataFrame:
    """Stochastik: %K (schnell) und %D (langsam)."""
    tief = df["low"].rolling(window=k_periode, min_periods=k_periode).min()
    hoch = df["high"].rolling(window=k_periode, min_periods=k_periode).max()
    spanne = (hoch - tief).replace(0.0, np.nan)
    roh = (df["close"] - tief) / spanne * 100.0
    k = roh.rolling(window=k_glaettung, min_periods=k_glaettung).mean()
    d = k.rolling(window=d_periode, min_periods=d_periode).mean()
    return pd.DataFrame({"k": k, "d": d}, index=df.index)


def atr_h4(df: pd.DataFrame, laenge: int = 14) -> pd.Series:
    """Average True Range nach Wilder.

    Erwartet einen DataFrame mit high, low, close.
    """
    vorher = df["close"].shift(1)
    tr = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - vorher).abs(),
            (df["low"] - vorher).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1.0 / laenge, adjust=False, min_periods=laenge).mean()
