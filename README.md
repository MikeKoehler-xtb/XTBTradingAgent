# XTB Trading Agent

Backtest- und Signalwerkzeug für eine diskretionäre Forex-/CFD-Strategie.
Das Skript lädt Kursdaten von Yahoo Finance, berechnet alle Indikatoren
selbst, prüft die Regeln der Strategie Kerze für Kerze und schreibt eine
Statustabelle, eine Trade-Liste und einen Bericht.

> Wichtig: Das ist ein Analysewerkzeug. Es gibt keine Handelsempfehlung und
> führt keine Orders aus. Yahoo Finance liefert bei Stundenkerzen nur etwa
> 730 Tage Historie, für Forex und Futures teilweise weniger. Ergebnisse
> sind deshalb nur begrenzt aussagekräftig.

## Was das Skript macht

- **Zeitebenen:** Tageskerzen (D1) für den übergeordneten Trend, 4h für
  Ein- und Ausstieg, 1h für das Einstiegstiming. Die 4h- und Tageskerzen
  werden aus den 1h-Kerzen gebildet, mit Kerzengrenzen in deutscher Zeit
  (Europe/Berlin), wie in xStation.
- **Indikatoren:** EMA, SMA, MACD, RSI nach Wilder, Stochastik, ATR und
  Swing-Punkte. Alle selbst berechnet, ohne zusätzliche Indikator-Bibliothek.
- **Backtest ohne Blick in die Zukunft:** Eine Bedingung wirkt erst nach
  dem Schluss ihrer Kerze. Einstiege erfolgen zum Eröffnungskurs der
  folgenden 1h-Kerze.
- **Statustabelle:** Eine Zeile pro Kerze und Instrument, mit dem Status
  jeder einzelnen Bedingung. Damit ist erkennbar, welche Regel selten
  zutrifft und damit der Engpass ist.

## Die Strategie in Kurzform

**Richtung (Regel 10):** D1-Schlusskurs über dem EMA 200 heißt nur Long,
darunter nur Short.

**Einstieg im 4h, drei Pflichtbedingungen:**
- Regel 20: MACD-Histogramm dreht in Trendrichtung und läuft weiter.
- Regel 30: Stochastik 15/3/3, %K kreuzt %D über 70 (Short) bzw. unter 30
  (Long), %K bleibt auf dieser Seite.
- Regel 40: RSI 14 mit steilem Momentum-Wechsel in Trendrichtung.

**Auslöser im 1h (Regel 60):** Die MACD-Linien kreuzen sich in
Trendrichtung, oder sie stehen kurz davor.

**Platz (Regel 110):** Bis zum nächsten Hindernis – EMA, Swing-Punkt oder
Zone – muss mindestens der 1,5-fache Stop-Abstand frei sein, sonst entfällt
der Trade.

**Risiko (Regel 120):** Stop hinter dem Hindernis auf der Gegenseite, plus
halbes 4h-ATR. 1 % Risiko pro Trade. Ziel beim 2-fachen des Stop-Abstands.
Break-even ab der Hälfte des Wegs. Höchstens eine Position pro Instrument.

**Optionale Verstärkungen** (als Schalter, sie können nie einen Einstieg
verhindern):
- Regel 80: Im D1 liegt der Kurs höchstens 1 % über dem EMA 50 oder EMA 200.
- Regel 90: Umkämpfte Support-/Widerstandszonen im 4h und D1, getrennt
  ausgewertet.
- Regel 100: EMA 20/50/100 im 4h und D1 zeigen in Trade-Richtung, mit
  Abstufung nach Anzahl erfüllter Bedingungen.

## Hochladen auf GitHub

1. Auf github.com ein neues Repository namens `XTBTradingAgent` anlegen.
   Ein leeres Repository ohne README wählen.
2. Die Dateien aus diesem Projekt in das Repository hochladen. Entweder per
   Drag and Drop im Browser oder über die Kommandozeile:

   ```bash
   git init
   git add .
   git commit -m "Erster Stand"
   git branch -M main
   git remote add origin https://github.com/<dein-name>/XTBTradingAgent.git
   git push -u origin main
   ```

3. Reiter **Actions** öffnen und den Workflow **Backtest** freischalten,
   falls GitHub danach fragt.
4. Dort auf **Run workflow** klicken. Optional Tage und Instrumente angeben.
   Nach dem Lauf steht das Ergebnis als Download bereit, zusätzlich unter
   `ergebnisse/` im Repository.

Der Workflow läuft zusätzlich automatisch an Werktagen um 08:15 UTC.

## Lokal ausführen

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/run.py
```

Optionen:

```bash
python scripts/run.py --tage 400
python scripts/run.py --instrumente EURUSD GOLD
python scripts/run.py --config config.yaml
```

## Ergebnisse

| Datei | Inhalt |
|---|---|
| `status_<INSTRUMENT>.csv` | Statustabelle je Kerze mit jeder Bedingung |
| `trades.csv` | alle Trades mit Ein- und Ausstieg, Grund und Ergebnis |
| `kennzahlen.csv` | Trades, Trefferquote, Gewinnfaktor, Drawdown je Instrument |
| `regel_trefferquote.csv` | wie oft jede Bedingung zutrifft |
| `bericht.md` | Zusammenfassung zum Lesen |

## Aufbau

```
config.yaml                  alle Parameter der Strategie
requirements.txt             Abhängigkeiten
src/indicators.py            Indikatoren, selbst berechnet
src/daten.py                 Daten laden und Zeitebenen bilden
src/regeln.py                die Regel-Engine
src/engine.py                Backtest und Statustabelle
scripts/run.py               Einstiegspunkt
.github/workflows/backtest.yml   automatischer Lauf
test/test_lauf.py            Selbsttest ohne Netzzugang
```

## Grenzen, die bekannt sein sollten

- **Kurze Historie.** Bei 1h-Kerzen sind nur etwa zwei Jahre verfügbar.
  Für einen Backtest über mehrere Marktphasen ist das wenig.
- **Ersatzdaten.** Für XTB-CFDs auf Indizes und Rohstoffe gibt es bei Yahoo
  keine direkten Kurse. Es werden Futures oder Kassa-Indizes genutzt. Die
  Bewegungen sind ähnlich, die Kurse nicht identisch. Der DE40 nutzt den
  Kassa-Index `^GDAXI` mit kürzeren Handelszeiten, dort weichen die Kerzen
  am stärksten ab.
- **Kontraktwechsel.** Bei Futures entstehen beim Rollover kleine
  Kurssprünge, die wie Trends aussehen können.
- **Keine Kosten.** Spread, Kommission und Swap sind nicht eingerechnet.
- **Kein Volumen.** Bei Forex liefert Yahoo kein brauchbares Volumen,
  volumenbasierte Indikatoren sind deshalb nicht nutzbar.
- **Vier Pflichtbedingungen** können sehr wenige Signale ergeben. Die
  Statustabelle zeigt, welche Bedingung aussiebt. Gegebenenfalls die
  Gültigkeitsdauer (`max_kerzen_gueltig`) begrenzen.
