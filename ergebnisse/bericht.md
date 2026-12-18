# Backtest-Bericht

Version: 0.4.0 (Stand 2025-05-01)

Startkapital: 2500.00

## Kennzahlen

| version   | instrument   |   trades |   trefferquote |   gewinn_faktor |   ergebnis |   ergebnis_prozent |   max_drawdown_prozent |   avg_gewinn |   avg_verlust |
|:----------|:-------------|---------:|---------------:|----------------:|-----------:|-------------------:|-----------------------:|-------------:|--------------:|
| 0.4.0     | GESAMT       |        0 |              0 |               0 |          0 |                  0 |                      0 |            0 |             0 |

## Wie oft greift welche Regel

| bedingung             |   kerzen_mit_richtung |   treffer |   anteil_prozent |
|:----------------------|----------------------:|----------:|-----------------:|
| regel20_macd          |                105897 |     51076 |            48.23 |
| regel30_stoch         |                105897 |     25473 |            24.05 |
| regel40_rsi           |                105897 |     19322 |            18.25 |
| regel80_d1_ema        |                105897 |     22261 |            21.02 |
| regel90_zone_h4       |                105897 |     33809 |            31.93 |
| regel90_zone_d1       |                105897 |     10230 |             9.66 |
| alle_pflicht_20_30_40 |                105897 |      8047 |             7.6  |

## Hinweis

Yahoo Finance liefert bei Stundenkerzen nur etwa 730 Tage. Die Aussagekraft ist damit begrenzt.
