"""
Grafische Ausgabe.

Erzeugt zwei Arten von Bildern:

1. Trade-Charts (charts/trade_<INSTRUMENT>_<NR>.png)
   Kurs im 4h-Chart um den Einstieg herum, mit Ein- und Ausstieg,
   Stop und Ziel, darunter MACD, Stochastik und RSI.

2. Equity-Kurven (charts/equity_<INSTRUMENT>.png)
   Kapitalverlauf und Drawdown je Instrument.

Wichtig: matplotlib wird ohne Anzeigetreiber benutzt ("Agg"), damit die
Bilder auf GitHub Actions ohne Bildschirm entstehen.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import indicators as ind  # noqa: E402


def _kurz(zeit) -> str:
    try:
        return pd.Timestamp(zeit).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(zeit)


def trade_chart(
    pfad: Path,
    name: str,
    df_h4: pd.DataFrame,
    trade,
    fenster: int,
    cfg: dict,
) -> bool:
    """Chart rund um einen einzelnen Trade. True, wenn ein Bild entstand."""
    if df_h4.empty:
        return False

    zeit = pd.Timestamp(getattr(trade, "einstieg_zeit", None))
    if pd.isna(zeit):
        return False

    # Position der Einstiegskerze finden
    positionen = df_h4.index.searchsorted(zeit, side="right") - 1
    if positionen < 0:
        return False

    von = max(0, positionen - fenster)
    bis = min(len(df_h4), positionen + fenster + 1)
    teil = df_h4.iloc[von:bis]
    if teil.empty:
        return False

    fig, achsen = plt.subplots(
        4, 1, figsize=(14, 12), sharex=True,
        gridspec_kw={"height_ratios": [3, 1, 1, 1]},
    )
    ax_kurs, ax_macd, ax_stoch, ax_rsi = achsen

    x = np.arange(len(teil))

    # --- Kurs -----------------------------------------------------------
    ax_kurs.plot(x, teil["close"].to_numpy(), linewidth=1.0, label="Kurs H4")
    for laenge, farbe in ((20, "#888888"), (50, "#444444"), (100, "#111111"), (200, "#aa0000")):
        e = ind.ema(teil["close"], laenge)
        if e.notna().any():
            ax_kurs.plot(x, e.to_numpy(), linewidth=0.8, color=farbe, label=f"EMA{laenge}")

    einstieg = float(trade.einstieg)
    stop = float(trade.stop)
    ziel = float(trade.ziel)
    ist_long = trade.richtung == "long"

    ax_kurs.axhline(stop, color="#cc0000", linestyle=":", linewidth=1.0, label="Stop")
    ax_kurs.axhline(ziel, color="#008800", linestyle=":", linewidth=1.0, label="Ziel")

    pos_ein = max(0, min(len(teil) - 1, positionen - von))
    ax_kurs.scatter(
        [pos_ein], [einstieg], marker="^" if ist_long else "v", s=90,
        color="#0055cc", zorder=5, label="Einstieg",
    )
    if getattr(trade, "ausstieg", None) is not None:
        pos_aus = df_h4.index.searchsorted(pd.Timestamp(trade.ausstieg_zeit), side="right") - 1
        pos_aus = max(0, min(len(teil) - 1, pos_aus - von))
        ax_kurs.scatter(
            [pos_aus], [float(trade.ausstieg)], marker="x", s=90,
            color="#000000", zorder=5, label="Ausstieg",
        )
    ax_kurs.set_ylabel("Kurs")
    ax_kurs.legend(loc="best", fontsize=7, ncol=3)
    ax_kurs.grid(alpha=0.25)

    # --- MACD (Regel 20) -------------------------------------------------
    m = ind.macd(teil["close"], cfg["regel20_macd_h4"]["fast"],
                 cfg["regel20_macd_h4"]["slow"], cfg["regel20_macd_h4"]["signal"])
    farben = np.where(m["hist"].to_numpy() >= 0, "#2e7d32", "#c62828")
    ax_macd.bar(x, m["hist"].to_numpy(), color=farben, width=0.8)
    ax_macd.axhline(0, color="#444444", linewidth=0.8)
    ax_macd.set_ylabel("MACD")

    # --- Stochastik (Regel 30) -------------------------------------------
    st = ind.stochastic(teil, cfg["regel30_stoch_h4"]["k_periode"],
                        cfg["regel30_stoch_h4"]["k_glaettung"],
                        cfg["regel30_stoch_h4"]["d_periode"])
    ax_stoch.plot(x, st["k"].to_numpy(), color="#2e7d32", linewidth=1.0, label="%K")
    ax_stoch.plot(x, st["d"].to_numpy(), color="#c62828", linewidth=1.0, label="%D")
    ax_stoch.axhline(cfg["regel30_stoch_h4"]["obergrenze"], color="#999999",
                     linestyle="--", linewidth=0.7)
    ax_stoch.axhline(cfg["regel30_stoch_h4"]["untergrenze"], color="#999999",
                     linestyle="--", linewidth=0.7)
    ax_stoch.set_ylim(0, 100)
    ax_stoch.set_ylabel("Stoch")
    ax_stoch.legend(loc="best", fontsize=7)

    # --- RSI (Regel 40) --------------------------------------------------
    r = ind.rsi(teil["close"], cfg["regel40_rsi_h4"]["laenge"])
    ax_rsi.plot(x, r.to_numpy(), color="#444444", linewidth=1.0)
    ax_rsi.axhline(70, color="#999999", linestyle="--", linewidth=0.7)
    ax_rsi.axhline(30, color="#999999", linestyle="--", linewidth=0.7)
    ax_rsi.set_ylim(0, 100)
    ax_rsi.set_ylabel("RSI")
    ax_rsi.set_xlabel("Kerzen (H4)")

    # Senkrechte Markierung am Einstieg, ueber alle vier Bereiche,
    # damit der Moment des Einstiegs in jedem Panel ablesbar ist.
    for _ax in (ax_kurs, ax_macd, ax_stoch, ax_rsi):
        _ax.axvline(pos_ein, color="#0055cc", linewidth=1.2, linestyle="--", alpha=0.8)

    ergebnis = getattr(trade, "ergebnis", 0.0)
    crv = getattr(trade, "crv", 0.0)
    ax_kurs.set_title(
        f"{name}  {trade.richtung.upper()}  Einstieg {_kurz(trade.einstieg_zeit)}\n"
        f"Ausstieg: {getattr(trade, 'grund', '')}   "
        f"Ergebnis {ergebnis:+.2f}   CRV {crv:.2f}"
    )

    fig.tight_layout()
    fig.savefig(pfad, dpi=110)
    plt.close(fig)
    return True


def equity_chart(pfad: Path, name: str, trades: list, startkapital: float) -> bool:
    """Kapitalverlauf und Drawdown fuer ein Instrument."""
    if not trades:
        return False

    sortiert = sorted(trades, key=lambda t: t.ausstieg_zeit or t.einstieg_zeit)
    kapital = startkapital
    zeiten = [sortiert[0].einstieg_zeit]
    kurve = [kapital]
    for t in sortiert:
        kapital += t.ergebnis
        zeiten.append(t.ausstieg_zeit or t.einstieg_zeit)
        kurve.append(kapital)

    kurve_arr = np.array(kurve, dtype=float)
    spitze = np.maximum.accumulate(kurve_arr)
    dd = (kurve_arr - spitze) / spitze * 100.0

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(12, 6), sharex=True,
        gridspec_kw={"height_ratios": [3, 1]},
    )
    ax1.plot(zeiten, kurve_arr, linewidth=1.2)
    ax1.axhline(startkapital, color="#999999", linestyle="--", linewidth=0.8)
    ax1.set_ylabel("Kapital")
    ax1.set_title(f"{name} - Equity-Kurve ({len(sortiert)} Trades)")
    ax1.grid(alpha=0.25)

    ax2.fill_between(zeiten, dd, 0, color="#c62828", alpha=0.4)
    ax2.set_ylabel("Drawdown %")
    ax2.set_xlabel("Zeit")
    ax2.grid(alpha=0.25)

    fig.tight_layout()
    fig.savefig(pfad, dpi=110)
    plt.close(fig)
    return True
