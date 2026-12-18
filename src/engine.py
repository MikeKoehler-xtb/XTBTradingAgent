"""
Backtest-Engine und Statustabelle.

Ablauf pro Instrument:
  1. Zeitebenen aufbauen (1h, 4h, 1d)
  2. Alle Bedingungen je Zeitebene berechnen
  3. Bedingungen der hoeheren Ebenen auf die H1-Kerzen uebertragen (asof)
  4. Kerze fuer Kerze durchlaufen, Einstiege und Ausstiege simulieren
  5. Statustabelle und Trade-Liste schreiben

Backtest-Sicherheit:
  - Jede Zeitebene wird intern verzoegert, bevor sie auf die naechste
    Ebene uebertragen wird. Eine 4h-Kerze wirkt also erst ab ihrem Ende.
  - Einstiege erfolgen zum Eroeffnungskurs der auf die Ausloesung
    folgenden H1-Kerze.
  - Hindernisse (EMAs, Swing-Punkte) werden nur mit Werten verwendet, die
    zum Entscheidungszeitpunkt bereits vorlagen.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import indicators as ind
from . import regeln as rg


STATUS_SPALTEN = [
    "zeit",
    "instrument",
    "kurs",
    "richtung_moeglich",
    "regel10_trend",
    "regel20_macd",
    "regel30_stoch",
    "regel40_rsi",
    "regel60_ausloeser",
    "pflicht_erfuellt",
    "regel80_d1_ema",
    "regel90_zone_h4",
    "regel90_zone_d1",
    "regel100_ema_h4",
    "regel100_ema_d1",
    "regel110_platz_ok",
    "einstieg",
]


@dataclass
class Trade:
    instrument: str
    richtung: str
    einstieg_zeit: pd.Timestamp
    einstieg: float
    stop: float
    ziel: float
    risiko_abstand: float
    groesse: float
    verstarkungen: dict = field(default_factory=dict)
    ausstieg_zeit: pd.Timestamp | None = None
    ausstieg: float | None = None
    grund: str = ""
    ergebnis: float = 0.0
    ergebnis_prozent: float = 0.0


def _hole_hindernisse(
    df_h4: pd.DataFrame,
    df_d1: pd.DataFrame,
    niveau: int,
) -> list[tuple[float, str]]:
    """Alle Hindernisse, die bis zur Kerze `niveau` sichtbar waren.

    Rueckgabe: Liste aus (preis, bezeichnung).
    """
    hindernisse: list[tuple[float, str]] = []
    zeit = df_h4.index[niveau]

    # EMAs im H4 (nur bis zur aktuellen Kerze gerechnet)
    teil_h4 = df_h4.iloc[: niveau + 1]
    for l in (20, 50, 100, 200):
        e = ind.ema(teil_h4["close"], l)
        if not e.empty and np.isfinite(e.iloc[-1]):
            hindernisse.append((float(e.iloc[-1]), f"EMA{l} H4"))

    # EMAs im D1, aber nur die bis dahin abgeschlossenen Tageskerzen
    teil_d1 = df_d1[df_d1.index <= zeit]
    if len(teil_d1) > 1:
        teil_d1 = teil_d1.iloc[:-1] if teil_d1.index[-1] == zeit else teil_d1
        for l in (20, 50, 100, 200):
            if len(teil_d1) >= l:
                e = ind.ema(teil_d1["close"], l)
                if np.isfinite(e.iloc[-1]):
                    hindernisse.append((float(e.iloc[-1]), f"EMA{l} D1"))

    # Swing-Punkte im H4 (bereits bestaetigt)
    swings = ind.swing_points(teil_h4, 5, 5)
    if not swings.empty:
        sichtbar = swings[swings["bestaetigt_ab"] <= zeit]
        for _, s in sichtbar.tail(30).iterrows():
            hindernisse.append((float(s["preis"]), "Swing H4"))

    return hindernisse


def _naechstes_hindernis(
    hindernisse: list[tuple[float, str]],
    kurs: float,
    richtung: str,
) -> tuple[float, str] | None:
    """Das naechste Hindernis in Trade-Richtung."""
    if richtung == "long":
        kandidaten = [h for h in hindernisse if h[0] > kurs]
        if not kandidaten:
            return None
        return min(kandidaten, key=lambda h: h[0])
    kandidaten = [h for h in hindernisse if h[0] < kurs]
    if not kandidaten:
        return None
    return max(kandidaten, key=lambda h: h[0])


def backtest_instrument(
    name: str,
    ebenen: dict[str, pd.DataFrame],
    cfg: dict,
    startkapital: float,
    zonen_h4: pd.DataFrame,
    zonen_d1: pd.DataFrame,
) -> tuple[pd.DataFrame, list[Trade]]:
    df_h1 = ebenen["1h"]
    df_h4 = ebenen["4h"]
    df_d1 = ebenen["1d"]

    # --- Bedingungen je Zeitebene -----------------------------------------
    trend_d1 = rg.regel10_trend(df_d1, cfg["regel10_trend"])

    macd_long_h4, macd_short_h4 = rg.regel20_macd(df_h4, cfg["regel20_macd_h4"])
    stoch_long_h4, stoch_short_h4 = rg.regel30_stochastik(df_h4, cfg["regel30_stoch_h4"])
    rsi_long_h4, rsi_short_h4 = rg.regel40_rsi(df_h4, cfg["regel40_rsi_h4"])
    ausl_long_h1, ausl_short_h1 = rg.regel60_ausloeser(df_h1, cfg["regel60_ausloeser_h1"])

    d1_long, d1_short = rg.regel80_d1_emas(df_d1, cfg["regel80_d1_ema_unterstuetzung"])
    r100_h4 = rg.regel100_ema_richtung(df_h4, cfg["regel100_ema_ausrichtung"])
    r100_d1 = rg.regel100_ema_richtung(df_d1, cfg["regel100_ema_ausrichtung"])

    # --- Uebertragung auf die H1-Kerzen ------------------------------------
    idx = df_h1.index

    def auf_h1(serie: pd.Series, quell_index) -> pd.Series:
        return rg._auf_ziel_bringen(serie, quell_index, idx)

    t_d1 = auf_h1(trend_d1, df_d1.index)
    m_long = auf_h1(macd_long_h4, df_h4.index)
    m_short = auf_h1(macd_short_h4, df_h4.index)
    s_long = auf_h1(stoch_long_h4, df_h4.index)
    s_short = auf_h1(stoch_short_h4, df_h4.index)
    r_long = auf_h1(rsi_long_h4, df_h4.index)
    r_short = auf_h1(rsi_short_h4, df_h4.index)
    a_long = ausl_long_h1.reindex(idx).fillna(0.0)
    a_short = ausl_short_h1.reindex(idx).fillna(0.0)
    v80_long = auf_h1(d1_long, df_d1.index)
    v80_short = auf_h1(d1_short, df_d1.index)
    v100_h4_long = auf_h1(r100_h4["long"], df_h4.index)
    v100_h4_short = auf_h1(r100_h4["short"], df_h4.index)
    v100_d1_long = auf_h1(r100_d1["long"], df_d1.index)
    v100_d1_short = auf_h1(r100_d1["short"], df_d1.index)

    # H1 auf H4 abbilden, um die Hindernisse zu kennen
    h4_start = df_h4.index
    _pos_h4 = pd.Series(range(len(h4_start)), index=h4_start)
    _stellen = _pos_h4.index.searchsorted(pd.DatetimeIndex(idx), side="right") - 1
    h1_zu_h4 = pd.Series(
        np.where(_stellen >= 0, _pos_h4.to_numpy()[np.clip(_stellen, 0, None)], np.nan),
        index=idx,
    )

    # --- Durchlauf ---------------------------------------------------------
    kapital = startkapital
    trades: list[Trade] = []
    offener: Trade | None = None
    status_zeilen: list[dict] = []

    risiko = cfg["konto"]["risiko_pro_trade"]
    cr_min = cfg["regel110_platz"]["min_cr"]
    cr_ziel = cfg["regel110_platz"]["ziel_cr"]
    stop_puffer = cfg["regel120_risiko"]["stop_puffer_atr"]
    trailing = cfg["regel120_risiko"]["trailing_break_even"]
    be_anteil = cfg["regel120_risiko"]["break_even_ab_anteil"]

    atr_h4 = ind.atr(df_h4, 14)
    naehe90 = cfg["regel90_zonen"]["naehe_prozent"]

    for i in range(1, len(df_h1)):
        zeit = idx[i]
        kurs = float(df_h1["open"].iloc[i])   # Ausfuehrung zum Eroeffnungskurs
        hoch = float(df_h1["high"].iloc[i])
        tief = float(df_h1["low"].iloc[i])

        # --- offene Position verwalten ------------------------------------
        if offener is not None:
            stop, ziel = offener.stop, offener.ziel
            getroffen = None
            if offener.richtung == "long":
                if tief <= stop:
                    getroffen = (stop, "Stop-Loss")
                elif hoch >= ziel:
                    getroffen = (ziel, "Ziel")
            else:
                if hoch >= stop:
                    getroffen = (stop, "Stop-Loss")
                elif tief <= ziel:
                    getroffen = (ziel, "Ziel")

            if getroffen is not None:
                preis, grund = getroffen
                offener.ausstieg_zeit = zeit
                offener.ausstieg = preis
                offener.grund = grund
                if offener.richtung == "long":
                    pnl = (preis - offener.einstieg) * offener.groesse
                else:
                    pnl = (offener.einstieg - preis) * offener.groesse
                offener.ergebnis = pnl
                offener.ergebnis_prozent = pnl / kapital * 100.0 if kapital else 0.0
                kapital += pnl
                trades.append(offener)
                offener = None
            elif trailing:
                # Break-even, sobald der halbe Weg zum Ziel geschafft ist
                weg = offener.ziel - offener.einstieg
                if offener.richtung == "long" and hoch >= offener.einstieg + weg * be_anteil:
                    offener.stop = max(offener.stop, offener.einstieg)
                elif offener.richtung == "short" and tief <= offener.einstieg - abs(weg) * be_anteil:
                    offener.stop = min(offener.stop, offener.einstieg)

        # --- Signale fuer diese Kerze -------------------------------------
        idx_h4 = int(h1_zu_h4.iloc[i]) if np.isfinite(h1_zu_h4.iloc[i]) else -1

        moeglich_long = (t_d1.iloc[i] > 0)
        moeglich_short = (t_d1.iloc[i] < 0)
        richtung_moeglich = "long" if moeglich_long else ("short" if moeglich_short else "-")

        pf_long = moeglich_long and m_long.iloc[i] > 0 and s_long.iloc[i] > 0 and r_long.iloc[i] > 0
        pf_short = moeglich_short and m_short.iloc[i] > 0 and s_short.iloc[i] > 0 and r_short.iloc[i] > 0

        ausl_long = a_long.iloc[i] > 0
        ausl_short = a_short.iloc[i] > 0

        # Verstarkungen
        z_h4 = rg.regel90_treffer(zonen_h4, zeit, kurs, "long" if moeglich_long else "short", naehe90) if (moeglich_long or moeglich_short) else []
        z_d1 = rg.regel90_treffer(zonen_d1, zeit, kurs, "long" if moeglich_long else "short", naehe90) if (moeglich_long or moeglich_short) else []

        v_long = {
            "regel80": bool(v80_long.iloc[i] > 0),
            "regel90_h4": bool(len(z_h4) > 0),
            "regel90_d1": bool(len(z_d1) > 0),
            "regel100_h4": float(v100_h4_long.iloc[i]),
            "regel100_d1": float(v100_d1_long.iloc[i]),
        }
        v_short = {
            "regel80": bool(v80_short.iloc[i] > 0),
            "regel90_h4": bool(len(z_h4) > 0),
            "regel90_d1": bool(len(z_d1) > 0),
            "regel100_h4": float(v100_h4_short.iloc[i]),
            "regel100_d1": float(v100_d1_short.iloc[i]),
        }

        einstieg_ja = False
        platz_ok = ""
        einstieg_richtung = "-"

        if offener is None and idx_h4 >= 0 and (pf_long or pf_short):
            richtung = "long" if pf_long else "short"
            verstarkungen = v_long if richtung == "long" else v_short
            ausloeser = ausl_long if richtung == "long" else ausl_short

            if ausloeser:
                hindernisse = _hole_hindernisse(df_h4, df_d1, idx_h4)
                naechstes = _naechstes_hindernis(hindernisse, kurs, richtung)
                atr_wert = float(atr_h4.iloc[idx_h4]) if idx_h4 < len(atr_h4) else np.nan

                if naechstes is not None and np.isfinite(atr_wert) and atr_wert > 0:
                    h_preis, h_name = naechstes
                    # Widerstand darf nicht direkt am Kurs kleben
                    if richtung == "long" and h_preis > kurs:
                        # Stop hinter das Hindernis ist hier nicht sinnvoll:
                        # Regel 120 setzt den Stop hinter den Widerstand, der
                        # den Einstieg begrenzt hat -> naechstes Hindernis
                        # ist zugleich die Begrenzung nach oben.
                        # Der Stop liegt am zuletzt durchbrochenen Hindernis
                        # unterhalb des Kurses.
                        stuetzen = [h for h in hindernisse if h[0] < kurs]
                        if stuetzen:
                            s_preis, _ = max(stuetzen, key=lambda h: h[0])
                            risiko_abstand = kurs - (s_preis - stop_puffer * atr_wert)
                            ziel = min(h_preis - atr_wert * cfg["regel110_platz"]["abstand_vor_hindernis_atr"],
                                       kurs + cr_ziel * risiko_abstand)
                            if risiko_abstand > 0 and (ziel - kurs) / risiko_abstand >= cr_min:
                                platz_ok = "ja"
                                einstieg_ja = True
                            else:
                                platz_ok = "nein"
                        else:
                            platz_ok = "nein_keine_stuetze"
                    elif richtung == "short" and h_preis < kurs:
                        stuetzen = [h for h in hindernisse if h[0] > kurs]
                        if stuetzen:
                            s_preis, _ = min(stuetzen, key=lambda h: h[0])
                            risiko_abstand = (s_preis + stop_puffer * atr_wert) - kurs
                            ziel = max(h_preis + atr_wert * cfg["regel110_platz"]["abstand_vor_hindernis_atr"],
                                       kurs - cr_ziel * risiko_abstand)
                            if risiko_abstand > 0 and (kurs - ziel) / risiko_abstand >= cr_min:
                                platz_ok = "ja"
                                einstieg_ja = True
                            else:
                                platz_ok = "nein"
                        else:
                            platz_ok = "nein_keine_stuetze"
                    else:
                        platz_ok = "nein_richtung"

                    if einstieg_ja:
                        if richtung == "long":
                            stop = kurs - risiko_abstand
                        else:
                            stop = kurs + risiko_abstand
                        groesse = (kapital * risiko) / risiko_abstand
                        einstieg_richtung = richtung
                        offener = Trade(
                            instrument=name,
                            richtung=richtung,
                            einstieg_zeit=zeit,
                            einstieg=kurs,
                            stop=stop,
                            ziel=ziel,
                            risiko_abstand=risiko_abstand,
                            groesse=groesse,
                            verstarkungen=verstarkungen,
                        )
                else:
                    platz_ok = "nein_kein_hindernis"

        status_zeilen.append(
            {
                "zeit": zeit,
                "instrument": name,
                "kurs": round(kurs, 5),
                "richtung_moeglich": richtung_moeglich,
                "regel10_trend": int(t_d1.iloc[i]),
                "regel20_macd": int(m_long.iloc[i] if moeglich_long else m_short.iloc[i]),
                "regel30_stoch": int(s_long.iloc[i] if moeglich_long else s_short.iloc[i]),
                "regel40_rsi": int(r_long.iloc[i] if moeglich_long else r_short.iloc[i]),
                "regel60_ausloeser": int(einstieg_ja),
                "pflicht_erfuellt": int(pf_long or pf_short),
                "regel80_d1_ema": int(v_long["regel80"] if moeglich_long else v_short["regel80"]),
                "regel90_zone_h4": int(v_long["regel90_h4"] if moeglich_long else v_short["regel90_h4"]),
                "regel90_zone_d1": int(v_long["regel90_d1"] if moeglich_long else v_short["regel90_d1"]),
                "regel100_ema_h4": v_long["regel100_h4"] if moeglich_long else v_short["regel100_h4"],
                "regel100_ema_d1": v_long["regel100_d1"] if moeglich_long else v_short["regel100_d1"],
                "regel110_platz_ok": platz_ok,
                "einstieg": einstieg_richtung if einstieg_ja else "-",
            }
        )

    return pd.DataFrame(status_zeilen), trades
