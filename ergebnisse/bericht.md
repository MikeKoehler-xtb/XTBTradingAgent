# Backtest-Bericht

Version: 0.8.6 (Stand 2025-05-01)

Startkapital: 2500.00

## Kennzahlen

| version   | instrument   |   trades |   trefferquote |   gewinn_faktor |   ergebnis |   ergebnis_prozent |   max_drawdown_prozent |   avg_gewinn |   avg_verlust |
|:----------|:-------------|---------:|---------------:|----------------:|-----------:|-------------------:|-----------------------:|-------------:|--------------:|
| 0.8.6     | DE40         |        6 |          16.67 |            0.37 |     -62.88 |              -2.51 |                   3.97 |        36.38 |        -24.81 |
| 0.8.6     | EURUSD       |        1 |         100    |            0    |      37.5  |               1.5  |                   0    |        37.5  |          0    |
| 0.8.6     | US100        |        2 |          50    |            0    |      37.5  |               1.5  |                   0    |        37.5  |          0    |
| 0.8.6     | US500        |        3 |          33.33 |            1.48 |      12.13 |               0.49 |                   1    |        37.5  |        -25.38 |
| 0.8.6     | GOLD         |        2 |          50    |            0    |      37.5  |               1.5  |                   0    |        37.5  |          0    |
| 0.8.6     | GESAMT       |       14 |          35.71 |            1.5  |      61.75 |               2.47 |                   4.7  |        37.28 |        -24.93 |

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
