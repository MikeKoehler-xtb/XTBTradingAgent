"""
Indikatoren - alle selbst berechnet, keine externe Indikator-Bibliothek.

Alle Funktionen erwarten einen pandas-DataFrame mit den Spalten
    open, high, low, close
und dem DatetimeIndex in der Zeitzone Europe/Berlin.
Rueckgabe ist jeweils eine Series bzw. ein DataFrame mit gleichem Index.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
#  Gleitende Durchschnitte
# ---------------------------------------------------------------------------
def sma(series: pd.Series, length: int) -> pd.Series:
    return series.rolling(window=length, min_periods=length).mean()


def ema(series: pd.Series, length: int) -> pd.Series:
    """Exponentieller gleitender Durchschnitt.

    Bewusst ohne adjust=True, damit die Werte den ueblichen
    Chartdarstellungen (Handelsplattformen) entsprechen.
    """
    return series.ewm(span=length, adjust=False).mean()


# ---------------------------------------------------------------------------
#  MACD
# ---------------------------------------------------------------------------
def macd(
    close: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> pd.DataFrame:
    """Rueckgabe: macd, signal, hist.

    hist = macd - signal. Ein Vorzeichenwechsel des Histogramms
    entspricht dem Kreuzen von MACD- und Signallinie.
    """
    macd_line = ema(close, fast) - ema(close, slow)
    signal_line = ema(macd_line, signal)
    hist = macd_line - signal_line
    return pd.DataFrame(
        {"macd": macd_line, "signal": signal_line, "hist": hist},
        index=close.index,
    )


# ---------------------------------------------------------------------------
#  RSI (Wilder)
# ---------------------------------------------------------------------------
def rsi(close: pd.Series, length: int = 14) -> pd.Series:
    """Relative Strength Index nach Wilder.

    Wilder glaettet mit alpha = 1/length, das entspricht
    ewm(alpha=1/length, adjust=False).
    """
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)

    avg_gain = gain.ewm(alpha=1.0 / length, adjust=False, min_periods=length).mean()
    avg_loss = loss.ewm(alpha=1.0 / length, adjust=False, min_periods=length).mean()

    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    out = 100.0 - (100.0 / (1.0 + rs))
    # Wenn avg_loss 0 ist, ist der RSI 100 (durchgehend gestiegen).
    out = out.where(avg_loss != 0.0, 100.0)
    return out


# ---------------------------------------------------------------------------
#  Stochastik
# ---------------------------------------------------------------------------
def stochastic(
    df: pd.DataFrame,
    k_periode: int = 15,
    k_glaettung: int = 3,
    d_periode: int = 3,
) -> pd.DataFrame:
    """Stochastik: %K (schnell, gruen) und %D (langsam, rot).

    %K = SMA( (Close - LowestLow) / (HighestHigh - LowestLow) * 100, k_glaettung )
    %D = SMA( %K, d_periode )
    """
    low_min = df["low"].rolling(window=k_periode, min_periods=k_periode).min()
    high_max = df["high"].rolling(window=k_periode, min_periods=k_periode).max()
    span = (high_max - low_min).replace(0.0, np.nan)

    raw_k = (df["close"] - low_min) / span * 100.0
    k = raw_k.rolling(window=k_glaettung, min_periods=k_glaettung).mean()
    d = k.rolling(window=d_periode, min_periods=d_periode).mean()
    return pd.DataFrame({"k": k, "d": d}, index=df.index)


# ---------------------------------------------------------------------------
#  ATR
# ---------------------------------------------------------------------------
def atr(df: pd.DataFrame, length: int = 14) -> pd.Series:
    """Average True Range nach Wilder."""
    prev_close = df["close"].shift(1)
    tr = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - prev_close).abs(),
            (df["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1.0 / length, adjust=False, min_periods=length).mean()


# ---------------------------------------------------------------------------
#  Swing-Punkte  (fuer Support-/Widerstandszonen, Regel 90)
# ---------------------------------------------------------------------------
def swing_points(
    df: pd.DataFrame,
    links: int = 5,
    rechts: int = 5,
) -> pd.DataFrame:
    """Findet Swing-Hochs und -Tiefs.

    Ein Swing-Hoch ist ein Hoch, das von `links` Kerzen davor und
    `rechts` Kerzen danach nicht uebertroffen wird (umgekehrt beim Tief).

    Wichtig: Damit der Backtest nicht in die Zukunft schaut, wird ein
    Swing-Punkt erst `rechts` Kerzen nach seiner Entstehung bestaetigt.
    Die Spalte `bestaetigt_ab` traegt diesen Zeitpunkt.
    """
    n = len(df)
    highs = df["high"].to_numpy()
    lows = df["low"].to_numpy()
    is_high = np.zeros(n, dtype=bool)
    is_low = np.zeros(n, dtype=bool)

    for i in range(links, n - rechts):
        window_high = highs[i - links : i + rechts + 1]
        window_low = lows[i - links : i + rechts + 1]
        if highs[i] == window_high.max() and (window_high == highs[i]).sum() == 1:
            is_high[i] = True
        if lows[i] == window_low.min() and (window_low == lows[i]).sum() == 1:
            is_low[i] = True

    idx_high = np.flatnonzero(is_high)
    idx_low = np.flatnonzero(is_low)

    rows = []
    for i in idx_high:
        rows.append(
            {
                "art": "hoch",
                "index": int(i),
                "zeit": df.index[i],
                "preis": float(highs[i]),
                "bestaetigt_ab": df.index[min(i + rechts, n - 1)],
            }
        )
    for i in idx_low:
        rows.append(
            {
                "art": "tief",
                "index": int(i),
                "zeit": df.index[i],
                "preis": float(lows[i]),
                "bestaetigt_ab": df.index[min(i + rechts, n - 1)],
            }
        )

    if not rows:
        return pd.DataFrame(
            columns=["art", "index", "zeit", "preis", "bestaetigt_ab"]
        )
    return pd.DataFrame(rows).sort_values("index").reset_index(drop=True)


def swing_levels_ab(df: pd.DataFrame) -> pd.Series:
    """Fuer jede Kerze die Liste der bis dahin bestaetigten Swing-Preise.

    Wird von der Zonenlogik (Regel 90) genutzt, damit nur Swing-Punkte
    verwendet werden, die zum jeweiligen Zeitpunkt schon sichtbar waren.
    """
    swings = swing_points(df)
    result: list[list[float]] = [[] for _ in range(len(df))]
    if swings.empty:
        return pd.Series(result, index=df.index)

    pos = {ts: i for i, ts in enumerate(df.index)}
    for _, s in swings.iterrows():
        start = pos.get(s["bestaetigt_ab"])
        if start is None:
            continue
        for i in range(start, len(df)):
            result[i].append(float(s["preis"]))
    return pd.Series(result, index=df.index)
