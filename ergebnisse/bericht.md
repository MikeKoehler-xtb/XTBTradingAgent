# Backtest-Bericht

Version: 0.8.4 (Stand 2025-05-01)

Startkapital: 2500.00

## Kennzahlen

| version   | instrument   |   trades |   trefferquote |   gewinn_faktor |   ergebnis |   ergebnis_prozent |   max_drawdown_prozent |   avg_gewinn |   avg_verlust |
|:----------|:-------------|---------:|---------------:|----------------:|-----------:|-------------------:|-----------------------:|-------------:|--------------:|
| 0.8.4     | US30         |       10 |          40    |            1.49 |      50.19 |               2.01 |                   1    |        37.92 |        -25.38 |
| 0.8.4     | GOLD         |        2 |           0    |            0    |       0    |               0    |                   0    |         0    |          0    |
| 0.8.4     | US100        |        7 |          28.57 |            0.75 |     -25.56 |              -1.02 |                   3.97 |        37.59 |        -25.18 |
| 0.8.4     | US500        |        8 |          25    |            0.99 |      -0.44 |              -0.02 |                   1.99 |        37.78 |        -25.33 |
| 0.8.4     | DE40         |        4 |          25    |            0.74 |     -13.25 |              -0.53 |                   2    |        36.75 |        -25    |
| 0.8.4     | EURUSD       |        1 |         100    |            0    |      37.5  |               1.5  |                   0    |        37.5  |          0    |
| 0.8.4     | GESAMT       |       32 |          31.25 |            1.15 |      48.45 |               1.94 |                   3.91 |        37.67 |        -25.25 |

## Wie oft greift welche Regel

| bedingung             |   kerzen_mit_richtung |   treffer |   anteil_prozent |
|:----------------------|----------------------:|----------:|-----------------:|
| regel20_macd          |                104345 |     74156 |            71.07 |
| regel30_stoch         |                104345 |     24438 |            23.42 |
| regel40_rsi           |                104345 |     18859 |            18.07 |
| regel80_d1_ema        |                104345 |     23241 |            22.27 |
| regel90_zone_h4       |                104345 |     34476 |            33.04 |
| regel90_zone_d1       |                104345 |     11536 |            11.06 |
| alle_pflicht_20_30_40 |                104345 |      7498 |             7.19 |

## Hinweis

Yahoo Finance liefert bei Stundenkerzen nur etwa 730 Tage. Die Aussagekraft ist damit begrenzt.
