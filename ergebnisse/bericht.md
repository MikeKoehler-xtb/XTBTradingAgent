# Backtest-Bericht

Version: 0.6.5 (Stand 2025-05-01)

Startkapital: 2500.00

## Kennzahlen

| version   | instrument   |   trades |   trefferquote |   gewinn_faktor |   ergebnis |   ergebnis_prozent |   max_drawdown_prozent |   avg_gewinn |   avg_verlust |
|:----------|:-------------|---------:|---------------:|----------------:|-----------:|-------------------:|-----------------------:|-------------:|--------------:|
| 0.6.5     | OIL          |        1 |         100    |            0    |      37.5  |                1.5 |                   0    |         37.5 |          0    |
| 0.6.5     | GOLD         |        1 |         100    |            0    |      37.5  |                1.5 |                   0    |         37.5 |          0    |
| 0.6.5     | EURUSD       |        1 |           0    |            0    |     -25    |               -1   |                   1    |          0   |        -25    |
| 0.6.5     | US30         |        1 |           0    |            0    |     -25    |               -1   |                   1    |          0   |        -25    |
| 0.6.5     | US100        |        2 |          50    |            1.5  |      12.5  |                0.5 |                   1    |         37.5 |        -25    |
| 0.6.5     | DE40         |        3 |          33.33 |            0.75 |     -12.62 |               -0.5 |                   1.98 |         37.5 |        -25.06 |
| 0.6.5     | US500        |        1 |           0    |            0    |     -25    |               -1   |                   1    |          0   |        -25    |
| 0.6.5     | GESAMT       |       10 |          40    |            1    |      -0.12 |               -0   |                   2.44 |         37.5 |        -25.02 |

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
