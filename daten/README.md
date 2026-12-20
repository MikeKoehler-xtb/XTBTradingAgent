# Kursdaten

Hier liegen die von Yahoo geladenen Stundenkerzen, je Instrument eine CSV.
Sie werden mitversioniert, damit der Backtest die Kurse nicht bei jedem
Lauf neu herunterladen muss.

- Fehlt eine Datei, wird sie beim naechsten Lauf automatisch geladen.
- Sind alle Dateien vorhanden, laufen die Laeufe aus diesem Ordner.
- Zum Auffrischen im Workflow den Haken **daten_aktualisieren** setzen
  oder lokal `python scripts/run.py --daten-aktualisieren` aufrufen.

Die Dateien sind reine Kursdaten: Zeitstempel in deutscher Zeit sowie
open, high, low, close.
