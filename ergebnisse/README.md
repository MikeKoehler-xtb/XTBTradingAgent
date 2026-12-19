# Ergebnisse

Dieser Ordner wird beim Lauf gefüllt. Er liegt im Repository, damit die
Ergebnisse im Reiter **Actions** als Download bereitstehen und zusätzlich
mitversioniert werden.

| Datei | Inhalt |
|---|---|
| `status_<INSTRUMENT>.csv` | Statustabelle je Kerze mit jeder Bedingung |
| `trades.csv` | alle Trades mit Ein- und Ausstieg, Grund und Ergebnis |
| `kennzahlen.csv` | Trades, Trefferquote, Gewinnfaktor, Drawdown je Instrument |
| `regel_trefferquote.csv` | wie oft jede Bedingung zutrifft |
| `bericht.md` | Zusammenfassung zum Lesen |

## Aufbau der Statustabelle

| Spalte | Bedeutung |
|---|---|
| `zeit` | Zeitstempel der Kerze in deutscher Zeit |
| `instrument` | Kürzel aus `config.yaml` |
| `kurs` | Eröffnungskurs dieser Kerze |
| `richtung_moeglich` | `long`, `short` oder `-` laut Regel 10 |
| `regel10_trend` | `1` aufwärts, `-1` abwärts |
| `regel20_macd` | MACD-Bedingung im 4h erfüllt |
| `regel30_stoch` | Stochastik-Bedingung im 4h erfüllt |
| `regel40_rsi` | RSI-Bedingung im 4h erfüllt |
| `regel60_ausloeser` | H1-Auslöser hat einen Einstieg ausgelöst |
| `pflicht_erfuellt` | Regeln 20, 30 und 40 gleichzeitig erfüllt |
| `regel80_d1_ema` | Verstärkung durch D1-EMA |
| `regel90_zone_h4` | Verstärkung durch Zone im 4h |
| `regel90_zone_d1` | Verstärkung durch Zone im D1 |
| `regel100_ema_h4` | Anzahl erfüllter EMA-Bedingungen im 4h, 0 bis 3 |
| `regel100_ema_d1` | Anzahl erfüllter EMA-Bedingungen im D1, 0 bis 3 |
| `regel110_platz_ok` | `ja`, `nein` oder der Grund, warum kein Platz war |
| `einstieg` | `long`, `short` oder `-` |

## Wie du die Tabelle nutzt

Filtere in Excel auf `pflicht_erfuellt = 1`. Die Zahl der Treffer zeigt, wie
oft die H4-Bedingungen überhaupt zusammenkommen. Ist sie sehr klein, ist
eine der drei Regeln zu streng. Vergleiche dann die Einzelspalten:

- Greift `regel20_macd` fast nur dort, wo `regel30_stoch` ohnehin gilt, und
  umgekehrt, dann messen die beiden dasselbe. Eine davon kann weg.
- Ein hoher Wert bei `pflicht_erfuellt` und ein niedriger bei `einstieg`
  deutet darauf, dass Regel 110 zu streng ist oder der H1-Auslöser zu
  selten kommt. Die Spalte `regel110_platz_ok` zeigt, welcher der beiden
  Fälle vorliegt.

Bei acht Instrumenten und zwei Jahren entstehen grob 90.000 Zeilen. Das ist
in Excel problemlos zu filtern, aber unübersichtlich zum Durchsehen.
