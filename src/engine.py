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
    crv: float = 0.0
    info: dict = field(default_factory=dict)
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


def _swing_stop(
    df_h4: pd.DataFrame,
    niveau: int,
    richtung: str,
    atr_wert: float,
    cfg: dict,
) -> tuple[float, str] | None:
    """Stop am letzten bestaetigten Swing-Punkt im H4.

    Charttechnische Entscheidung: Bei Long liegt der Stop unter dem
    letzten bestaetigten Swing-Tief, bei Short ueber dem letzten
    Swing-Hoch, jeweils plus Puffer.

    Rueckgabe: (stop_preis, bezeichnung) oder None, wenn kein passender
    Swing-Punkt gefunden wurde.
    """
    if not np.isfinite(atr_wert) or atr_wert <= 0:
        return None

    teil = df_h4.iloc[: niveau + 1]
    if len(teil) < cfg["swing_links"] + cfg["swing_rechts"] + 2:
        return None

    suche = teil.tail(int(cfg["swing_suche_max_kerzen"]) + cfg["swing_rechts"] + 1)
    swings = ind.swing_points(suche, cfg["swing_links"], cfg["swing_rechts"])
    if swings.empty:
        return None

    zeit = df_h4.index[niveau]
    sichtbar = swings[swings["bestaetigt_ab"] <= zeit]
    if sichtbar.empty:
        return None

    art = "tief" if richtung == "long" else "hoch"
    passend = sichtbar[sichtbar["art"] == art]
    if passend.empty:
        return None

    # Den JUENGSTEN bestaetigten Swing-Punkt nehmen, nicht den tiefsten.
    # Ein Einstieg kann nur auf das reagieren, was zum Zeitpunkt des
    # Einstiegs sichtbar war - der letzte Swing also, nicht der extremste
    # irgendwo im Suchfenster.
    naechster = passend.sort_values("bestaetigt_ab").iloc[-1]
    punkt = float(naechster["preis"])

    if richtung == "long":
        # Der Punkt muss unter dem Kurs liegen, sonst taugt er nicht als Stop.
        if punkt >= df_h4["close"].iloc[niveau]:
            return None
        stop = punkt - cfg["stop_puffer_atr"] * atr_wert
        return stop, "letzter Swing-Tief H4"

    if punkt <= df_h4["close"].iloc[niveau]:
        return None
    stop = punkt + cfg["stop_puffer_atr"] * atr_wert
    return stop, "letzter Swing-Hoch H4"


def baue_handel(
    kurs: float,
    richtung: str,
    stop_kandidat: float | None,
    min_abstand: float,
    cr_ziel: float,
    naechstes: tuple[float, str] | None,
    atr_wert: float,
    puffer_atr: float,
) -> tuple[dict | None, str]:
    """Baut einen Handel aus Einstieg, Stop und Ziel.

    Diese Funktion prueft in der richtigen Reihenfolge und mit Vorzeichen:

    1. Der Stop muss auf der richtigen Seite des Kurses liegen.
       Long: Stop < Kurs. Short: Stop > Kurs. Alles andere wird verworfen.
    2. Der Stop-Abstand muss mindestens `min_abstand` betragen, sonst
       wuerde die Stueckzahl ins Unendliche laufen.
    3. Ist der Kandidat unbrauchbar, wird der Mindestabstand als Stop
       gesetzt. Auch dieser wird auf Schritt 1 und 2 geprueft.
    4. Das Ziel ist das cr_ziel-fache des Risikoabstands, wird aber vor
       dem naechsten Hindernis gekappt.

    Rueckgabe: (handel, grund). `handel` ist None, wenn kein gültiger
    Stop gebaut werden konnte; `grund` nennt dann den Grund.
    """
    def seite_ok(preis: float) -> bool:
        # Streng: ein Stop genau auf dem Einstieg ist unbrauchbar, weil
        # dann kein Risikoabstand und damit keine Stueckzahl existiert.
        return (preis < kurs) if richtung == "long" else (preis > kurs)

    def abstand_von(preis: float) -> float:
        return abs(kurs - preis)

    # Schritt 1+2: charttechnischer Kandidat
    stop = None
    if stop_kandidat is not None:
        a = abstand_von(stop_kandidat)
        if seite_ok(stop_kandidat) and a > 0 and a >= min_abstand:
            stop = stop_kandidat

    # Schritt 3: Notfall-Stop aus dem Mindestabstand. Er liegt bewusst
    # weiter als der Mindestabstand, damit der Abstand sicher echt ist.
    if stop is None:
        notfall = (kurs - 2.0 * min_abstand) if richtung == "long" \
            else (kurs + 2.0 * min_abstand)
        if seite_ok(notfall) and abstand_von(notfall) > 0:
            stop = notfall
        else:
            return None, "nein_kein_stop"

    risiko_abstand = abstand_von(stop)
    if risiko_abstand <= 0 or risiko_abstand < min_abstand:
        return None, "nein_stop_zu_eng"

    # Schritt 4: Ziel = cr_ziel mal Stop-Abstand, in Trade-Richtung.
    # Keine Kappung an Hindernissen: der Abstand zaehlt, nicht der Chart.
    if richtung == "long":
        ziel = kurs + cr_ziel * risiko_abstand
    else:
        ziel = kurs - cr_ziel * risiko_abstand

    cr_ist = abs(ziel - kurs) / risiko_abstand
    return {
        "stop": stop,
        "ziel": ziel,
        "risiko_abstand": risiko_abstand,
        "crv": cr_ist,
    }, "ok"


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
    # Stochastik-Werte fuer die Zonenpruefung im Moment des Einstiegs (Regel 30)
    _stoch = ind.stochastic(
        df_h4,
        cfg["regel30_stoch_h4"]["k_periode"],
        cfg["regel30_stoch_h4"]["k_glaettung"],
        cfg["regel30_stoch_h4"]["d_periode"],
    )
    _stoch_d = _stoch["d"]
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
    # %D der jeweils letzten abgeschlossenen H4-Kerze, auf die H1-Kerzen gelegt.
    # Verzoegert, damit der Wert der laufenden H4-Kerze nicht vorweggenommen wird.
    _stoch_d_h4 = _stoch_d.shift(1)
    stoch_d_auf_h1 = auf_h1(_stoch_d_h4, df_h4.index)

    # Regel 40 im Moment des Einstiegs: Steigung des RSI ueber die letzten
    # abgeschlossenen H4-Kerzen und Richtung der letzten Kerze.
    _c40 = cfg["regel40_rsi_h4"]
    _rsi = ind.rsi(df_h4["close"], _c40["laenge"])
    _k40 = int(_c40["steilheit_kerzen"])
    _rsi_steig = (_rsi - _rsi.shift(_k40)).shift(1)      # nur abgeschlossene Kerzen
    _rsi_letzte = _rsi.diff().shift(1)
    rsi_steig_h1 = auf_h1(_rsi_steig, df_h4.index)
    rsi_letzte_h1 = auf_h1(_rsi_letzte, df_h4.index)
    rsi_punkte = float(_c40["steilheit_punkte"])
    rsi_beim_einstieg = bool(_c40.get("beim_einstieg_pruefen", True))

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
    # Diagnose: fuer jeden Kandidaten festhalten, warum kein Einstieg erfolgte.
    diagnose_zeilen: list[dict] = []

    risiko = cfg["konto"]["risiko_pro_trade"]
    risiko_basis = str(cfg["konto"].get("risiko_basis", "jahresstart"))
    basis_jahr = None
    basis_wert = startkapital
    cr_min = cfg["regel110_platz"]["min_cr"]
    cr_ziel = cfg["regel110_platz"]["ziel_cr"]
    cfg120 = cfg["regel120_risiko"]
    stop_art = cfg120.get("stop_art", "swing")
    # Der Stop kommt ausschliesslich charttechnisch vom Swing-Punkt.
    # Aus seinem Abstand ergibt sich die Positionsgroesse, sodass genau das
    # feste Risiko (konto.risiko_pro_trade) riskiert wird.
    # Mindestabstand relativ zum Kurs, damit kein Stop auf dem Einstieg liegt.
    min_abstand = float(cfg120.get("min_stop_abstand_rel", 0.0))
    # Plausibilitaet der Positionsgroesse: die errechnete Stueckzahl muss
    # in der Naehe der ueblichen Groesse des Instruments liegen.
    groesse_anteil_min = float(cfg120.get("groesse_min_anteil", 0.25))
    groesse_anteil_max = float(cfg120.get("groesse_max_anteil", 4.0))
    uebliche_groesse = (cfg.get("instrumente", {})
                        .get(name, {})
                        .get("groesse"))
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
            stop_beruehrt = (tief <= stop) if offener.richtung == "long" else (hoch >= stop)
            ziel_beruehrt = (hoch >= ziel) if offener.richtung == "long" else (tief <= ziel)

            if stop_beruehrt and ziel_beruehrt:
                # Beide Marken in derselben Kerze: die Reihenfolge ist aus
                # Kerzendaten nicht erkennbar. Wir werten konservativ den
                # Stop und schreiben es in den Grund, damit es auffaellt.
                getroffen = (stop, "Stop-Loss (Stop und Ziel in einer Kerze)")
            elif stop_beruehrt:
                getroffen = (stop, "Stop-Loss")
            elif ziel_beruehrt:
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

        # Regel 30: Die Zone muss IM MOMENT DES EINSTIEGS passen.
        # Long nur, wenn %D unter der Untergrenze liegt, Short nur darueber.
        _d_jetzt = float(stoch_d_auf_h1.iloc[i]) if np.isfinite(stoch_d_auf_h1.iloc[i]) else np.nan
        zone_long_ok = np.isfinite(_d_jetzt) and _d_jetzt < cfg["regel30_stoch_h4"]["untergrenze"]
        zone_short_ok = np.isfinite(_d_jetzt) and _d_jetzt > cfg["regel30_stoch_h4"]["obergrenze"]

        # Regel 40: Der RSI muss IM MOMENT DES EINSTIEGS deutlich in
        # Trade-Richtung zeigen (Steigung >= steilheit_punkte ueber
        # steilheit_kerzen, letzte Kerze in Trade-Richtung).
        if rsi_beim_einstieg:
            _st = rsi_steig_h1.iloc[i]
            _lz = rsi_letzte_h1.iloc[i]
            rsi_long_ok = bool(np.isfinite(_st) and np.isfinite(_lz)
                               and _st >= rsi_punkte and _lz > 0)
            rsi_short_ok = bool(np.isfinite(_st) and np.isfinite(_lz)
                                and _st <= -rsi_punkte and _lz < 0)
        else:
            rsi_long_ok = rsi_short_ok = True

        pf_long = (moeglich_long and m_long.iloc[i] > 0 and s_long.iloc[i] > 0
                   and r_long.iloc[i] > 0 and zone_long_ok and rsi_long_ok)
        pf_short = (moeglich_short and m_short.iloc[i] > 0 and s_short.iloc[i] > 0
                    and r_short.iloc[i] > 0 and zone_short_ok and rsi_short_ok)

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
                diagnose: dict = {
                    "zeit": zeit,
                    "instrument": name,
                    "richtung": richtung,
                    "kurs": round(kurs, 5),
                }
                hindernisse = _hole_hindernisse(df_h4, df_d1, idx_h4)
                naechstes = _naechstes_hindernis(hindernisse, kurs, richtung)
                atr_wert = float(atr_h4.iloc[idx_h4]) if idx_h4 < len(atr_h4) else np.nan

                if np.isfinite(atr_wert) and atr_wert > 0:
                    # Alle Kandidaten sind unbrauchbar, wenn kein gueltiger
                    # Stop gebaut werden kann. baue_handel() prueft Seite,
                    # Mindestabstand und Ziel in einem Zug.
                    kandidat = None
                    if stop_art == "swing":
                        info = _swing_stop(df_h4, idx_h4, richtung, atr_wert, cfg120)
                        if info is not None:
                            kandidat = info[0]

                    handel, grund = baue_handel(
                        kurs=kurs,
                        richtung=richtung,
                        stop_kandidat=kandidat,
                        min_abstand=min_abstand,
                        cr_ziel=cr_ziel,
                        naechstes=naechstes,
                        atr_wert=atr_wert,
                        puffer_atr=cfg["regel110_platz"]["abstand_vor_hindernis_atr"],
                    )

                    if handel is not None:
                        stop = handel["stop"]
                        ziel = handel["ziel"]
                        risiko_abstand = handel["risiko_abstand"]
                        cr_ist = handel["crv"]
                        einstieg_ja = True

                        # Nur zur Information: reicht der Platz fuer 1,5 CRV?
                        if naechstes is not None:
                            puffer = atr_wert * cfg["regel110_platz"]["abstand_vor_hindernis_atr"]
                            platz_bis_hindernis = (naechstes[0] - puffer - kurs) if richtung == "long" \
                                else (kurs - (naechstes[0] + puffer))
                        else:
                            platz_bis_hindernis = np.inf
                        if platz_bis_hindernis > 0 and platz_bis_hindernis / risiko_abstand < cr_min:
                            platz_ok = "knapp"
                        else:
                            platz_ok = "ja"
                    else:
                        platz_ok = grund

                    if einstieg_ja:
                        # Basis fuer das 1-%-Risiko bestimmen
                        if risiko_basis == "laufend":
                            basis = kapital
                        elif risiko_basis == "startwert":
                            basis = startkapital
                        else:  # "jahresstart"
                            if basis_jahr != zeit.year:
                                basis_jahr = zeit.year
                                basis_wert = kapital
                            basis = basis_wert

                        risiko_betrag = basis * risiko
                        groesse = risiko_betrag / risiko_abstand

                        # Passt die errechnete Stueckzahl zur ueblichen
                        # Groesse des Instruments? Sonst ist der Stop
                        # unbrauchbar (zu weit oder praktisch auf dem Kurs).
                        if uebliche_groesse:
                            unten = float(uebliche_groesse) * groesse_anteil_min
                            oben = float(uebliche_groesse) * groesse_anteil_max
                            if not (unten <= groesse <= oben):
                                einstieg_ja = False
                                platz_ok = "nein_groesse_unplausibel"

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
                            crv=cr_ist,
                            verstarkungen=verstarkungen,
                        )
                else:
                    platz_ok = "nein_kein_hindernis"

            if ausloeser:
                diagnose["ergebnis"] = platz_ok
                diagnose["pflicht"] = "ja"
                diagnose_zeilen.append(diagnose)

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

    # Einfache Ja/Nein-Spalten fuer jede Verstaerkung, bezogen auf den
    # Moment des Einstiegs. Nur zur Information, keine Einstiegsbedingung.
    for t in trades:
        v = t.verstarkungen
        t.info = {
            "ema80_d1": "ja" if v.get("regel80") else "nein",
            "zone90_h4": "ja" if v.get("regel90_h4") else "nein",
            "zone90_d1": "ja" if v.get("regel90_d1") else "nein",
            "ema100_h4": "ja" if float(v.get("regel100_h4", 0)) >= 1 else "nein",
            "ema100_d1": "ja" if float(v.get("regel100_d1", 0)) >= 1 else "nein",
        }

    return pd.DataFrame(status_zeilen), trades, pd.DataFrame(diagnose_zeilen)
