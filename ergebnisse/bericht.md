# Backtest-Bericht

Version: 0.5.0 (Stand 2025-05-01)

Startkapital: 2500.00

## Kennzahlen

| version   | instrument   |   trades |   trefferquote |   gewinn_faktor |   ergebnis |   ergebnis_prozent |   max_drawdown_prozent |   avg_gewinn |   avg_verlust |
|:----------|:-------------|---------:|---------------:|----------------:|-----------:|-------------------:|-----------------------:|-------------:|--------------:|
| 0.5.0     | GESAMT       |        0 |              0 |               0 |          0 |                  0 |                      0 |            0 |             0 |

## Wie oft greift welche Regel

| bedingung             |   kerzen_mit_richtung |   treffer |   anteil_prozent |
|:----------------------|----------------------:|----------:|-----------------:|
| regel20_macd          |                104358 |     50431 |            48.32 |
| regel30_stoch         |                104358 |     25253 |            24.2  |
| regel40_rsi           |                104358 |     19283 |            18.48 |
| regel80_d1_ema        |                104358 |     21253 |            20.37 |
| regel90_zone_h4       |                104358 |     33555 |            32.15 |
| regel90_zone_d1       |                104358 |     10579 |            10.14 |
| alle_pflicht_20_30_40 |                104358 |      8065 |             7.73 |

## Hinweis

Yahoo Finance liefert bei Stundenkerzen nur etwa 730 Tage. Die Aussagekraft ist damit begrenzt.
