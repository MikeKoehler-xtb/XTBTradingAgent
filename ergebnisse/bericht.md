# Backtest-Bericht

Version: 0.8.1 (Stand 2025-05-01)

Startkapital: 2500.00

## Kennzahlen

| version   | instrument   |   trades |   trefferquote |   gewinn_faktor |   ergebnis |   ergebnis_prozent |   max_drawdown_prozent |   avg_gewinn |   avg_verlust |
|:----------|:-------------|---------:|---------------:|----------------:|-----------:|-------------------:|-----------------------:|-------------:|--------------:|
| 0.8.1     | EURUSD       |        1 |            0   |            0    |     -25    |              -1    |                      1 |         0    |           -25 |
| 0.8.1     | US500        |        1 |          100   |            0    |       2.31 |               0.09 |                      0 |         2.31 |             0 |
| 0.8.1     | DE40         |        2 |          100   |            0    |      28.85 |               1.15 |                      0 |        14.42 |             0 |
| 0.8.1     | US100        |        1 |          100   |            0    |       5.63 |               0.23 |                      0 |         5.63 |             0 |
| 0.8.1     | US30         |        1 |          100   |            0    |       2.99 |               0.12 |                      0 |         2.99 |             0 |
| 0.8.1     | OIL          |        1 |          100   |            0    |      14.01 |               0.56 |                      0 |        14.01 |             0 |
| 0.8.1     | GOLD         |        1 |          100   |            0    |       0.02 |               0    |                      0 |         0.02 |             0 |
| 0.8.1     | GESAMT       |        8 |           87.5 |            2.15 |      28.81 |               1.15 |                      1 |         7.69 |           -25 |

## Wie oft greift welche Regel

| bedingung             |   kerzen_mit_richtung |   treffer |   anteil_prozent |
|:----------------------|----------------------:|----------:|-----------------:|
| regel20_macd          |                103755 |     73165 |            70.52 |
| regel30_stoch         |                103755 |     25168 |            24.26 |
| regel40_rsi           |                103755 |     19044 |            18.35 |
| regel80_d1_ema        |                103755 |     21237 |            20.47 |
| regel90_zone_h4       |                103755 |     33165 |            31.96 |
| regel90_zone_d1       |                103755 |     10184 |             9.82 |
| alle_pflicht_20_30_40 |                103755 |      7998 |             7.71 |

## Hinweis

Yahoo Finance liefert bei Stundenkerzen nur etwa 730 Tage. Die Aussagekraft ist damit begrenzt.
