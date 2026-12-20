"""
Selbsttest ohne Netzzugang.

Erzeugt kuenstliche Kursreihen und laesst die komplette Kette laufen:
Indikatoren -> Regeln -> Backtest -> Tabelle. So pruefen wir, dass nichts
abstuerzt und die Spalten stimmen, bevor echte Daten geladen werden.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import daten, engine, indicators as ind, regeln as rg


def kuenstliche_kurse(n=6000, start=1.10, seed=7):
    """Kurse mit klaren Schwingungen, damit Swing-Punkte entstehen.

    Reines Rauschen erzeugt kaum Swing-Punkte, dann kann der Swing-Stop
    nicht greifen. Deshalb eine ueberlagerte Welle mit deutlichen
    Hochs und Tiefs.
    """
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2024-01-01", periods=n, freq="1h", tz="Europe/Berlin")
    welle = np.sin(np.linspace(0, 40 * np.pi, n)) * 0.02
    trend = np.linspace(0, 0.05, n)
    schock = rng.normal(0, 0.0006, n)
    kurs = start + welle + trend + np.cumsum(schock) * 0.02
    hoch = kurs * (1 + np.abs(rng.normal(0, 0.0004, n)))
    tief = kurs * (1 - np.abs(rng.normal(0, 0.0004, n)))
    offen = np.concatenate([[start], kurs[:-1]])
    return pd.DataFrame(
        {"open": offen, "high": np.maximum(hoch, np.maximum(offen, kurs)),
         "low": np.minimum(tief, np.minimum(offen, kurs)), "close": kurs},
        index=idx,
    )


def main() -> int:
    cfg = {
        "konto": {"startkapital": 2500, "risiko_pro_trade": 0.01,
                  "max_positionen_pro_instrument": 1},
        "regel10_trend": {"ema_laenge": 200},
        "regel20_macd_h4": {"fast": 12, "slow": 26, "signal": 9, "min_balken_aufbau": 1},
        "regel30_stoch_h4": {"k_periode": 15, "k_glaettung": 3, "d_periode": 3,
                             "obergrenze": 70, "untergrenze": 30,
                             "beide_linien_in_zone": False},
        "regel40_rsi_h4": {"laenge": 14, "steilheit_punkte": 6, "steilheit_kerzen": 2},
        "regel60_ausloeser_h1": {"fast": 12, "slow": 26, "signal": 9,
                                 "kurz_davor_aktiv": True, "kurz_davor_kerzen": 2},
        "regel80_d1_ema_unterstuetzung": {"ema_laengen": [50, 200], "naehe_prozent": 1.0},
        "regel90_zonen": {"swing_links": 5, "swing_rechts": 5, "min_beruehrungen": 3,
                          "min_abstand_kerzen": 10, "zonenbreite_atr": 0.5,
                          "naehe_prozent": 1.0},
        "regel100_ema_ausrichtung": {"ema_laengen": [20, 50, 100], "steigungs_kerzen": 5,
                                    "teilweise_zaehlt": True},
        "regel110_platz": {"min_cr": 1.5, "ziel_cr": 2.0,
                           "abstand_vor_hindernis_atr": 0.25},
        "regel120_risiko": {
            "stop_art": "swing", "swing_links": 3, "swing_rechts": 3,
            "swing_suche_max_kerzen": 60, "stop_puffer_atr": 0.15,
            "stop_nachziehen": True, "stop_max_anteil": 1.0,
            "trailing_break_even": True, "break_even_ab_anteil": 0.5,
            "gegensignal_ausstieg": True,
        },
        "charts": {"aktiv": False},
    }

    df_h1 = kuenstliche_kurse()
    ebenen = daten.baue_zeitebenen(df_h1)
    print("Zeitebenen:", {k: len(v) for k, v in ebenen.items()})

    # Indikatoren pruefen
    r = ind.rsi(df_h1["close"], 14)
    assert r.dropna().between(0, 100).all(), "RSI ausserhalb 0..100"
    st = ind.stochastic(ebenen["4h"], 15, 3, 3)
    assert st["k"].dropna().between(0, 100).all(), "Stochastik ausserhalb 0..100"
    print("RSI/Stochastik geprueft")

    # Zonen
    z4 = rg.regel90_zonen(ebenen["4h"], cfg["regel90_zonen"])
    z1 = rg.regel90_zonen(ebenen["1d"], cfg["regel90_zonen"])
    print(f"Zonen H4: {len(z4)}, Zonen D1: {len(z1)}")
    if not z4.empty:
        print(z4.head(3).to_string())

    tabelle, trades, diagnose = engine.backtest_instrument(
        "TEST", ebenen, cfg, 2500.0, z4, z1
    )
    print("Diagnosezeilen:", len(diagnose))
    print("Statuszeilen:", len(tabelle))
    print("Spalten:", list(tabelle.columns))
    print("Trades:", len(trades))

    if trades:
        for t in trades[:5]:
            print(
                f"  {t.einstieg_zeit:%Y-%m-%d %H:%M} {t.richtung:5s} "
                f"E {t.einstieg:.5f} S {t.stop:.5f} Z {t.ziel:.5f} "
                f"Grund {t.grund} Ergebnis {t.ergebnis:.2f}"
            )
    # Pruefen, dass die Ergebnisspalte existiert
    assert "einstieg" in tabelle.columns
    assert tabelle["pflicht_erfuellt"].sum() >= 0

    # Verteilung der Ablehnungsgruende ausgeben
    if not diagnose.empty:
        print("\nAblehnungsgruende:")
        print(diagnose["ergebnis"].value_counts().to_string())

    # Charts pruefen, sofern Trades vorhanden sind
    from src import charts
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        ok = 0
        for i, t in enumerate(trades[:3]):
            if charts.trade_chart(Path(tmp) / f"c{i}.png", "TEST",
                                  ebenen["4h"], t, 60, cfg):
                ok += 1
        if trades:
            charts.equity_chart(Path(tmp) / "eq.png", "TEST", trades, 2500.0)
        print(f"Chart-Test: {ok} Trade-Charts erzeugt")

    print("OK")
    return 0




# ---------------------------------------------------------------------------
#  Gezielte Pruefung der Handelslogik (baue_handel)
# ---------------------------------------------------------------------------
def main_pruefung() -> int:
    from src.engine import baue_handel

    fehler = 0

    def pruefe(name, bedingung):
        nonlocal fehler
        if not bedingung:
            print(f"FEHLER: {name}")
            fehler += 1

    # Long: Stop muss UNTER dem Kurs liegen
    h, g = baue_handel(100.0, "long", 95.0, 0.5, 2.0, None, 1.0, 0.25)
    pruefe("long gueltiger Stop", h is not None)
    pruefe("long Stop unter Kurs", h and h["stop"] < 100.0)
    pruefe("long Ziel ueber Kurs", h and h["ziel"] > 100.0)
    pruefe("long CRV = 2", h and abs(h["crv"] - 2.0) < 1e-9)

    # Long: Stop ueber dem Kurs ist unbrauchbar -> Notfall-Stop unter dem Kurs
    h, g = baue_handel(100.0, "long", 105.0, 0.5, 2.0, None, 1.0, 0.25)
    pruefe("long Stop ueber Kurs wird abgelehnt", h and h["stop"] < 100.0)
    pruefe("long Notfall-Stop hat Mindestabstand", h and abs(100.0 - h["stop"]) >= 0.5)

    # Short: Stop muss UEBER dem Kurs liegen
    h, g = baue_handel(100.0, "short", 105.0, 0.5, 2.0, None, 1.0, 0.25)
    pruefe("short gueltiger Stop", h is not None)
    pruefe("short Stop ueber Kurs", h and h["stop"] > 100.0)
    pruefe("short Ziel unter Kurs", h and h["ziel"] < 100.0)

    # Short: Stop unter dem Kurs wird abgelehnt
    h, g = baue_handel(100.0, "short", 95.0, 0.5, 2.0, None, 1.0, 0.25)
    pruefe("short Stop unter Kurs wird abgelehnt", h and h["stop"] > 100.0)

    # Zu enger Stop -> Notfall, aber nie enger als der Mindestabstand
    h, g = baue_handel(100.0, "long", 99.999, 0.5, 2.0, None, 1.0, 0.25)
    pruefe("enger Stop wird ersetzt", h and h["risiko_abstand"] >= 0.5)

    # Stueckzahl: 25 EUR Risiko / Abstand darf nicht explodieren
    h, g = baue_handel(100.0, "long", 99.999, 0.5, 2.0, None, 1.0, 0.25)
    groesse = 25.0 / h["risiko_abstand"]
    pruefe("Stueckzahl bleibt begrenzt", groesse <= 50.0)

    # Ziel = 1,5-facher Stop-Abstand, unabhaengig vom Hindernis
    h, g = baue_handel(100.0, "long", 95.0, 0.5, 1.5, None, 1.0, 0.25)
    pruefe("long Ziel = 107,5", h and abs(h["ziel"] - 107.5) < 1e-9)
    pruefe("long CRV = 1,5", h and abs(h["crv"] - 1.5) < 1e-9)

    h, g = baue_handel(100.0, "short", 105.0, 0.5, 1.5, None, 1.0, 0.25)
    pruefe("short Ziel = 92,5", h and abs(h["ziel"] - 92.5) < 1e-9)
    pruefe("short CRV = 1,5", h and abs(h["crv"] - 1.5) < 1e-9)

    # Ein Hindernis darf das Ziel NICHT mehr kappen
    h, g = baue_handel(100.0, "long", 95.0, 0.5, 1.5, (101.0, "EMA"), 1.0, 0.25)
    pruefe("Hindernis kappt das Ziel nicht", h and abs(h["ziel"] - 107.5) < 1e-9)

    # Mindestabstand: kein Trade mit absurdem Stop
    h, g = baue_handel(100.0, "long", 99.999, 0.5, 1.5, None, 1.0, 0.25)
    pruefe("Stop hat Mindestabstand", h and h["risiko_abstand"] >= 0.5)
    pruefe("CRV bleibt 1,5", h and abs(h["crv"] - 1.5) < 1e-9)

    print(f"Pruefung Handelslogik: {'OK' if fehler == 0 else str(fehler) + ' Fehler'}")
    return fehler


if __name__ == "__main__":
    rc = main()
    rc += main_pruefung()
    raise SystemExit(rc)
