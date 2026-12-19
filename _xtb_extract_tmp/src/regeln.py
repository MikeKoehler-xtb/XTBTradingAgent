"""
Die Regel-Engine.

Jede Regel liefert eine Series mit 0/1, die auf dem Index der jeweiligen
Zeitebene liegt. 1 heisst "Bedingung erfuellt".

Backtest-Sicherheit (kein Blick in die Zukunft):
    Jede Bedingung wird innerhalb ihrer Zeitebene verzoegert, bevor sie
    verwendet wird. MACD/RSI/Stochastik werden aus `close` der
    abgeschlossenen Kerze berechnet, und bevor zwei Zeitebenen
    kombiniert werden, wird die hoehere Ebene per `asof` auf die
    niedrigere gelegt. Dadurch ist eine 4h-Kerze erst ab dem Zeitpunkt
    sichtbar, an dem sie abgeschlossen ist.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import indicators as ind


# ---------------------------------------------------------------------------
#  Hilfsfunktionen
# ---------------------------------------------------------------------------
def _verzoegere(series: pd.Series, kerzen: int = 1) -> pd.Series:
    return series.shift(kerzen)


def _auf_ziel_bringen(
    quell_series: pd.Series,
    quell_index: pd.DatetimeIndex,
    ziel_index: pd.DatetimeIndex,
) -> pd.Series:
    """Uebertraegt eine Bedingung von der hoeheren auf die niedrigere Zeitebene.

    Verwendet `asof`: Zu jedem Zeitpunkt gilt der zuletzt verfuegbare Wert.
    Da die hoehere Ebene bereits verzoegert wird, kann kein zukuenftiger
    Wert durchsickern.
    """
    s = pd.Series(quell_series.to_numpy(), index=quell_index).sort_index()
    ziel = pd.DatetimeIndex(ziel_index)
    positionen = s.index.searchsorted(ziel, side="right") - 1
    werte = np.where(positionen >= 0, s.to_numpy()[np.clip(positionen, 0, None)], np.nan)
    uebernommen = pd.Series(werte, index=ziel)
    return uebernommen.fillna(0.0)


def _dauerhaft_gueltig(serie: pd.Series, richtung_serie: pd.Series) -> pd.Series:
    """Bildet "gueltig bis sie dreht" ab.

    `serie` ist die Momentaufnahme (1 = Signal in dieser Kerze).
    `richtung_serie` ist 1, solange die Bedingung in Trade-Richtung laeuft,
    -1 wenn sie dagegen laeuft.

    Ergebnis: 1 ab dem Signal, solange die Richtung passt, danach 0.
    """
    zustand = np.zeros(len(serie), dtype=float)
    aktiv = False
    werte = serie.to_numpy()
    richtung = richtung_serie.to_numpy()
    for i in range(len(werte)):
        if werte[i] == 1:
            aktiv = True
        elif richtung[i] == -1:
            aktiv = False
        if aktiv:
            zustand[i] = 1.0
    return pd.Series(zustand, index=serie.index)


# ---------------------------------------------------------------------------
#  Regel 10 - D1-Trend
# ---------------------------------------------------------------------------
def regel10_trend(df_d1: pd.DataFrame, cfg: dict) -> pd.Series:
    """1 = Aufwaertstrend, -1 = Abwaertstrend, 0 = noch nicht berechenbar."""
    ema_wert = ind.ema(df_d1["close"], cfg["ema_laenge"])
    trend = pd.Series(0.0, index=df_d1.index)
    trend[df_d1["close"] > ema_wert] = 1.0
    trend[df_d1["close"] < ema_wert] = -1.0
    trend[ema_wert.isna()] = 0.0
    # Erst nach Abschluss der D1-Kerze verwertbar.
    return _verzoegere(trend, 1)


# ---------------------------------------------------------------------------
#  Regel 20 - MACD-Histogramm dreht im H4
# ---------------------------------------------------------------------------
def regel20_macd(df_h4: pd.DataFrame, cfg: dict) -> tuple[pd.Series, pd.Series]:
    """Rueckgabe: (signal_moment, gueltig).

    signal_moment: 1 in der Kerze, in der der Wechsel passiert
                   (+1 = Aufbau beginnt / long, -1 = Abbau beginnt / short)
    gueltig:       Bedingung mit "gueltig bis sie dreht"
    """
    m = ind.macd(df_h4["close"], cfg["fast"], cfg["slow"], cfg["signal"])["hist"]
    auf = m.diff() > 0          # Balken waechst
    ab = m.diff() < 0           # Balken schrumpft
    verzoegerung = int(cfg.get("min_balken_aufbau", 1))

    # Wechsel aufwaerts: vorher mindestens `verzoegerung` Kerzen abwaerts, jetzt auf.
    wechsel_auf = auf & (~auf.shift(1).fillna(False))
    wechsel_ab = ab & (~ab.shift(1).fillna(False))

    if verzoegerung > 1:
        # Vor dem Wechsel muss es mindestens `verzoegerung` Gegenbewegungen geben.
        vorher_ab = ~auf
        vorher_auf = ~ab
        wechsel_auf = wechsel_auf & (vorher_ab.shift(1).rolling(verzoegerung).sum() == verzoegerung)
        wechsel_ab = wechsel_ab & (vorher_auf.shift(1).rolling(verzoegerung).sum() == verzoegerung)

    moment_long = _dauerhaft_gueltig(
        _verzoegere(wechsel_auf.astype(float), 1),
        _verzoegere(auf.astype(float) * 2 - 1, 1),
    )
    moment_short = _dauerhaft_gueltig(
        _verzoegere(wechsel_ab.astype(float), 1),
        _verzoegere(ab.astype(float) * 2 - 1, 1),
    )
    return moment_long, moment_short


# ---------------------------------------------------------------------------
#  Regel 30 - Stochastik kreuzt in Trendrichtung
# ---------------------------------------------------------------------------
def regel30_stochastik(df_h4: pd.DataFrame, cfg: dict) -> tuple[pd.Series, pd.Series]:
    st = ind.stochastic(df_h4, cfg["k_periode"], cfg["k_glaettung"], cfg["d_periode"])
    k, d = st["k"], st["d"]

    if cfg.get("beide_linien_in_zone", False):
        long_zone = (k < cfg["untergrenze"]) & (d < cfg["untergrenze"])
        short_zone = (k > cfg["obergrenze"]) & (d > cfg["obergrenze"])
    else:
        # %D ist massgeblich (Vorgabe aus der Abstimmung).
        long_zone = d < cfg["untergrenze"]
        short_zone = d > cfg["obergrenze"]

    kreuz_auf = (k > d) & (k.shift(1) <= d.shift(1))
    kreuz_ab = (k < d) & (k.shift(1) >= d.shift(1))

    long_signal = kreuz_auf & long_zone
    short_signal = kreuz_ab & short_zone

    # Richtung: +1 solange %K auf der Long-Seite von %D bleibt, sonst -1.
    long_seite = np.where(k > d, 1.0, -1.0)
    short_seite = np.where(k < d, 1.0, -1.0)

    gueltig_long = _dauerhaft_gueltig(
        _verzoegere(long_signal.astype(float), 1),
        _verzoegere(pd.Series(long_seite, index=k.index), 1),
    )
    gueltig_short = _dauerhaft_gueltig(
        _verzoegere(short_signal.astype(float), 1),
        _verzoegere(pd.Series(short_seite, index=k.index), 1),
    )
    return gueltig_long, gueltig_short


# ---------------------------------------------------------------------------
#  Regel 40 - RSI-Momentum-Wechsel im H4
# ---------------------------------------------------------------------------
def regel40_rsi(df_h4: pd.DataFrame, cfg: dict) -> tuple[pd.Series, pd.Series]:
    r = ind.rsi(df_h4["close"], cfg["laenge"])
    kerzen = int(cfg["steilheit_kerzen"])
    punkte = float(cfg["steilheit_punkte"])

    diff = r.diff()
    abwaerts = diff < 0
    aufwaerts = diff > 0

    # Steiler Abwaertsschwung: mindestens `punkte` Rueckgang in hoechstens
    # `kerzen` Kerzen, gemessen vom letzten RSI-Hoch.
    rsi_hoch = r.rolling(kerzen + 1).max().shift(1)
    rsi_tief = r.rolling(kerzen + 1).min().shift(1)
    wechsel_short = (rsi_hoch - r <= -punkte) & abwaerts
    wechsel_long = (r - rsi_tief >= punkte) & aufwaerts

    gueltig_long = _dauerhaft_gueltig(
        _verzoegere(wechsel_long.astype(float), 1),
        _verzoegere(aufwaerts.astype(float) * 2 - 1, 1),
    )
    gueltig_short = _dauerhaft_gueltig(
        _verzoegere(wechsel_short.astype(float), 1),
        _verzoegere(abwaerts.astype(float) * 2 - 1, 1),
    )
    return gueltig_long, gueltig_short


# ---------------------------------------------------------------------------
#  Regel 60 - H1-Ausloeser (Nulllinienkreuzung oder kurz davor)
# ---------------------------------------------------------------------------
def regel60_ausloeser(df_h1: pd.DataFrame, cfg: dict) -> tuple[pd.Series, pd.Series]:
    hist = ind.macd(df_h1["close"], cfg["fast"], cfg["slow"], cfg["signal"])["hist"]

    kreuz_long = (hist > 0) & (hist.shift(1) <= 0)
    kreuz_short = (hist < 0) & (hist.shift(1) >= 0)

    if cfg.get("kurz_davor_aktiv", False):
        kerzen = int(cfg["kurz_davor_kerzen"])
        # Histogramm liegt noch auf der falschen Seite, schrumpft aber
        # seit mindestens `kerzen` Kerzen in Richtung null.
        naehert_sich_null = hist.abs() < hist.shift(1).abs()
        schrumpft_long = (hist < 0) & naehert_sich_null.rolling(kerzen).sum().eq(kerzen)  # Short-Trigger wird zu Long
        schrumpft_short = (hist > 0) & naehert_sich_null.rolling(kerzen).sum().eq(kerzen)
        kreuz_long = kreuz_long | schrumpft_long
        kreuz_short = kreuz_short | schrumpft_short

    # Nur die Kerze selbst zaehlt; die Verzoegerung passiert in der Engine.
    return kreuz_long.astype(float), kreuz_short.astype(float)


# ---------------------------------------------------------------------------
#  Regel 80 - D1-Unterstuetzung durch EMA 50 / 200
# ---------------------------------------------------------------------------
def regel80_d1_emas(df_d1: pd.DataFrame, cfg: dict) -> tuple[pd.Series, pd.Series]:
    close = df_d1["close"]
    naehe = float(cfg["naehe_prozent"]) / 100.0
    emas = {l: ind.ema(close, l) for l in cfg["ema_laengen"]}

    long_ok = pd.Series(0.0, index=df_d1.index)
    short_ok = pd.Series(0.0, index=df_d1.index)
    for l, e in emas.items():
        abstand = (close - e).abs() / e
        long_ok = long_ok.where(long_ok > 0, ((close > e) & (abstand <= naehe)).astype(float))
        short_ok = short_ok.where(short_ok > 0, ((close < e) & (abstand <= naehe)).astype(float))
    return _verzoegere(long_ok, 1), _verzoegere(short_ok, 1)


# ---------------------------------------------------------------------------
#  Regel 100 - EMA-Ausrichtung in H4 und/oder D1
# ---------------------------------------------------------------------------
def regel100_ema_richtung(df: pd.DataFrame, cfg: dict) -> dict[str, pd.Series]:
    """Rueckgabe: {"long": Series mit Grad 0..3, "short": Series mit Grad 0..3}"""
    close = df["close"]
    laengen = cfg["ema_laengen"]
    k = int(cfg["steigungs_kerzen"])
    e = {l: ind.ema(close, l) for l in laengen}
    laengen_sortiert = sorted(laengen)

    steigend = {l: (e[l] - e[l].shift(k)) > 0 for l in laengen}
    fallend = {l: (e[l] - e[l].shift(k)) < 0 for l in laengen}

    grad_long = pd.Series(0.0, index=df.index)
    grad_short = pd.Series(0.0, index=df.index)

    # Kurs auf der richtigen Seite des kuerzesten EMA
    kurz = laengen_sortiert[0]
    grad_long += ((close > e[kurz]) & steigend[kurz]).astype(float)
    grad_short += ((close < e[kurz]) & fallend[kurz]).astype(float)

    # Staffelung: laengere EMAs in gleicher Reihenfolge
    for a, b in zip(laengen_sortiert, laengen_sortiert[1:]):
        grad_long += ((e[a] > e[b]) & steigend[a] & steigend[b]).astype(float)
        grad_short += ((e[a] < e[b]) & fallend[a] & fallend[b]).astype(float)

    return {"long": _verzoegere(grad_long, 1), "short": _verzoegere(grad_short, 1)}


# ---------------------------------------------------------------------------
#  Regel 90 - Support-/Widerstandszonen
# ---------------------------------------------------------------------------
def regel90_zonen(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Findet umkaempfte Zonen.

    Rueckgabe: DataFrame mit art, mitte, oben, unten, beruehrungen, zeit
    (Zeitpunkt, ab dem die Zone gueltig ist).
    """
    swings = ind.swing_points(df, cfg["swing_links"], cfg["swing_rechts"])
    if swings.empty:
        return pd.DataFrame(columns=["art", "mitte", "oben", "unten", "beruehrungen", "gueltig_ab"])

    a = ind.atr(df, 14) * float(cfg["zonenbreite_atr"])
    atr_map = a.to_dict()

    zonen = []
    for art in ("hoch", "tief"):
        teil = swings[swings["art"] == art].reset_index(drop=True)
        preise = teil["preis"].to_numpy()
        zeiten = teil["zeit"].to_numpy()
        bestaetigt = teil["bestaetigt_ab"].to_numpy()
        verbraucht = np.zeros(len(preise), dtype=bool)

        for i in range(len(preise)):
            if verbraucht[i]:
                continue
            breite = atr_map.get(pd.Timestamp(zeiten[i]), np.nan)
            if not np.isfinite(breite) or breite <= 0:
                continue

            treffer = [i]
            letzte_zeit = pd.Timestamp(zeiten[i])
            for j in range(i + 1, len(preise)):
                if verbraucht[j]:
                    continue
                if abs(preise[j] - preise[i]) <= breite:
                    abstand = (pd.Timestamp(zeiten[j]) - letzte_zeit).days
                    if abstand * 6 >= int(cfg["min_abstand_kerzen"]):
                        treffer.append(j)
                        letzte_zeit = pd.Timestamp(zeiten[j])

            if len(treffer) >= int(cfg["min_beruehrungen"]):
                for t in treffer:
                    verbraucht[t] = True
                mitte = float(np.mean(preise[treffer]))
                zonen.append(
                    {
                        "art": "widerstand" if art == "hoch" else "unterstuetzung",
                        "mitte": mitte,
                        "oben": mitte + breite,
                        "unten": mitte - breite,
                        "beruehrungen": len(treffer),
                        # Gueltig erst, wenn die letzte Beruehrung bestaetigt ist.
                        "gueltig_ab": pd.Timestamp(bestaetigt[treffer[-1]]),
                    }
                )

    if not zonen:
        return pd.DataFrame(columns=["art", "mitte", "oben", "unten", "beruehrungen", "gueltig_ab"])
    return pd.DataFrame(zonen).sort_values("gueltig_ab").reset_index(drop=True)


def regel90_treffer(
    zones: pd.DataFrame,
    zeit: pd.Timestamp,
    kurs: float,
    richtung: str,
    naehe_prozent: float,
) -> list[dict]:
    """Prueft, ob eine Zone zum Zeitpunkt `zeit` als Verstaerkung wirkt.

    Long  -> Unterstuetzung unter dem Kurs
    Short -> Widerstand ueber dem Kurs
    """
    treffer = []
    if zones is None or zones.empty:
        return treffer
    naehe = naehe_prozent / 100.0

    sichtbar = zones[zones["gueltig_ab"] <= zeit]
    for _, z in sichtbar.iterrows():
        grenze = z["oben"] if richtung == "long" else z["unten"]
        abstand = abs(kurs - grenze) / kurs
        if abstand > naehe:
            continue
        if richtung == "long" and z["mitte"] < kurs:
            treffer.append(z.to_dict())
        elif richtung == "short" and z["mitte"] > kurs:
            treffer.append(z.to_dict())
    return treffer
