"""
Chart-Ausschnitte fuer gefundene Signale im H4.

Fuer jede gefundene Stelle entsteht ein PNG mit vier Bereichen:

* oben der Kurs im H4, mit einer senkrechten Linie am Signalpunkt
* darunter der MACD mit farbigem Histogramm
* darunter die Stochastik mit %K und %D sowie den Zonengrenzen
* darunter der RSI

Im Titel stehen Instrument, Richtung, Zeitpunkt und die Werte der drei
Indikatoren, damit das Bild ohne Nachschlagen lesbar ist.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import indikatoren as ind  # noqa: E402

FARBE_LONG = "#2F5D9E"
FARBE_SHORT = "#E07B39"


def ausschnitt_chart(
    pfad: Path,
    name: str,
    df: pd.DataFrame,
    signal: dict | pd.Series,
    cfg: dict,
    handel: dict | pd.Series | None = None,
) -> bool:
    """Zeichnet einen Ausschnitt rund um einen Signalpunkt.

    `handel` enthaelt Ein- und Ausstieg, Stop und Ziel. Damit lassen sich
    alle vier Marken im Kursbereich einzeichnen.

    Rueckgabe: True, wenn ein Bild entstanden ist.
    """
    if df.empty:
        return False

    position = int(signal["index"])
    fenster = int(cfg["charts"]["fenster_kerzen"])
    von = max(0, position - fenster)
    bis = min(len(df), position + fenster + 1)
    teil = df.iloc[von:bis]
    if len(teil) < 10:
        return False

    fig, achsen = plt.subplots(
        4, 1, figsize=(14, 12), sharex=True,
        gridspec_kw={"height_ratios": [3, 1, 1, 1]},
    )
    ax_kurs, ax_macd, ax_stoch, ax_rsi = achsen
    x = np.arange(len(teil))

    richtung = signal["richtung"]
    farbe = FARBE_LONG if richtung == "long" else FARBE_SHORT
    pos = max(0, min(len(teil) - 1, position - von))
    kurs = float(signal["kurs"])

    # --- Kurs -----------------------------------------------------------
    ax_kurs.plot(x, teil["close"].to_numpy(), linewidth=1.0, color="#333333")
    for laenge, strich in ((50, (0, (4, 3))), (200, (0, (1, 2)))):
        e = ind.ema(teil["close"], laenge)
        if e.notna().any():
            ax_kurs.plot(x, e.to_numpy(), linewidth=0.9, color="#888888",
                         linestyle=strich, label=f"EMA{laenge}")
    ax_kurs.scatter([pos], [kurs], marker="^" if richtung == "long" else "v",
                    s=110, color=farbe, zorder=5, label=richtung.capitalize())
    # --- Stop, Ziel, Einstieg und Ausstieg einzeichnen ------------------
    if handel is not None:
        def hole(schluessel):
            try:
                wert = handel[schluessel]
            except Exception:
                return None
            return None if pd.isna(wert) else float(wert)

        stop_p = hole("stop")
        ziel_p = hole("ziel")
        einstieg_p = hole("einstieg")

        if stop_p is not None:
            ax_kurs.axhline(stop_p, color="#C62828", linestyle=":", linewidth=1.2,
                            label="Stop")
        if ziel_p is not None:
            ax_kurs.axhline(ziel_p, color="#3A9D5D", linestyle=":", linewidth=1.2,
                            label="Ziel")

        # Einstiegskerze und Ausstiegskerze markieren
        if "einstieg_zeit" in handel:
            t_ein = pd.Timestamp(handel["einstieg_zeit"])
            treffer = np.flatnonzero(teil.index == t_ein)
            if len(treffer):
                p_ein = int(treffer[0])
                ax_kurs.scatter([p_ein], [einstieg_p if einstieg_p else kurs],
                                marker="o", s=70, color="#2F5D9E", zorder=6,
                                label="Einstieg")
                for ax in (ax_macd, ax_stoch, ax_rsi):
                    ax.axvline(p_ein, color="#2F5D9E", linewidth=1.0, alpha=0.6)

        if "ausstieg_zeit" in handel:
            t_aus = pd.Timestamp(handel["ausstieg_zeit"])
            treffer = np.flatnonzero(teil.index == t_aus)
            if len(treffer):
                p_aus = int(treffer[0])
                farbe_aus = "#3A9D5D" if str(handel.get("grund", "")).startswith("Ziel") \
                    else "#C62828"
                ax_kurs.scatter([p_aus], [float(teil["close"].iloc[p_aus])],
                                marker="x", s=90, color=farbe_aus, zorder=6,
                                label="Ausstieg")
                for ax in (ax_macd, ax_stoch, ax_rsi):
                    ax.axvline(p_aus, color=farbe_aus, linewidth=1.0, alpha=0.6)

        grund = str(handel.get("grund", ""))
        ergebnis = "Ziel" if grund.startswith("Ziel") else "Stop"
        ax_kurs.set_title(ax_kurs.get_title() + f"\nAusstieg: {grund} ({ergebnis})")

    ax_kurs.set_ylabel("Kurs")
    ax_kurs.legend(loc="best", fontsize=8)
    ax_kurs.grid(alpha=0.25)

    # --- MACD -----------------------------------------------------------
    c_macd = cfg["macd"]
    m = ind.macd(teil["close"], c_macd["fast"], c_macd["slow"], c_macd["signal"])
    farben = np.where(m["hist"].to_numpy() >= 0, "#3A9D5D", "#C62828")
    ax_macd.bar(x, m["hist"].to_numpy(), color=farben, width=0.8)
    ax_macd.axhline(0, color="#555555", linewidth=0.8)
    ax_macd.set_ylabel("MACD")

    # --- Stochastik -----------------------------------------------------
    c_sto = cfg["stochastik"]
    st = ind.stochastik(teil, c_sto["k_periode"], c_sto["k_glaettung"], c_sto["d_periode"])
    ax_stoch.plot(x, st["k"].to_numpy(), linewidth=1.1, color="#2E7D32", label="%K")
    ax_stoch.plot(x, st["d"].to_numpy(), linewidth=1.1, color="#C62828", label="%D")
    ax_stoch.axhline(c_sto["obergrenze"], color="#999999", linestyle="--", linewidth=0.7)
    ax_stoch.axhline(c_sto["untergrenze"], color="#999999", linestyle="--", linewidth=0.7)
    ax_stoch.set_ylim(0, 100)
    ax_stoch.set_ylabel("Stoch")
    ax_stoch.legend(loc="best", fontsize=8)

    # --- RSI ------------------------------------------------------------
    r = ind.rsi(teil["close"], cfg["rsi"]["laenge"])
    ax_rsi.plot(x, r.to_numpy(), linewidth=1.1, color="#444444")
    ax_rsi.axhline(70, color="#999999", linestyle="--", linewidth=0.7)
    ax_rsi.axhline(30, color="#999999", linestyle="--", linewidth=0.7)
    ax_rsi.set_ylim(0, 100)
    ax_rsi.set_ylabel("RSI")
    ax_rsi.set_xlabel("Kerzen (H4)")

    # --- Senkrechte Linie am Signal in allen vier Bereichen -------------
    for ax in (ax_kurs, ax_macd, ax_stoch, ax_rsi):
        ax.axvline(pos, color=farbe, linewidth=1.4, linestyle="--", alpha=0.85)

    zeit = pd.Timestamp(signal["zeit"])
    hist = float(signal["macd_hist"])
    hist_v = float(signal["macd_vorher"])
    ax_kurs.set_title(
        f"{name}  {richtung.upper()}  {zeit:%d.%m.%Y %H:%M}\n"
        f"MACD {hist_v:+.4f} -> {hist:+.4f}   "
        f"RSI {signal['rsi']:.1f} ({signal['rsi_steigung']:+.1f})   "
        f"Stoch %K {signal['stoch_k']:.1f} / %D {signal['stoch_d']:.1f}"
    )

    fig.tight_layout()
    fig.savefig(pfad, dpi=110)
    plt.close(fig)
    return True
