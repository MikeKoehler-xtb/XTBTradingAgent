# Backtest-Bericht

Version: 0.8.5 (Stand 2025-05-01)

Startkapital: 2500.00

## Kennzahlen

| version   | instrument   |   trades |   trefferquote |   gewinn_faktor |   ergebnis |   ergebnis_prozent |   max_drawdown_prozent |   avg_gewinn |   avg_verlust |
|:----------|:-------------|---------:|---------------:|----------------:|-----------:|-------------------:|-----------------------:|-------------:|--------------:|
| 0.8.5     | US30         |        4 |          25    |            1.5  |      12.5  |               0.5  |                   0.99 |        37.5  |        -25    |
| 0.8.5     | US100        |        5 |          40    |            1.49 |      24.69 |               0.99 |                   1.99 |        37.59 |        -25.25 |
| 0.8.5     | US500        |        7 |          14.29 |            0.5  |     -38.12 |              -1.52 |                   2.98 |        37.5  |        -25.21 |
| 0.8.5     | GOLD         |        2 |           0    |            0    |       0    |               0    |                   0    |         0    |          0    |
| 0.8.5     | DE40         |        4 |          25    |            0.74 |     -13.25 |              -0.53 |                   2    |        36.75 |        -25    |
| 0.8.5     | EURUSD       |        1 |         100    |            0    |      37.5  |               1.5  |                   0    |        37.5  |          0    |
| 0.8.5     | GESAMT       |       23 |          26.09 |            1.12 |      23.32 |               0.93 |                   4.81 |        37.41 |        -25.14 |

## Wie oft greift welche Regel

| bedingung             |   kerzen_mit_richtung |   treffer |   anteil_prozent |
|:----------------------|----------------------:|----------:|-----------------:|
| regel20_macd          |                 90837 |     64585 |            71.1  |
| regel30_stoch         |                 90837 |     21513 |            23.68 |
| regel40_rsi           |                 90837 |     16185 |            17.82 |
| regel80_d1_ema        |                 90837 |     22058 |            24.28 |
| regel90_zone_h4       |                 90837 |     31682 |            34.88 |
| regel90_zone_d1       |                 90837 |     10762 |            11.85 |
| alle_pflicht_20_30_40 |                 90837 |      6597 |             7.26 |

## Hinweis

Yahoo Finance liefert bei Stundenkerzen nur etwa 730 Tage. Die Aussagekraft ist damit begrenzt.
