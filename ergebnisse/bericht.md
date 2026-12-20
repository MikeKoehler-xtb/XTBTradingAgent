# Backtest-Bericht

Version: 0.8.0 (Stand 2025-05-01)

Startkapital: 2500.00

## Kennzahlen

| version   | instrument   |   trades |   trefferquote |   gewinn_faktor |   ergebnis |   ergebnis_prozent |   max_drawdown_prozent |   avg_gewinn |   avg_verlust |
|:----------|:-------------|---------:|---------------:|----------------:|-----------:|-------------------:|-----------------------:|-------------:|--------------:|
| 0.8.0     | EURUSD       |        1 |            0   |            0    |     -25    |              -1    |                      1 |         0    |           -25 |
| 0.8.0     | DE40         |        2 |          100   |            0    |      28.85 |               1.15 |                      0 |        14.42 |             0 |
| 0.8.0     | US100        |        1 |          100   |            0    |       5.63 |               0.23 |                      0 |         5.63 |             0 |
| 0.8.0     | US500        |        1 |          100   |            0    |       2.31 |               0.09 |                      0 |         2.31 |             0 |
| 0.8.0     | US30         |        1 |          100   |            0    |       3    |               0.12 |                      0 |         3    |             0 |
| 0.8.0     | GOLD         |        1 |          100   |            0    |       0.02 |               0    |                      0 |         0.02 |             0 |
| 0.8.0     | OIL          |        1 |          100   |            0    |      14.01 |               0.56 |                      0 |        14.01 |             0 |
| 0.8.0     | GESAMT       |        8 |           87.5 |            2.15 |      28.82 |               1.15 |                      1 |         7.69 |           -25 |

## Wie oft greift welche Regel

| bedingung             |   kerzen_mit_richtung |   treffer |   anteil_prozent |
|:----------------------|----------------------:|----------:|-----------------:|
| regel20_macd          |                104220 |     73565 |            70.59 |
| regel30_stoch         |                104220 |     25274 |            24.25 |
| regel40_rsi           |                104220 |     19161 |            18.39 |
| regel80_d1_ema        |                104220 |     21429 |            20.56 |
| regel90_zone_h4       |                104220 |     33559 |            32.2  |
| regel90_zone_d1       |                104220 |     10333 |             9.91 |
| alle_pflicht_20_30_40 |                104220 |      8046 |             7.72 |

## Hinweis

Yahoo Finance liefert bei Stundenkerzen nur etwa 730 Tage. Die Aussagekraft ist damit begrenzt.
