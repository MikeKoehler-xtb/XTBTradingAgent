# Backtest-Bericht

Version: 0.6.0 (Stand 2025-05-01)

Startkapital: 2500.00

## Kennzahlen

| version   | instrument   |   trades |   trefferquote |   gewinn_faktor |   ergebnis |   ergebnis_prozent |   max_drawdown_prozent |   avg_gewinn |   avg_verlust |
|:----------|:-------------|---------:|---------------:|----------------:|-----------:|-------------------:|-----------------------:|-------------:|--------------:|
| 0.6.0     | OIL          |        7 |          28.57 |            0.73 |     -28    |              -1.12 |                   4    |        37.5  |        -25.75 |
| 0.6.0     | US30         |       16 |          18.75 |            0.34 |    -208.75 |              -8.35 |                   8.35 |        35.25 |        -24.19 |
| 0.6.0     | EURUSD       |       17 |           5.88 |            0.12 |    -278.44 |             -11.14 |                  11.14 |        37.12 |        -24.27 |
| 0.6.0     | US100        |       14 |          42.86 |            1.28 |      48.92 |               1.96 |                   4.41 |        37.59 |        -25.23 |
| 0.6.0     | DE40         |        7 |          28.57 |            0.6  |     -50.75 |              -2.03 |                   4.88 |        37.5  |        -25.15 |
| 0.6.0     | GOLD         |       10 |          50    |            1.55 |      72.17 |               2.89 |                   3.94 |        40.79 |        -26.36 |
| 0.6.0     | SILVER       |        8 |          37.5  |            1.24 |      24.5  |               0.98 |                   2.91 |        41.67 |        -25.13 |
| 0.6.0     | US500        |       15 |          20    |            0.44 |    -136.99 |              -5.48 |                   7.35 |        36.37 |        -24.61 |
| 0.6.0     | GESAMT       |       94 |          26.6  |            0.63 |    -557.34 |             -22.29 |                  22.29 |        38.26 |        -24.82 |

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
