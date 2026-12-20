# Backtest-Bericht

Version: 0.8.3 (Stand 2025-05-01)

Startkapital: 2500.00

## Kennzahlen

| version   | instrument   |   trades |   trefferquote |   gewinn_faktor |   ergebnis |   ergebnis_prozent |   max_drawdown_prozent |   avg_gewinn |   avg_verlust |
|:----------|:-------------|---------:|---------------:|----------------:|-----------:|-------------------:|-----------------------:|-------------:|--------------:|
| 0.8.3     | US30         |        5 |          20    |            0.5  |     -49.75 |              -1.99 |                   3.95 |         49   |        -24.69 |
| 0.8.3     | OIL          |        1 |         100    |            0    |      50    |               2    |                   0    |         50   |          0    |
| 0.8.3     | GOLD         |        1 |           0    |            0    |       0    |               0    |                   0    |          0   |          0    |
| 0.8.3     | EURUSD       |        2 |           0    |            0    |     -49.75 |              -1.99 |                   1.99 |          0   |        -24.88 |
| 0.8.3     | US100        |        4 |           0    |            0    |     -50    |              -2    |                   2    |          0   |        -25    |
| 0.8.3     | DE40         |        4 |           0    |            0    |     -25    |              -1    |                   1    |          0   |        -25    |
| 0.8.3     | US500        |        2 |         100    |            0    |     101    |               4.04 |                   0    |         50.5 |          0    |
| 0.8.3     | GESAMT       |       19 |          21.05 |            0.89 |     -23.5  |              -0.94 |                   5.95 |         50   |        -24.83 |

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
