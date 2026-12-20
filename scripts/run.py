"""
Einstiegspunkt.

Aufruf:
    python scripts/run.py                    # alles, Standardzeitraum
    python scripts/run.py --tage 400         # kuerzerer Zeitraum
    python scripts/run.py --instrumente EURUSD GOLD
    python scripts/run.py --nur-signale      # ohne Backtest-Auswertung

Ergebnisse landen in ./ergebnisse/
    status_<instrument>.csv    Statustabelle je Kerze
    trades.csv                 alle Trades des Backtests
    kennzahlen.csv             Auswertung je Instrument
    regel_trefferquote.csv     wie oft jede Bedingung greift
    bericht.md                 lesbarer Bericht
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

WURZEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WURZEL))

from src import VERSION, STAND, charts, daten, engine, regeln as rg  # noqa: E402


def lade_config(pfad: Path) -> dict:
    with open(pfad, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def kennzahlen(trades: list, startkapital: float, instrument: str = "") -> dict:
    """Berechnet die ueblichen Kennzahlen aus einer Trade-Liste."""
    if not trades:
        return {
            "instrument": instrument,
            "trades": 0, "trefferquote": 0.0, "gewinn_faktor": 0.0,
            "ergebnis": 0.0, "ergebnis_prozent": 0.0, "max_drawdown_prozent": 0.0,
            "avg_gewinn": 0.0, "avg_verlust": 0.0,
        }

    ergebnisse = np.array([t.ergebnis for t in trades], dtype=float)
    gewinne = ergebnisse[ergebnisse > 0]
    verluste = ergebnisse[ergebnisse < 0]

    kapital = startkapital
    kurve = [kapital]
    for e in ergebnisse:
        kapital += e
        kurve.append(kapital)
    kurve = np.array(kurve)
    spitze = np.maximum.accumulate(kurve)
    dd = (kurve - spitze) / spitze
    max_dd = float(abs(dd.min()) * 100.0) if len(dd) else 0.0

    summe_gewinn = float(gewinne.sum())
    summe_verlust = float(abs(verluste.sum()))

    return {
        "instrument": instrument,
        "trades": len(trades),
        "trefferquote": round(len(gewinne) / len(trades) * 100.0, 2),
        "gewinn_faktor": round(summe_gewinn / summe_verlust, 2) if summe_verlust else 0.0,
        "ergebnis": round(float(ergebnisse.sum()), 2),
        "ergebnis_prozent": round(float(ergebnisse.sum()) / startkapital * 100.0, 2),
        "max_drawdown_prozent": round(max_dd, 2),
        "avg_gewinn": round(float(gewinne.mean()), 2) if len(gewinne) else 0.0,
        "avg_verlust": round(float(verluste.mean()), 2) if len(verluste) else 0.0,
    }


def regel_trefferquoten(status: pd.DataFrame) -> pd.DataFrame:
    """Wie oft trifft jede Bedingung zu, einzeln und gemeinsam."""
    grundlage = status[status["richtung_moeglich"] != "-"]
    if grundlage.empty:
        return pd.DataFrame()

    zeilen = []
    for spalte in [
        "regel20_macd", "regel30_stoch", "regel40_rsi",
        "regel80_d1_ema", "regel90_zone_h4", "regel90_zone_d1",
    ]:
        zeilen.append({
            "bedingung": spalte,
            "kerzen_mit_richtung": len(grundlage),
            "treffer": int(grundlage[spalte].sum()),
            "anteil_prozent": round(grundlage[spalte].mean() * 100.0, 2),
        })

    zeilen.append({
        "bedingung": "alle_pflicht_20_30_40",
        "kerzen_mit_richtung": len(grundlage),
        "treffer": int(
            (
                (grundlage["regel20_macd"] > 0)
                & (grundlage["regel30_stoch"] > 0)
                & (grundlage["regel40_rsi"] > 0)
            ).sum()
        ),
        "anteil_prozent": round(
            (
                (grundlage["regel20_macd"] > 0)
                & (grundlage["regel30_stoch"] > 0)
                & (grundlage["regel40_rsi"] > 0)
            ).mean() * 100.0,
            2,
        ),
    })
    return pd.DataFrame(zeilen)


def _als_tabelle(df: pd.DataFrame) -> str:
    """Markdown-Tabelle, mit Klartext-Fallback.

    pandas braucht fuer to_markdown die Zusatzbibliothek tabulate. Fehlt
    sie, wird die Tabelle als fester Textblock geschrieben, damit der
    Bericht trotzdem entsteht.
    """
    if df is None or df.empty:
        return ""
    try:
        return df.to_markdown(index=False)
    except Exception:
        return df.to_string(index=False) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="XTB Trading Agent - Backtest")
    ap.add_argument("--config", default=str(WURZEL / "config.yaml"))
    ap.add_argument("--tage", type=int, default=None, help="Historie in Tagen")
    ap.add_argument("--instrumente", nargs="*", default=None)
    ap.add_argument("--nur-signale", action="store_true")
    ap.add_argument("--daten-aktualisieren", action="store_true",
                    help="Kurse neu von Yahoo holen und die Dateien ueberschreiben")
    args = ap.parse_args()

    print("=" * 66)
    print(f"XTB Trading Agent  Version {VERSION}  (Stand {STAND})")
    print(f"Skript: {Path(__file__).resolve()}")
    print("=" * 66)
    print()

    cfg = lade_config(Path(args.config))
    startkapital = float(cfg["konto"]["startkapital"])
    yahoo_max = 730
    wunsch = args.tage or int(cfg["zeitraum"].get("max_tage", 720))
    tage = min(int(wunsch), yahoo_max)

    instrumente = cfg["instrumente"]
    if args.instrumente:
        instrumente = {k: v for k, v in instrumente.items() if k in args.instrumente}
        if not instrumente:
            print("Keine passenden Instrumente gefunden.")
            return 2

    ausgabe = WURZEL / cfg["ergebnis_ordner"]
    ausgabe.mkdir(parents=True, exist_ok=True)
    daten_cfg = cfg.get("daten", {})
    cache = WURZEL / str(daten_cfg.get("ordner", "daten"))
    # Schalter: Kommandozeile gewinnt, sonst die Konfiguration. Standard aus.
    aktualisieren = bool(args.daten_aktualisieren) or bool(daten_cfg.get("aktualisieren", False))

    aktiv = []
    for name, block in cfg.items():
        if isinstance(block, dict) and block.get("aktiv") is not None:
            aktiv.append(f"{name}={'an' if block['aktiv'] else 'aus'}")
    print("Regeln:      " + ", ".join(aktiv))
    print("Risiko:      1 % vom Depot, Basis " + str(cfg["konto"].get("risiko_basis")))
    _r120 = cfg["regel120_risiko"]
    print("Stop:        charttechnisch am Swing-Punkt, "
          f"Mindestabstand {_r120.get('min_stop_abstand_rel')} vom Kurs")
    print()
    print("Kursdaten:   " + ("NEU LADEN von Yahoo" if aktualisieren
                              else f"aus {cache.name}/ (fehlende werden nachgeladen)"))
    print()
    print(f"Lade {len(instrumente)} Instrumente, {tage} Tage Historie ...")
    alle_status = []
    alle_trades: list = []
    alle_diagnosen: list = []
    alle_ebenen: dict = {}
    alle_zonen = {}

    for name, meta in instrumente.items():
        try:
            df_h1, ticker_verwendet, hinweis = daten.lade_mit_rueckfall(
                meta, tage, cache, aktualisieren
            )
            if hinweis:
                print(f"  {name}: HINWEIS {hinweis}")
            if aktualisieren:
                print(f"  {name}: Daten neu geladen und gespeichert")
        except Exception as fehler:
            print(f"  {name}: Laden fehlgeschlagen ({fehler}) - wird uebersprungen.")
            continue

        if df_h1.empty:
            print(f"  {name}: keine Daten - wird uebersprungen.")
            continue

        ebenen = daten.baue_zeitebenen(df_h1)
        zonen_h4 = rg.regel90_zonen(ebenen["4h"], cfg["regel90_zonen"])
        zonen_d1 = rg.regel90_zonen(ebenen["1d"], cfg["regel90_zonen"])
        alle_zonen[name] = {"h4": zonen_h4, "d1": zonen_d1}
        alle_ebenen[name] = ebenen

        print(
            f"  {name}: {len(ebenen['1h'])} H1-Kerzen "
            f"({ticker_verwendet}), "
            f"{len(zonen_h4)} Zonen H4, {len(zonen_d1)} Zonen D1"
        )

        status, trades, diagnose = engine.backtest_instrument(
            name, ebenen, cfg, startkapital, zonen_h4, zonen_d1
        )
        if not diagnose.empty:
            diagnose.insert(0, "version", VERSION)
            diagnose.to_csv(ausgabe / f"diagnose_{name}.csv", index=False)
            alle_diagnosen.append(diagnose)
        status.insert(0, "version", VERSION)
        status.to_csv(ausgabe / f"status_{name}.csv", index=False)
        alle_status.append(status)
        alle_trades.extend(trades)

    if not alle_status:
        print("Keine Daten verarbeitet. Bitte Netzzugang und Ticker pruefen.")
        return 1

    gesamt_status = pd.concat(alle_status, ignore_index=True)

    # Trade-Liste
    if alle_trades:
        trade_zeilen = []
        for t in alle_trades:
            zeile = {
                "instrument": t.instrument,
                "richtung": t.richtung,
                "einstieg_zeit": t.einstieg_zeit,
                "einstieg": t.einstieg,
                "stop": t.stop,
                "ziel": t.ziel,
                "risiko_abstand": t.risiko_abstand,
                "crv": round(t.crv, 2),
                "groesse": round(t.groesse, 4),
                "ausstieg_zeit": t.ausstieg_zeit,
                "ausstieg": t.ausstieg,
                "grund": t.grund,
                "ergebnis": round(t.ergebnis, 2),
                "ergebnis_prozent": round(t.ergebnis_prozent, 2),
            }
            for k in ("regel80", "regel90_h4", "regel90_d1", "regel100_h4", "regel100_d1"):
                zeile[f"verst_{k}"] = t.verstarkungen.get(k, 0)
            # Einfache Ja/Nein-Angaben, nur zur Information
            for k, v in getattr(t, "info", {}).items():
                zeile[k] = v
            trade_zeilen.append(zeile)
        tdf = pd.DataFrame(trade_zeilen)
        tdf.insert(0, "version", VERSION)
        tdf.to_csv(ausgabe / "trades.csv", index=False)

    # Grafische Ausgabe
    cfg_charts = cfg.get("charts", {})
    if cfg_charts.get("aktiv", False) and alle_trades:
        chart_ordner = ausgabe / "charts"
        chart_ordner.mkdir(parents=True, exist_ok=True)
        auswahl = str(cfg_charts.get("auswahl", "alle"))
        grenze = int(cfg_charts.get("max_bilder", 40))
        fenster = int(cfg_charts.get("fenster_kerzen", 60))
        gezeichnet = 0

        for trade in sorted(alle_trades, key=lambda t: t.einstieg_zeit):
            if auswahl == "keine":
                break
            if auswahl == "verlierer" and trade.ergebnis >= 0:
                continue
            if gezeichnet >= grenze:
                print(f"  Chart-Grenze von {grenze} erreicht.")
                break
            gezeichnet += 1
            ziel_pfad = chart_ordner / (
                f"trade_{trade.instrument}_{gezeichnet:03d}.png"
            )
            try:
                if charts.trade_chart(
                    ziel_pfad, trade.instrument, alle_ebenen[trade.instrument]["4h"],
                    trade, fenster, cfg,
                ):
                    pass
            except Exception as fehler:
                print(f"  Chart fuer {trade.instrument} fehlgeschlagen: {fehler}")

        if cfg_charts.get("equity_kurve", True):
            for name in {t.instrument for t in alle_trades}:
                ziel_pfad = chart_ordner / f"equity_{name}.png"
                try:
                    charts.equity_chart(
                        ziel_pfad, name,
                        [t for t in alle_trades if t.instrument == name],
                        startkapital,
                    )
                except Exception as fehler:
                    print(f"  Equity-Kurve fuer {name} fehlgeschlagen: {fehler}")

        print(f"  {gezeichnet} Trade-Charts in {chart_ordner}")

    # Kennzahlen je Instrument und gesamt
    zeilen = []
    for name in {t.instrument for t in alle_trades}:
        zeilen.append(kennzahlen([t for t in alle_trades if t.instrument == name],
                                 startkapital, name))
    zeilen.append(kennzahlen(alle_trades, startkapital, "GESAMT"))
    kz = pd.DataFrame(zeilen)
    kz.insert(0, "version", VERSION)
    kz.to_csv(ausgabe / "kennzahlen.csv", index=False)

    # Diagnose: warum kein Einstieg erfolgte
    if alle_diagnosen:
        dg = pd.concat(alle_diagnosen, ignore_index=True)
        dg.to_csv(ausgabe / "diagnose_gesamt.csv", index=False)
        verteilung = (
            dg["ergebnis"].value_counts().rename_axis("grund").reset_index(name="anzahl")
        )
        verteilung["anteil_prozent"] = (
            verteilung["anzahl"] / len(dg) * 100.0
        ).round(2)
        print()
        print("Warum kein Einstieg erfolgte (Kandidaten mit Ausloeser):")
        print(verteilung.to_string(index=False))

    # Trefferquoten der Regeln
    tq = regel_trefferquoten(gesamt_status)
    if not tq.empty:
        tq.to_csv(ausgabe / "regel_trefferquote.csv", index=False)

    # Bericht
    with open(ausgabe / "bericht.md", "w", encoding="utf-8") as f:
        f.write("# Backtest-Bericht\n\n")
        f.write(f"Version: {VERSION} (Stand {STAND})\n\n")
        f.write(f"Startkapital: {startkapital:.2f}\n\n")
        f.write("## Kennzahlen\n\n")
        f.write(_als_tabelle(kz) if not kz.empty else "Keine Trades.\n")
        f.write("\n\n## Wie oft greift welche Regel\n\n")
        f.write(_als_tabelle(tq) if not tq.empty else "Keine Daten.\n")
        f.write("\n\n## Hinweis\n\n")
        f.write("Yahoo Finance liefert bei Stundenkerzen nur etwa 730 Tage. "
                "Die Aussagekraft ist damit begrenzt.\n")

    print(f"\nFertig. Ergebnisse in {ausgabe}")
    print(kz.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
