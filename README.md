# 1xGTAA (defensiv, ungehebelt)

Discord- + ntfy-Signalbot (GitHub Actions) fuer die **1xGTAA (defensiv, ungehebelt)**-Strategie.
Gleiche, bewaehrte Infrastruktur wie der 3xSpyTips-Bot (`letsgo-signalbot`) — alle
Bugfixes B1–B12/F1–F4 uebernommen. Der Strategie-Kern ist unabhaengig gegen den
verifizierten v6-Backtest geprueft (0 Abweichung auf 5517 Handelstagen).

## Strategie
7 Bausteine, Top-2 nach Momentum, **40/60-Tilt** (Platz-2-UEbergewicht). Ab dem Schluss vom **27.11.2026**: Trend **SMA10 > SMA160** (bis 26.11.2026 SMA8/150; alle bisherigen Allokationen und Sperren bleiben identisch), Momentum = Summe **1/3/6/12-M** (seit 28.10.2026, vorher 1/3/6/9), Cooldown 10. Festlegung 29.11.2026 (unabhängige Neuberechnung, beide Datenbasen gleich gewichtet: echte Bot-ETFs 2013–2026 und Ersatzindizes 1996–2026): Plateau SMA kurz 5–20 × lang 150–200, Mitte 11/170 (grobes Raster); Feinraster 30.11.2026: Plateau 6–24 × 142–226, Mitte 13,5/166,9; gemeinsam auf das 5er-Raster gerundet nach dem Anteil der Bootstrap-Ziehungen im Plateau (kurz 8–12 × lang 150–165 je 38–42 %, Spitze bei 155; 15/165 nur 27 %, 10/170 31 %; gepaart 10/155 gegen 10/170 z = 6,1; Paarvergleich lang 155 vs 160: 160 in beiden Datenbasen vorn und in 12/16 bzw. 14/16 Zeitblöcken besser, Robustheit gleichauf; kurz 10 vs 15: Robustheit 46 % vs 38 %, z = 2,65) → **SMA10/SMA160** (Permutationstest p = 0,005); Momentum 1/3/6/12 (Gleichstand mit 3/6/12, bessere schwächste Marktphase); Cooldown 10 als einziger Wert im Plateau; künftige Änderungen müssen statistisch besser sein (`studien/STUDIE.md` im Dashboard-Repo). Verifiziert (1/3/6/9): CAGR 16,0 / Sortino 1,25 / MaxDD −18,2. Studie ab 07/2009 (täglich, Cooldown 10, 16 SMA-Kombinationen): 1/3/6/12 Median 14,9 % CAGR / −17,1 % MaxDD statt 13,3 % / −20,8 %; besser 2015–2020 und 2021–2026 in allen Kombinationen, 2009–2014 knapp schlechter.

**Produkte (28.10.2026):** Rohstoffe = WisdomTree Enhanced Commodity USD Acc (IE00BYMLZY74, Xetra WTIC) — einen UCITS-ETF auf den DBC-Index (DBIQ Optimum Yield) gibt es nicht mehr; WisdomTree rollt ähnlich optimiert und lag seit 2017 in EUR 1,3 Pp p. a. näher an DBC als der Bloomberg-ETF. Geldmarkt/Cash **ab 30.11.2026 = Xtrackers II EUR Overnight Rate Swap 1C (XEON, LU0290358497)** – für den Geldmarkt-Baustein der Rangliste und für leere Plätze. Das Signal des Bausteins bleibt `BIL` (US-T-Bills): Alle Signale sind in USD, die Hürde („Rendite eines Bausteins gegen den risikolosen Zins“) gehört in dieselbe Währung. Gehalten wird dagegen Euro-Geld, weil Cash für einen Euro-Anleger nur in Euro risikolos ist (der USD-Geldmarkt ist eine Dollar-Position mit ~9 % Wechselkurs-Vola p. a.). Backtest 12/2014–11/2026 in EUR mit Bot-Code und echten Produkten: Signal BIL + XEON Sharpe 1,179 / CAGR 15,5 %; mit USD-Geldmarkt XFFE 1,158; Signal XEON statt BIL 1,138 (der EUR-Zins war 2015–2022 negativ, die Hürde wirkt dann kaum); ohne Geldmarkt-Baustein 1,131 – Unterschiede nicht signifikant, die Wahl folgt der Logik. Vorher (28.10.2026) Xtrackers II USD Overnight Rate Swap 1C (XFFE), gewählt, weil es BIL in EUR nahezu 1:1 nachbildet.

- **Signale:** ausschliesslich auf zuverlaessigen **USD-1x-Kursen** (Yahoo), Entscheidung
  von gestern wirkt heute (`.shift(1)`, kein Look-Ahead). Momentum-Fenster = 21/42/63/126/189 Handelstage.
- **Rebalancing:** Cooldown-Modell — **taegliche** Entscheidung, 10-Handelstage-Freeze.
- **ntfy (Handy-Push):** nur bei tatsächlichem Handel. Täglich läuft eine Discord-Statusmeldung.


## Logikkorrektur 30.12.2026: Sperre nur nach echtem Handel
Geldmarkt-Baustein und leere Plätze liegen beide im Euro-Geldmarkt-ETF XEON. Ein Wechsel **nur** zwischen beiden ist kein
Handel: Der Platz des Geldmarkt-Bausteins zählt jetzt als Cash (`CFG["mm_as_cash"]`), daher keine Meldung und **kein
Cooldown**. Bisher startete ein solcher Schein-Wechsel die 10-Tage-Sperre (zuletzt 17.12.2026, Cash → 60 % Geldmarkt-Baustein;
gehalten blieb 100 % XEON). Live-Historie seit 06/2023: nur dieser Fall ändert sich (17.–29.12.2026 jetzt Cash, Sperre 0).
Backtest mit diesem Bot-Code (Ersatzreihen 1997–2026, EUR, 0,1 % je Seite): Sharpe der Nachbarschaft +0,009 / +0,002 /
+0,018 (ab 1997 / 2008 / 2014), nicht signifikant – die Änderung folgt der Logik der Sperre, nicht der Statistik
(Dashboard-Repo `studien/1xgtaa_mm_sperre/`). Ein gespeicherter Meldezustand mit Geldmarkt-Baustein wird beim Vergleich
genauso behandelt (keine Nachmeldung).

## Änderungen 29.09.2026 (Strategie-Parameter unverändert)
- ntfy nur bei tatsächlichem Handel, jetzt über den Vergleich mit der zuletzt gemeldeten Allokation
  (`notify_state_1xgtaa.json`): keine doppelten Meldungen an Wochenenden/Feiertagen oder bei Retries, kein verpasster
  Wechsel bei verspäteten Daten; ntfy nur mit frischen Daten.
- Schmale, handytaugliche Tabellen (Discord-Codeblock, ntfy ohne Codeblock).
- Datenprüfung vor jeder Berechnung (letzter Kurs, Lücken, Sprünge > 30 %).
- Dashboard-Zeitbalken zeigt Platz 1 (gehaltenes Asset mit höchstem Momentum).
- `strategies/gtaa_botcore.py` und alle Parameter sind unverändert; neu `strategies/common.py`.
- **ntfy nur an echten Handelstagen (NYSE):** Wird ein Wechsel am Wochenende/Feiertag erkannt (Signal Freitagsschluss),
  kommt die Push-Meldung am nächsten Handelstag morgens („heute handeln“). Discord zeigt vorher „⏳ Wechsel erkannt —
  handeln am …“. Fehlen am Handelstag frische Daten, holt der nächste Handelstag die Meldung nach („verspätet“).
  Der ntfy-Zustand wird erst nach erfolgreichem Push gespeichert.
- **Cooldown-Zähler korrigiert:** Rechengitter = NYSE-Handelstage (wie der Backtest-Datensatz). Die alte Version nahm den
  QQQ-Index als Gitter; fehlte bei Yahoo ein Tag dauerhaft, fiel er heraus und der 10-Tage-Cooldown lief einen Tag zu
  lang. Jetzt zählt jeder Handelstag (fehlender Kurs = letzter Kurs fortgeschrieben). Fehlt bei einem US-Titel der
  jüngste Tag, endet das Gitter am letzten gemeinsamen Tag → keine Entscheidung auf alten Kursen, Retry läuft.
- **Frische-Prüfung auf den echten Kursdaten** (nicht auf fortgeschriebenen Werten); EMU Value (Xetra) darf wegen
  Xetra-Feiertagen bis 4 Kalendertage alt sein.
- Hinweis Backtest-Datensatz: Im alten v6-Datensatz hat die EMU-Value-Reihe seit 08/2022 an Xetra-Feiertagen Lücken
  (NaN); dadurch war EMU Value dort nach jedem Feiertag 150 Tage lang ausgeschlossen (Ø-Anteil 2023–26: 2 % statt 27 %).
  Der Bot schreibt den letzten Xetra-Kurs fort (so wie alle anderen Bots) — das ist die korrekte Umsetzung der Regel.

## Signal-Ticker
`QQQ` Nasdaq100 · `EEMS` EM-SmallCap · `AW1T.DE`×`EURUSD=X` EMU-Value (USD-Alt.: `FEZ`) · `IEF` Treasury7-10y · `GLD` Gold · `DBC` Rohstoffe · `BIL` Geldmarkt-Hürde (gehalten: XEON)

## Dateien
```
main.py                      # Einstieg (Vertrag: run_strategy -> (signal, ntfy_text, discord_text))
send_ntfy.py                 # ntfy-Push, wirft nie (F1/B10)
strategies/constants.py      # ALLE Parameter (Single Source of Truth, B4/B11)
strategies/gtaa_botcore.py   # verifizierter Strategie-Kern (unverändert)
strategies/common.py         # Kalender, Download, Datenprüfung
strategies/runner.py         # Download + Frische + History + Nachricht + status_*.json
.github/workflows/notify.yaml
history_1xgtaa.txt            # Allokations-Historie (committet, fuer Dashboard)
status_1xgtaa.json            # aktueller Stand (committet, fuer Dashboard)
```

## Setup (Kurz — Details im GTAA_Signalbots_Setup.md)
1. Repo **public** anlegen, Dateien am **exakten Pfad** ablegen (v.a. `.github/workflows/notify.yaml`, B12).
2. Secrets: `DISCORD_WEBHOOK_URL`, `NTFY_TOPIC` (langer, geheimer Name; optional `NTFY_SERVER`).
3. **Settings → Actions → General → Workflow permissions → „Read and write permissions"** (B8!).
4. Actions-Tab → „Run workflow" testen. Cron: `17 5 * * *` (07:17 Berlin).

KEINE ANLAGEBERATUNG.

## Ausfallsicherheit und Datenprüfung (Stand 29.09.2026)
- **Vor jeder Berechnung** je Kursreihe: Datum des letzten Kurses (US: zuletzt erwartete NYSE-Sitzung; Sensex/Xetra/FX:
  max. 4 Kalendertage alt), fehlende Handelstage, Sprünge > 30 %, Mindestlänge der Historie und Vergleich des
  Historienbeginns mit dem letzten Lauf (abgeschnittene Yahoo-Antwort), bei Indizes Schluss = Vortag (Platzhalter).
- **Keine Entscheidung und keine ntfy**, wenn eine Prüfung fehlschlägt (veraltet, abgeschnitten, unplausibler Sprung am
  jüngsten Tag, Kalender nicht ladbar): `needsRetry` → 2 Wiederholungen im Abstand von 30 Min, zusätzlich
  **Sicherheitslauf 11:47 UTC** (läuft nur, wenn der Morgenlauf nicht erfolgreich war). Fehlt bei einem US-Signal der
  jüngste Tag, rechnet der Bot nur bis zum letzten gemeinsamen Tag (keine fortgeschriebenen Kurse als Entscheidungsbasis).
- **Download fehlgeschlagen**: kein Handel, keine ntfy; letzter gültiger Stand bleibt im Dashboard (Handelsanweisung wird
  entfernt), Discord meldet den Fehler. Der nächste erfolgreiche Lauf rechnet alles aus der vollen Historie neu (auch den
  Cooldown) und holt eine fällige ntfy-Meldung am nächsten Handelstag nach („verspätet“).
- **Workflow-Fehler** (Installation/Start): Discord bekommt eine Fehlermeldung; Discord- und Commit-Schritt laufen immer
  (`if: always()`), Push mit 3 Versuchen — der ntfy-Zustand geht nicht verloren (keine Doppelmeldung).
- **Erststart/verlorener Zustand**: Ist ein Wechsel noch nicht gehandelt, wird er trotzdem gemeldet.
- Ist dauerhaft kein `NTFY_TOPIC` gesetzt, gilt die Meldung als erledigt (nur Discord), statt täglich „verspätet“ zu wiederholen.

## Yahoo-Bibliotheken (Stand 30.12.2026)
Kurse kommen über `strategies/yahoo_compat.py` (gleiche Datei wie im Dashboard): zuerst **yfinance**, bei Ausfall oder
unplausibler Antwort **yahooquery** (2.x und 3.x werden erkannt). Ein Rückfall steht in den `dataWarnings` der Statusdatei.
Die Workflows installieren genau die Versionen aus `Strategies-dashboard/dashboard-data/yahoo_pins.txt` (vom Wächter im
Dashboard getestet, neue Versionen frühestens nach 7 Tagen und nur bei gleichen Kursen); ist die Datei nicht abrufbar,
gelten feste Rückfallwerte. Bekannter Fehler: yahooquery 2.x verschiebt ^BSESN seit 24.10.2022 um einen Handelstag –
mit yfinance richtig (siehe README des Dashboards).

## Selbsttest (vor dem Merge)
Workflow `selftest.yaml` (bei jedem Pull Request, auch manuell startbar; ohne Secrets – kein ntfy, kein Discord, kein Push):
`tests/selftest.py` prüft, dass alle Python-Dateien übersetzbar und die Workflows gültiges YAML sind, rechnet `main.py`
in einer Kopie wie der tägliche Lauf und prüft den Status (neu geschrieben, kein Fehler, Pflichtfelder, Datenstand,
Gewichte je Baustein 0–100 %, Summe höchstens 100 %). Danach rechnet er den Stand von `main` auf **denselben**
Yahoo-Kursen (jede Antwort wird zwischengespeichert) und vergleicht Allokation, Termine, Signalwerte und Vola-Faktor.
Jede Abweichung macht den Test rot und steht in der Zusammenfassung des Laufs – bei einer beabsichtigten
Strategieänderung ist Rot also erwartet und zeigt genau, was sich ändert. Lokal: `python3 tests/selftest.py . <Ordner mit main>`.
