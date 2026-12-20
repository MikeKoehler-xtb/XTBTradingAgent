# Backtest-Bericht

Version: 0.7.3 (Stand 2025-05-01)

Startkapital: 2500.00

## Kennzahlen

| version   | instrument   |   trades |   trefferquote |   gewinn_faktor |   ergebnis |   ergebnis_prozent |   max_drawdown_prozent |   avg_gewinn |   avg_verlust |
|:----------|:-------------|---------:|---------------:|----------------:|-----------:|-------------------:|-----------------------:|-------------:|--------------:|
| 0.7.3     | GOLD         |        1 |         100    |            0    |      50    |               2    |                   0    |        50    |          0    |
| 0.7.3     | OIL          |        1 |         100    |            0    |      50    |               2    |                   0    |        50    |          0    |
| 0.7.3     | US100        |        5 |          40    |            1    |       0    |               0    |                   2    |        37.5  |        -25    |
| 0.7.3     | EURUSD       |        2 |           0    |            0    |     -43.56 |              -1.74 |                   1.74 |         0    |        -21.78 |
| 0.7.3     | US500        |        2 |           0    |            0    |     -49.75 |              -1.99 |                   1.99 |         0    |        -24.88 |
| 0.7.3     | US30         |        5 |          40    |            0.66 |     -26.26 |              -1.05 |                   3    |        25.12 |        -25.5  |
| 0.7.3     | DE40         |        6 |          33.33 |            0    | -387715    |          -15508.6  |               15356.1  |        25.12 |     -96941.4  |
| 0.7.3     | GESAMT       |       22 |          36.36 |            0    | -387735    |          -15509.4  |               14878.7  |        34.44 |     -27715    |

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
