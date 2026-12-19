# Backtest-Bericht

Version: 0.6.3 (Stand 2025-05-01)

Startkapital: 2500.00

## Kennzahlen

| version   | instrument   |   trades |   trefferquote |   gewinn_faktor |   ergebnis |   ergebnis_prozent |   max_drawdown_prozent |   avg_gewinn |   avg_verlust |
|:----------|:-------------|---------:|---------------:|----------------:|-----------:|-------------------:|-----------------------:|-------------:|--------------:|
| 0.6.3     | OIL          |        6 |          33.33 |            0.97 |      -2.25 |              -0.09 |                   3    |        37.5  |        -25.75 |
| 0.6.3     | GOLD         |        5 |          80    |            5.92 |     126.69 |               5.07 |                   0.99 |        38.11 |        -25.75 |
| 0.6.3     | US30         |        6 |          33.33 |            0.75 |     -25    |              -1    |                   2.98 |        37.13 |        -24.81 |
| 0.6.3     | SILVER       |        2 |           0    |            0    |     -49.75 |              -1.99 |                   1.99 |         0    |        -24.87 |
| 0.6.3     | US500        |        4 |          25    |            0.49 |     -38.63 |              -1.55 |                   3    |        37.5  |        -25.38 |
| 0.6.3     | US100        |        9 |          44.44 |            1.2  |      24.94 |               1    |                   3.45 |        37.55 |        -25.05 |
| 0.6.3     | EURUSD       |        8 |          12.5  |            0.3  |     -87.12 |              -3.48 |                   3.97 |        37.5  |        -24.92 |
| 0.6.3     | DE40         |        5 |          20    |            0.38 |     -62.25 |              -2.49 |                   3.93 |        37.5  |        -24.94 |
| 0.6.3     | GESAMT       |       45 |          33.33 |            0.83 |    -113.37 |              -4.53 |                   7.31 |        37.63 |        -25.1  |

## Wie oft greift welche Regel

| bedingung             |   kerzen_mit_richtung |   treffer |   anteil_prozent |
|:----------------------|----------------------:|----------:|-----------------:|
| regel20_macd          |                104358 |     73578 |            70.51 |
| regel30_stoch         |                104358 |     25253 |            24.2  |
| regel40_rsi           |                104358 |     19283 |            18.48 |
| regel80_d1_ema        |                104358 |     21253 |            20.37 |
| regel90_zone_h4       |                104358 |     33555 |            32.15 |
| regel90_zone_d1       |                104358 |     10579 |            10.14 |
| alle_pflicht_20_30_40 |                104358 |      8089 |             7.75 |

## Hinweis

Yahoo Finance liefert bei Stundenkerzen nur etwa 730 Tage. Die Aussagekraft ist damit begrenzt.
