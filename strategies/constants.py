# ============================================================================
#  1xGTAA — defensiv, ungehebelt (7 Bausteine).  Cooldown-Modell (taegliche
#  Entscheidung, 10-Handelstage-Freeze), Top-2 nach Momentum, 40/60-Tilt (P2-UEG).
#  Cash-Fallback per Slot (Dual-Momentum): 40/0 o. 0/60, sonst Cash (strikt).
#  Ab Schluss 27.11.2026: Trend SMA10 > SMA160 (Momentum 1/3/6/12, Cooldown 10; bis 26.11.2026: SMA8/150; Stichtag in
#  CFG['prev'], damit die Umstellung keine Umschichtung mitten im Monat ausloest).
#  Festlegung 29.11.2026 (unabhaengige Neuberechnung, Dashboard-Repo studien/STUDIE.md, Abschnitt "Festlegung 29.11.2026"):
#  zwei Datenbasen gleich gewichtet: Ersatzindizes 1996-2026 (MSCI EM, MSCI EMU, GSCI) und echte Bot-ETFs 2013-2026
#  (EMU Value vor 08/2022 mit MSCI EMU verkettet). Eine Regel fuer alle Strategien: Bereichsmittel der Nachbarschaft,
#  Plateau = alle Werte innerhalb 0,01 Sharpe vom besten, gewaehlt wird die Plateau-Mitte.
#  Plateau SMA kurz 5-20 x lang 150-200, Schwerpunkt 11 / 170 (grobes, ungleichmaessiges Raster; damals 10/170).
#  Feinraster 30.11.2026 (kurz 1-30 in 1er-, lang 110-270 in 4er-Schritten, frische Daten, beide Datenbasen): Plateau
#  kurz 6-24 x lang 142-226 (ganz im Inneren des Suchbereichs), Mitte 13,49 / 166,94 (ganzzahlig 13/167; gewaehlt aber gemeinsam gerundet, s. u.);
#  Bootstrap-Median 13,7 / 166,3. Das grobe Raster (5, 8, 10, 12, 15, 18, 20, 25, 30) lag unten dichter und zog die Mitte
#  nach unten. Permutationstest p = 0,005 (echter Vorteil); CSCV-PBO der Punktwahl 0,22-0,92 (genaue Laenge nicht
#  bestimmbar) -> Plateau-Mitte nehmen und einfrieren.
#  Gemeinsame Rundung (30.11.2026): kurz und lang nicht einzeln runden (13,5 -> 15 und 166,9 -> 165 laege mit 27 % deutlich
#  seltener im Plateau), sondern den Punkt waehlen, der in den meisten Bootstrap-Ziehungen (300) im Plateau liegt. Die Flaeche
#  faellt zu groesseren kurzen SMAs schneller ab: kurz 8-12 x lang 160-165 je 38-41 %, 13: 34-35 %, 15-16: 26-29 %.
#  Profil des langen SMA bei kurz 10 (Anteil im Plateau): 140 16 % | 150 40 % | 155 42 % | 160 39 % | 165 38 % | 170 31 % |
#  180 23 % | 190-205 9-12 % | 215-220 29-30 % (zweiter, schwaecherer Huegel; deshalb wirkt das Plateau 142-226 so breit).
#  Gepaarter Bootstrap (400 Ziehungen): 10/155 gegen 10/170 +15,5 Pp. (z 6,1), gegen 15/160 +16 Pp. (z 5,6), gegen 10/165
#  gleichauf (z 0,4). Robuste Spitze also lang 150-165 bei kurz 10.
#  Paarvergleiche (vorab festgelegt: Leistung mit gepaartem Bootstrap, Teilzeitraeume, 16 Bloecke, Haelften, Robustheit):
#   lang 155 vs 160 (kurz 10): 160 in beiden Datenbasen vorn (Sharpe +0,019 / +0,021, z 1,3 / 1,0, nicht signifikant),
#     in 12/16 bzw. 14/16 Bloecken besser; Robustheit gleichauf (46 % / 46 %) -> 160.
#   kurz 10 vs 15: Leistung uneinheitlich (|z| < 1); Bootstrap-Anteil im Plateau 10/160 46 % vs 15/160 38 % (z 2,65) -> 10.
#  -> SMA10 / SMA160.
#  Momentum: 3/6/12 gewinnt auf den Ersatzindizes, 1/3/6/12 auf den echten ETFs (Gleichstand); bei Gleichstand entscheidet
#  die schwaechste Marktphase -> 1/3/6/12. Cooldown 10 als einziger Wert im Plateau (Sharpe 0,906; 15: 0,877; 8: 0,847).
#  Kuenftige Aenderungen muessen statistisch besser sein.
#  Logikkorrektur 30.12.2026: Geldmarkt-Baustein und leere Plaetze liegen beide in XEON. Ein Wechsel nur zwischen
#  beiden ist kein Handel und startet deshalb keine Sperre mehr (CFG['mm_as_cash']); vorher startete er die 10-Tage-
#  Sperre (zuletzt 17.12.2026). Backtest (Bot-Code, Ersatzreihen 1997-2026, EUR, 0,1 %): Sharpe Nachbarschaft +0,009 /
#  +0,002 / +0,018 (ab 1997 / 2008 / 2014), nicht signifikant; Aenderung folgt der Logik, nicht der Statistik.
#  Kein Look-Ahead.
#  Verifiziert (v6-Engine, SMA8/150, 40/60, Slot-Cash-Fallback): CAGR 16.0 / Sortino 1.25 / MaxDD -18.2.
#  Single Source of Truth (B4/B11): Anzeigen leiten sich aus diesen Werten ab.
# ============================================================================
STRAT_NAME = "1xGTAA (defensiv, ungehebelt)"
STRAT_ASCII = "1xGTAA"                    # ntfy-Titel (ASCII!)
STRAT_KEY  = "1xgtaa"
REBALANCE_LABEL = "Cooldown-Modell (taeglich, 10-Handelstage-Freeze)"
SIGNAL_CURRENCY_NOTE = "Signale auf zuverlaessigen USD-1x-Kursen (Yahoo); kein Xetra-Lag (B1)."
INFO_FOOTER = "Rotationsstrategie, monatl.-aehnlicher Umschlag. KEINE ANLAGEBERATUNG."
NTFY_MODE = "change"          # 1xGTAA: ntfy nur bei tatsaechlichem Handel (Vergleich mit zuletzt gemeldeter Allokation)

# asset: ticker (Signal, USD/NYSE), leverage (hier 1x), Anzeige, Produkt, ISIN
ASSETS = {
 "NASDAQ100":   dict(ticker="QQQ",  leverage=1, display="Nasdaq 100",
                     product="iShares Nasdaq 100 UCITS", isin="IE00B53SZB19"),
 "EM_SMALLCAP": dict(ticker="EEMS", leverage=1, display="EM Small Caps",
                     product="SPDR MSCI EM Small Cap UCITS", isin="IE00B48X4842"),
 # EMU Value: EXAKTES Asset = Amundi MSCI EMU Value (AW1T.DE, EUR) -> per fx nach
 # USD (== Backtest-Reihe EMU_VALUE_USD). Xetra-Kurs wird auf das NYSE-Gitter
 # ge-ffill't -> ein evtl. 1-Tages-Lag verzoegert NICHT das ganze Signal (B1).
 "EMU_VALUE":   dict(ticker="AW1T.DE", fx="EURUSD=X", leverage=1, display="EMU Value",
                     product="Amundi MSCI EMU Value UCITS", isin="LU1598690169"),
 "BONDS_7_10":  dict(ticker="IEF",  leverage=1, display="US-Treasury 7-10y",
                     product="iShares $ Treasury 7-10y UCITS", isin="IE00B1FZS798"),
 "GOLD":        dict(ticker="GLD",  leverage=1, display="Gold",
                     product="Xetra-Gold (Alt.: iShares Physical Gold)", isin="DE000A0S9GB0"),
 "COMMODITIES": dict(ticker="DBC",  leverage=1, display="Rohstoffe (breit)",
                     product="WisdomTree Enhanced Commodity UCITS USD Acc (Xetra WTIC; Roll-Optimierung wie DBC)",
                     isin="IE00BYMLZY74"),
 # Geldmarkt-Baustein = Huerde in der Rangliste (Dual Momentum): Signal BIL (US-T-Bills, USD wie alle anderen Signale,
 # absolute Momentum gegen den risikolosen Zins derselben Waehrung). Gehalten wird – wie fuer leere Plaetze – der
 # EUR-Geldmarkt-ETF XEON (ab 30.11.2026; vorher USD-Geldmarkt XFFE): fuer einen Euro-Anleger ist Cash nur in Euro
 # risikolos (USD-Geldmarkt = Dollar-Position, ~9 % Wechselkurs-Vola p. a.). Backtest 12/2014-11/2026 in EUR (Bot-Code,
 # echte Produkte): Signal BIL + XEON Sharpe 1,179 vs. USD-Geldmarkt 1,158 vs. Signal XEON 1,138 vs. ohne Huerde 1,131
 # (alle Unterschiede nicht signifikant; Signal XEON wirkt kaum, da der EUR-Zins 2015-2022 negativ war).
 "CASH_USD":    dict(ticker="BIL",  leverage=1, display="Geldmarkt",
                     product="Xtrackers II EUR Overnight Rate Swap UCITS ETF 1C (Xetra XEON; Euro-Geldmarkt, Signal BIL)",
                     isin="LU0290358497"),
}
CFG = dict(mode="gtaa", rebalance="cooldown", cooldown_days=10,
           S=10, L=160, N=2, lookbacks=(1,3,6,12), trend_mode="smax",
           weights=[0.4, 0.6], fallback="slotgate", try_count=3,     # 40/60, Cash-Fallback 40/0 o. 0/60
           mm_as_cash="CASH_USD",   # Geldmarkt-Platz = Cash (beides XEON): Wechsel nur dazwischen = kein Handel, keine Sperre (ab 30.12.2026)
           prev=dict(until="2026-11-26", S=8, L=150, lookbacks=(1,3,6,12)))   # bis einschl. 26.11.2026 die alten Werte (Zustaende identisch)


def cfg_for(day):
    """Zum Tag `day` gueltige Parameter (bis einschl. CFG['prev']['until'] die alten S/L/lookbacks)."""
    p = CFG.get("prev")
    if p and str(day)[:10] <= p["until"]:
        return dict(CFG, S=p["S"], L=p["L"], lookbacks=p["lookbacks"])
    return CFG

# Datenpruefung: Mindestanzahl Kurse je Signalreihe (Strategie braucht SMA/Momentum-Fenster + Reserve). Beginnt eine Reihe
# spaeter als beim letzten Lauf (abgeschnittene Yahoo-Antwort), wird ebenfalls nicht entschieden (Retry).
MIN_ROWS = 400
