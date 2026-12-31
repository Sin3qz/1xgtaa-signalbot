# -*- coding: utf-8 -*-
"""
1xGTAA — LIVE-Runner. Strategie-Parameter und -Berechnung UNVERAENDERT (gtaa_botcore.py,
constants.py: Top-2, SMA_S > SMA_L aus CFG (ab Schluss 27.11.2026: SMA10 > SMA160; bis 26.11. SMA8/150 – cfg_for), Momentum aus CFG['lookbacks'], 40/60, Slot-Cash-Fallback, 10-Tage-Freeze).

Geaendert (29.09.2026):
  * ntfy nur bei tatsaechlichem Handel, Vergleich mit der zuletzt GEMELDETEN Allokation
    (notify_state_1xgtaa.json) -> keine Doppelmeldungen an Wochenenden/Feiertagen/Retries,
    kein verpasster Wechsel, wenn Daten verspaetet kommen; nur mit frischen Daten.
  * Handytaugliche, schmale Tabellen (Discord-Codeblock <= ~30 Zeichen; ntfy ohne Codeblock).
  * Dashboard: Zeitbalken zeigt Platz 1 (gehaltenes Asset mit hoechstem Momentum).

Vertrag fuer main.py:  run_strategy() -> (signal, ntfy_text, discord_text)
"""
import time

import numpy as np
import pandas as pd

from . import common as U
from . import yahoo_compat as YC
from .constants import (STRAT_NAME, STRAT_KEY, ASSETS, CFG, REBALANCE_LABEL, INFO_FOOTER, MIN_ROWS, cfg_for)
from . import gtaa_botcore as B

STATUS_FILE = f"status_{STRAT_KEY}.json"
NOTIFY_FILE = f"notify_state_{STRAT_KEY}.json"
HISTORY_FILE = f"history_{STRAT_KEY}.txt"
ASSET_LIST = list(ASSETS.keys())
PENDING_STATE = {}
SHORT = {"NASDAQ100": "Nasdaq", "EM_SMALLCAP": "EM Small", "EMU_VALUE": "EMU Val", "BONDS_7_10": "UST 7-10",
         "GOLD": "Gold", "COMMODITIES": "Rohstoff", "CASH_USD": "Geldm."}


def mark_error(e):
    """Lauf fehlgeschlagen: Status als needsRetry markieren (letzter gueltiger Stand bleibt)."""
    U.mark_status_error(STATUS_FILE, e)


def commit_notify_state():
    if PENDING_STATE:
        U.save_json(NOTIFY_FILE, dict(PENDING_STATE))


# ==========================================================================
#  DATEN (unveraendert zur verifizierten Version)
# ==========================================================================
def _fetch(ticker):
    s = U.fetch_close(ticker, CFG.get("try_count", 3))
    if any(m.get("fx") and m["ticker"] == ticker for m in ASSETS.values()):   # Xetra-Reihe (EMU Value)
        s = _quote_fill(ticker, s)
    return s


def _quote_fill(ticker, s):
    """Yahoo liefert den Xetra-Tagesschluss (AW1T.DE) in der Historie erst am Folgetag gegen 10 Uhr UTC; die
    Kursabfrage (quote) hat den Schlusskurs schon kurz nach Handelsschluss (identisch mit dem spaeteren Tagesschluss).
    Fehlt der Tag in der Historie, ihn von dort ergaenzen – nur bei geschlossenem Markt, fuer einen Tag nach dem
    letzten Historien-Tag und hoechstens bis gestern (Berlin; wie fetch_close)."""
    try:
        q = (YC.price(ticker) or {}).get(ticker) or {}
        if not isinstance(q, dict) or q.get("marketState") == "REGULAR":
            return s
        px, t = float(q.get("regularMarketPrice") or 0), q.get("regularMarketTime")
        d = pd.Timestamp(str(t)[:10]) if t else None
        if px > 0 and d is not None and len(s) and d > s.index[-1] and d.date() <= U.berlin_yesterday() and d.dayofweek < 5:
            print(f"{ticker}: Tagesschluss {d.date()} aus der Kursabfrage ergänzt ({px})")
            s = pd.concat([s, pd.Series([px], index=[d])]).sort_index()
    except Exception as e:
        print(f"{ticker}: Kursabfrage nicht möglich ({e}) – Historie unverändert")
    return s


GRID_START = "1999-01-04"


def _load_raw(fetch=_fetch):
    fx_cache, raw = {}, {}
    for asset, meta in ASSETS.items():
        s = fetch(meta["ticker"])
        fx = meta.get("fx")
        if fx:                                   # EUR-Reihe -> USD (wie Backtest EMU_VALUE_USD)
            if fx not in fx_cache:
                fx_cache[fx] = fetch(fx)
            s = (s * fx_cache[fx].reindex(s.index).ffill()).dropna()
        raw[asset] = s
    for fx, s in fx_cache.items():            # FX nur fuer die Datenpruefung (Frische des Wechselkurses)
        raw[f"FX:{fx}"] = s
    return raw


def closes_on_grid(raw):
    """NYSE-Handelstags-Gitter wie im Backtest (gtaa_clean = exakt NYSE-Sitzungen). Fehlt bei Yahoo ein
    einzelner Tag, bleibt die Zeile erhalten (letzter Kurs fortgeschrieben) -> der 10-Tage-Cooldown zaehlt
    jeden Handelstag. Fehlt bei einem US-Titel der JUENGSTE Tag, endet das Gitter am letzten gemeinsamen
    Tag (keine Entscheidung auf fortgeschriebenen Kursen)."""
    us = [raw[a] for a in ASSET_LIST if not ASSETS[a].get("fx")]
    grid = U.build_grid(GRID_START, us_series=us)
    out = pd.DataFrame({a: U.oncal(raw[a], grid) for a in ASSET_LIST})
    return out.dropna(how="any"), grid


def _load_closes(fetch=_fetch):
    raw = _load_raw(fetch)
    closes, _ = closes_on_grid(raw)
    return closes, raw


# ==========================================================================
#  Anzeige
# ==========================================================================
def _alloc_lines(alloc):
    if not alloc:
        return [f"💵 CASH — 100 % im Euro-Geldmarkt-ETF XEON ({ASSETS['CASH_USD']['isin']})"]
    lines, tot = [], 0.0
    for a, w in sorted(alloc.items(), key=lambda kv: -kv[1]):
        tot += w
        lines.append(f"• {U.w0(w):>4}  {ASSETS[a]['display']}")
    if 1 - tot > 0.005:
        lines.append(f"• {U.w0(1 - tot):>4}  Cash → Geldmarkt-ETF XEON (Fallback)")
    return lines


def _rows(alloc, ind, i):
    mom, rankv = ind["mom"], ind["rank_val"]
    order = sorted(ASSET_LIST, key=lambda a: mom[a].iloc[i] if pd.notna(mom[a].iloc[i]) else -1e9, reverse=True)
    rows = []
    for a in order:
        mv, rv = mom[a].iloc[i], rankv[a].iloc[i]
        tr = bool(ind["trend"][a].iloc[i]) if pd.notna(ind["trend"][a].iloc[i]) else False
        st = U.w0(alloc[a]) if a in alloc else ("ok" if (tr and mv == mv and mv > 0) else "–")
        rows.append([SHORT.get(a, a[:8]), U.pct0(mv), U.pct0(rv), st])
    return order, rows


def _lead(alloc, ind, k):
    """Platz 1 = gehaltenes Asset mit dem hoechsten Momentum am Tag k."""
    if not alloc:
        return "CASH"
    return max(alloc, key=lambda a: ind["mom"][a].iloc[k] if pd.notna(ind["mom"][a].iloc[k]) else -1e9)


def _traded_sig(sig):
    """Gespeicherte Signatur wie gehandelt: Geldmarkt-Baustein = Cash (beides XEON). Alte Zustaende wie
    'CASH_USD:0.6' (vor der Logikkorrektur 30.12.2026) werden so mit der neuen Signatur vergleichbar."""
    if not sig or not CFG.get("mm_as_cash"):
        return sig
    parts = [x for x in str(sig).split("|") if x and not x.startswith(CFG["mm_as_cash"] + ":")]
    return "|".join(parts) if parts else "CASH"


def _change_type(prev, cur):
    if prev == cur:
        return None
    if cur == "CASH":
        return "SELL"
    if prev == "CASH":
        return "BUY"
    return "SWITCH"


def _shift(c):
    """Hinweis, wenn der Handel wegen eines deutschen Boersenfeiertags spaeter als am US-Handelstag ist."""
    return (f" — US-Handelstag {U.de(c['trade_us'])}, deutsche Börsen zu" if c.get("trade_us") and c["trade_us"] != c["trade"] else "")


def _messages(c):
    L = []
    if c["signal"]:
        L += [{"BUY": "🟢 BUY — neu investieren", "SELL": "🔴 SELL — raus in Cash",
               "SWITCH": "🔄 UMSCHICHTUNG — neue Allokation"}[c["signal"]],
              (f"(verspätet; Signal: Schluss {U.de(c['change_date'])}, regulär {U.de(c['trade'])} — heute {U.de(c['today'])} handeln)"
               if c["late"] else f"(Signal: Schluss {U.de(c['change_date'])}, handeln am {U.de(c['trade'])}{_shift(c)})"), ""]
    elif c["pending"]:
        L += [f"⏳ Wechsel erkannt (Signal: Schluss {U.de(c['change_date'])}) — handeln am {U.de(c['pending'])}{_shift(c) if c['pending'] == c['trade'] else ''}; "
              f"ntfy kommt an diesem Handelstag.", ""]
        if c.get("prelim"):
            L += ["⚠️ VORLÄUFIG: der Xetra-Schluss von EMU Value fehlt noch – ein späterer Lauf rechnet nach; "
                  "die ntfy-Meldung kommt erst mit vollständigen Kursen.", ""]
    L += [f"📊 {STRAT_NAME}"] + _alloc_lines(c["alloc"])
    L += [f"Cooldown: {c['cd']} Handelstage gesperrt" if c["cd"] > 0 else "Cooldown: frei (Wechsel möglich)"]
    if c["no_new_day"]:
        L += [f"ℹ️ Kein neuer US-Handelstag seit {U.de_short(c['asof'])} (Wochenende/Feiertag)"]
    order, rows = _rows(c["alloc"], c["ind"], c["i"])
    tab = U.table(["Asset", "MoM", f"SMA", "Ziel"], rows, "lrrr")
    _c = cfg_for(pd.Timestamp.today())
    legend = [f"MoM = Summe {'/'.join(map(str, _c['lookbacks']))} M · SMA = SMA{_c['S']}/SMA{_c['L']}", "ok = qualifiziert, – = raus"]
    disc = L + ["", f"Signale (1x-USD, Stand {U.de_short(c['asof'])}):", "```"] + tab + ["```"] + legend
    ntfy = L + ["", f"Signale (Stand {U.de_short(c['asof'])}):"] + [f"{r[0]}: MoM {r[1]}, SMA {r[2]}, {r[3]}" for r in rows]
    tail = []
    if c["stale"]:
        tail += ["", "⚠️ Kursdaten evtl. veraltet — Retry läuft; ntfy erst mit frischen Daten."]
    if c["warns"]:
        tail += ["", "⚠️ Datenprüfung:"] + [f"• {x}" for x in c["warns"][:6]]
    tail += ["", INFO_FOOTER]
    return "\n".join(ntfy + tail), "\n".join(disc + tail)


# ==========================================================================
#  HAUPTFUNKTION
# ==========================================================================
def run_strategy(closes=None, raw=None, write_files=True):
    if closes is None:
        try:
            closes, raw = _load_closes()
        except Exception as e:
            mark_error(e)
            return ("Error", None, f"{STRAT_NAME}: Daten konnten nicht geladen werden: {e}" + "\n" + U.ERROR_HINT)

    # ---- Datenpruefung VOR der Berechnung: Datum des letzten ECHTEN Kurses je Reihe (nicht der
    #      fortgeschriebene Gitterwert), fehlende Handelstage, Tagesspruenge > 30 % ----
    exp = U.expected_session_date()
    src = raw if raw is not None else {a: closes[a] for a in ASSET_LIST}
    prev_first = U.load_json(STATUS_FILE).get("firstDates", {})         # Erkennung abgeschnittener Yahoo-Antworten
    grid = pd.DatetimeIndex(closes.index)
    freshness, warns = {}, []
    for a in ASSET_LIST:
        us = not ASSETS[a].get("fx")
        t = ASSETS[a]["ticker"]
        # Xetra (EMU Value): Xetra-Feiertage erlaubt -> frisch, wenn <= 4 Kalendertage alt
        f, last, w = U.check_series(f"{SHORT.get(a, a)} ({t})", src[a], grid, us_market=us,
                                    max_age_days=(None if us else 4), min_rows=MIN_ROWS, prev_first=prev_first.get(t))
        freshness[a] = {"last": last, "fresh": bool(f)}
        warns += w
    for k in [k for k in src if str(k).startswith("FX:")]:          # EURUSD=X separat pruefen
        fx = k[3:]
        f, last, w = U.check_series(fx, src[k], grid, us_market=False, max_age_days=4, min_rows=MIN_ROWS,
                                    prev_first=prev_first.get(fx))
        freshness[fx] = {"last": last, "fresh": bool(f)}
        warns += w
    stale = not all(f["fresh"] for f in freshness.values())
    # Xetra-Reihe (EMU Value) zaehlt mit bis zu 4 Tagen Alter als frisch. Fehlt aber der Schluss des erwarteten Tages,
    # obwohl Xetra an dem Tag gehandelt hat (Yahoo liefert Xetra-Kurse teils spaeter), rechnet ein spaeterer Lauf nach:
    # refreshLater -> naechster Sicherheitslauf bzw. Zeitgeber startet erneut (Allokation bleibt bis dahin gueltig).
    refresh_later = False
    try:
        import pandas_market_calendars as mcal
        xetra_open = len(mcal.get_calendar("XETR").schedule(start_date=exp, end_date=exp)) > 0
    except Exception:
        xetra_open = pd.Timestamp(exp).dayofweek < 5
    for a in ASSET_LIST:
        last = freshness[a]["last"]
        if ASSETS[a].get("fx") and last and pd.Timestamp(last).date() < pd.Timestamp(exp).date() and xetra_open:
            refresh_later = True
            warns.append(f"{SHORT.get(a, a)}: Xetra-Schluss {U.de(exp)} noch nicht bei Yahoo (letzter {U.de(last)}) – späterer Lauf rechnet nach")
    warns = sorted(set(warns))

    idx, allocs, cds, ind, rebound = B.compute_series(closes, CFG, live=True)
    sigs = [B.alloc_signature(a) for a in allocs]
    i = len(idx) - 1
    cur = sigs[-1]
    chg = [k for k in range(1, len(sigs)) if sigs[k] != sigs[k - 1]]
    change_date = idx[chg[-1]].date() if chg else idx[0].date()

    # ---- ntfy nur bei tatsaechlichem Handel, am Handelstag im wikifolio ----
    # Entschieden wird nach dem US-Kalender (Signal, Sperre); gehandelt am naechsten US-Handelstag, ist dann in
    # Deutschland kein Handel (Xetra zu), am naechsten Xetra-Tag. Die ntfy-Meldung kommt an diesem Tag.
    today = U.berlin_today()
    trade_us = U.next_session_after(change_date)           # regulaerer (US-)Handelstag des juengsten Wechsels
    trade_c = U.wf_trade_day(trade_us)                      # Handelstag im wikifolio
    state = U.load_json(NOTIFY_FILE)
    signal, late, pending = None, False, None
    if state.get("lastSignature"):
        state["lastSignature"] = _traded_sig(state["lastSignature"])
    if not state.get("lastSignature"):
        # Erststart (oder Zustand verloren): Ist der juengste Wechsel noch nicht gehandelt (Handelstag heute oder
        # spaeter), wird mit der Allokation VOR dem Wechsel gestartet -> die Meldung geht normal raus.
        if chg and trade_c is not None and today <= trade_c:
            state = {"lastSignature": sigs[chg[-1] - 1], "init": today.isoformat()}
        else:
            state.update(lastSignature=cur, since=change_date.isoformat(), init=today.isoformat())
            if write_files:
                U.save_json(NOTIFY_FILE, state)
    if state["lastSignature"] != cur and not stale:
        # Fehlt der Xetra-Schluss (EMU Value), ist der Wechsel vorlaeufig: erst nach dem Nachrechnen melden
        if U.is_wf_day(today) and today >= trade_c and not refresh_later:
            signal = _change_type(state["lastSignature"], cur)
            late = today > trade_c
            state.update(lastSignature=cur, since=change_date.isoformat(), sentOn=today.isoformat())
            PENDING_STATE.clear(); PENDING_STATE.update(state)
        else:                                               # Wochenende/Feiertag -> ntfy am naechsten Handelstag
            pending = trade_c if (trade_c and trade_c >= today) else U.wf_trade_day(U.next_session_after(today))

    ctx = dict(signal=signal, alloc=allocs[-1], cd=int(cds[-1]), ind=ind, i=i, asof=idx[i].date(),
               change_date=change_date, trade=trade_c, trade_us=trade_us, late=late, today=today, pending=pending, stale=stale, warns=warns, prelim=refresh_later,
               no_new_day=(not stale) and idx[i].date() < U.berlin_yesterday())
    ntfy_text, disc_text = _messages(ctx)

    order, rows = _rows(allocs[-1], ind, i)
    tail = range(max(0, len(idx) - 400), len(idx))
    status = {
        "strategy": STRAT_NAME, "name": "1xGTAA", "key": STRAT_KEY,
        "updated": pd.Timestamp.now(tz=U.TZ).isoformat(),
        "rebalance": CFG["rebalance"], "rebalanceLabel": REBALANCE_LABEL,
        "asOf": idx[i].date().isoformat(), "needsRetry": bool(stale), "refreshLater": bool(refresh_later), "dataWarnings": warns + [f"Yahoo: {n}" for n in YC.NOTES],
        "changedToday": signal is not None, "changeType": signal, "cooldown": int(cds[-1]), "late": bool(late),
        "pendingTrade": pending.isoformat() if pending else None,
        "since": change_date.isoformat(), "nextRebalance": None,
        "allocation": [{"asset": a, "display": ASSETS[a]["display"], "weight": round(w, 4), "leverage": ASSETS[a]["leverage"],
                        "product": ASSETS[a]["product"], "isin": ASSETS[a].get("isin", "")}
                       for a, w in sorted(allocs[-1].items(), key=lambda kv: -kv[1])] or
                      [{"asset": "CASH", "display": "Cash", "weight": 1.0, "leverage": 1,
                        "product": ASSETS["CASH_USD"]["product"], "isin": ASSETS["CASH_USD"].get("isin", "")}],
        "signals": {a: {"momentum": U.num(ind["mom"][a].iloc[i]),
                        "trend": bool(ind["trend"][a].iloc[i]) if pd.notna(ind["trend"][a].iloc[i]) else None,
                        "rankValue": U.num(ind["rank_val"][a].iloc[i]), "display": ASSETS[a]["display"],
                        "leverage": ASSETS[a]["leverage"]} for a in ASSET_LIST},
        "table": {"head": ["Baustein", "MoM", "Trend", "Ziel"],
                  "note": f"MoM = Summe der {'/'.join(map(str, cfg_for(pd.Timestamp.today())['lookbacks']))}-Monats-Renditen · Trend = SMA{cfg_for(pd.Timestamp.today())['S']}/SMA{cfg_for(pd.Timestamp.today())['L']} − 1 (qualifiziert, wenn > 0 und MoM > 0) · Top-2 40/60",
                  "rows": [[SHORT.get(a, a), U.num(ind["mom"][a].iloc[i]), U.num(ind["rank_val"][a].iloc[i]),
                            U.num(allocs[-1].get(a, 0.0), 4)] for a in order],
                  "kinds": ["text", "spct", "spct", "pct"]},
        "timeline": {"span": "letzte 120 Handelstage (tägliche Entscheidung)",
                     "what": "welches gehaltene Asset auf Platz 1 lag (höchstes Momentum)",
                     "items": [{"date": idx[k].date().isoformat(), "lead": _lead(allocs[k], ind, k), "allocation": sigs[k]}
                               for k in range(max(0, len(idx) - 120), len(idx))]},
        "freshness": freshness,
        "firstDates": U.merge_first(prev_first, {(ASSETS[a]["ticker"] if a in ASSETS else a[3:]): U.first_date(s)
                                              for a, s in src.items()}),
        "history": [{"date": idx[k].date().isoformat(), "allocation": sigs[k]} for k in tail],
    }
    if write_files:
        U.save_json(STATUS_FILE, status)
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                f.write("date,allocation,cooldown,platz1\n")
                for k in range(len(idx)):
                    if sigs[k] == "CASH" and k < 200:
                        continue
                    f.write(f"{idx[k].date()},{sigs[k]},{cds[k]},{_lead(allocs[k], ind, k)}\n")
        except Exception as e:
            print(f"History-Schreibfehler (ignoriert): {e}")
    return signal, ntfy_text, disc_text
