# Kursdaten

In diesem Ordner liegen die geholten Stundenkerzen, eine CSV je Instrument.
Der Inhalt stammt ausschliesslich aus dem letzten Lauf des Workflows
**Kursdaten holen**: Vor dem Abruf wird der Ordner geleert, danach werden
die aktuellen Daten hineingeschrieben.

- `EURUSD.csv`, `OIL.csv` und so weiter – die Kurse
- `uebersicht.csv` – eine Zeile je Instrument mit Zeitraum und Anzahl der Kerzen

Spalten der Kursdateien: `Datetime, open, high, low, close`, Zeitstempel in
deutscher Zeit.

Zum Auffrischen im Reiter **Actions** den Workflow **Kursdaten holen**
starten, per Knopfdruck oder automatisch werktags.
