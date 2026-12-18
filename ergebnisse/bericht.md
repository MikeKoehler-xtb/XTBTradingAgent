# Backtest-Bericht

Startkapital: 2500.00

## Kennzahlen

| instrument   |   trades |   trefferquote |   gewinn_faktor |   ergebnis |   ergebnis_prozent |   max_drawdown_prozent |   avg_gewinn |   avg_verlust |
|:-------------|---------:|---------------:|----------------:|-----------:|-------------------:|-----------------------:|-------------:|--------------:|
| DE40         |        1 |              0 |               0 |       0    |               0    |                   0    |            0 |          0    |
| EURUSD       |        3 |              0 |               0 |     -74.25 |              -2.97 |                   2.97 |            0 |        -24.75 |
| US500        |        1 |              0 |               0 |     -25    |              -1    |                   1    |            0 |        -25    |
| GOLD         |        1 |              0 |               0 |     -25    |              -1    |                   1    |            0 |        -25    |
| US30         |        1 |              0 |               0 |     -25    |              -1    |                   1    |            0 |        -25    |
| SILVER       |        1 |              0 |               0 |     -25    |              -1    |                   1    |            0 |        -25    |
| GESAMT       |        8 |              0 |               0 |    -174.25 |              -6.97 |                   6.97 |            0 |        -24.89 |

## Wie oft greift welche Regel

| bedingung             |   kerzen_mit_richtung |   treffer |   anteil_prozent |
|:----------------------|----------------------:|----------:|-----------------:|
| regel20_macd          |                105891 |     51074 |            48.23 |
| regel30_stoch         |                105891 |     25470 |            24.05 |
| regel40_rsi           |                105891 |     19322 |            18.25 |
| regel80_d1_ema        |                105891 |     22260 |            21.02 |
| regel90_zone_h4       |                105891 |     33804 |            31.92 |
| regel90_zone_d1       |                105891 |     10229 |             9.66 |
| alle_pflicht_20_30_40 |                105891 |      8047 |             7.6  |

## Hinweis

Yahoo Finance liefert bei Stundenkerzen nur etwa 730 Tage. Die Aussagekraft ist damit begrenzt.
