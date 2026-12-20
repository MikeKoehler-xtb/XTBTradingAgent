"""
Ein- und Ausstieg fuer die gefundenen Signale.

Fuer jede gefundene Signalstelle wird ein Handel simuliert:

* Einstieg zum EROEFFNUNGSKURS der naechsten H4-Kerze. Damit schaut der
  Backtest nicht in die Zukunft: Das Signal entsteht mit dem Schluss einer
  Kerze, gehandelt wird erst danach.
* Stop und Ziel als Vielfaches der H4-ATR, gemessen am Signalpunkt.
* Ausstieg, wenn innerhalb der Kerze der Stop oder das Ziel beruehrt wird.
  Beruehrt eine Kerze beide Marken, ist die Reihenfolge aus Kerzendaten
  nicht erkennbar; dann wird konservativ der Stop gewertet und der Fall im
  Grund kenntlich gemacht.

Ausgewertet wird ohne Positionsgroesse, weil hier nur die Trefferquote
interessiert: ein Handel gilt als Gewinn, wenn das Ziel vor dem Stop
erreicht wird.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import indikatoren as ind


def simuliere(df_h4: pd.DataFrame, signale: pd.DataFrame, cfg: dict,
              atr: pd.Series | None = None) -> list[dict]:
    """Simuliert die Handels fuer alle Signalstellen.

    Rueckgabe: Liste mit je einem Eintrag pro Handel.
    """
    c = cfg["handle"]
    if atr is None:
        atr = ind.atr_h4(df_h4, int(c["atr_laenge"]))

    hoch = df_h4["high"].to_numpy()
    tief = df_h4["low"].to_numpy()
    offen = df_h4["open"].to_numpy()
    atr_w = atr.to_numpy()
    zeiten = df_h4.index
    n = len(df_h4)
    max_kerzen = int(c["max_kerzen_im_trade"])

    ergebnisse = []
    for _, s in signale.iterrows():
        i_sig = int(s["index"])
        i_ein = i_sig + 1                     # Einstieg erst zur naechsten Kerze
        if i_ein >= n:
            continue

        a = atr_w[i_sig]
        if not np.isfinite(a) or a <= 0:
            continue

        kurs = float(offen[i_ein])
        richtung = s["richtung"]
        abstand_stop = float(c["stop_atr"]) * a
        abstand_ziel = float(c["ziel_atr"]) * a

        if richtung == "long":
            stop = kurs - abstand_stop
            ziel = kurs + abstand_ziel
        else:
            stop = kurs + abstand_stop
            ziel = kurs - abstand_ziel

        treffer = None
        bis = min(n, i_ein + max_kerzen)
        for j in range(i_ein, bis):
            stop_beruehrt = (tief[j] <= stop) if richtung == "long" else (hoch[j] >= stop)
            ziel_beruehrt = (hoch[j] >= ziel) if richtung == "long" else (tief[j] <= ziel)

            if stop_beruehrt and ziel_beruehrt:
                treffer = (j, "Stop-Loss (Stop und Ziel in einer Kerze)", 0.0)
                break
            if stop_beruehrt:
                treffer = (j, "Stop-Loss", 0.0)
                break
            if ziel_beruehrt:
                treffer = (j, "Ziel", 1.0)
                break

        if treffer is None:
            j = bis - 1
            treffer = (j, "Notausstieg nach Zeitlimit", np.nan)

        j, grund, gewinn = treffer
        ergebnis = (float(hoch[j]) - kurs) if richtung == "long" else (kurs - float(tief[j]))
        ergebnisse.append(
            {
                "instrument": s.get("instrument", ""),
                "richtung": richtung,
                "signal_zeit": s["zeit"],
                "einstieg_zeit": zeiten[i_ein],
                "einstieg": round(kurs, 6),
                "stop": round(stop, 6),
                "ziel": round(ziel, 6),
                "atr": round(float(a), 6),
                "ausstieg_zeit": zeiten[j],
                "grund": grund,
                "gewinn": gewinn,          # 1 = Ziel, 0 = Stop, leer = Zeitlimit
                "kerzen_im_trade": int(j - i_ein + 1),
                "verlauf": round(ergebnis, 6),
            }
        )
    return ergebnisse


def kennzahlen(handel: list[dict], instrument: str = "") -> dict:
    """Trefferquote und Verteilung der Ausstiegsgruende."""
    if not handel:
        return {
            "instrument": instrument, "handel": 0, "ziele": 0, "stops": 0,
            "unentschieden": 0, "zeitlimit": 0, "trefferquote": 0.0,
            "mittlere_kerzen": 0.0,
        }

    ziele = sum(1 for h in handel if h["grund"] == "Ziel")
    stops = sum(1 for h in handel if h["grund"].startswith("Stop-Loss"))
    beide = sum(1 for h in handel if "einer Kerze" in h["grund"])
    limit = sum(1 for h in handel if h["grund"].startswith("Notausstieg"))
    entschieden = ziele + stops

    return {
        "instrument": instrument or handel[0].get("instrument", ""),
        "handel": len(handel),
        "ziele": ziele,
        "stops": stops,
        "unentschieden": beide,
        "zeitlimit": limit,
        "trefferquote": round(ziele / entschieden * 100.0, 2) if entschieden else 0.0,
        "mittlere_kerzen": round(
            float(np.mean([h["kerzen_im_trade"] for h in handel])), 1
        ),
    }
