import os
import json
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv

from clients.polygon_client import get_daily, get_1h, get_15m
from clients.alpaca_client import get_equity, get_position_size, is_halted
from utils.structure_utils import get_daily_bias, get_h1_structure, get_swing_levels
from utils.fvg_utils import get_m15_trigger
from utils.liquidity_utils import get_liquidity_trigger
from utils.alert_utils import send_email_alert

load_dotenv()

# ── Config ────────────────────────────────────────────────
WATCHLIST = ["AAPL", "NVDA", "TSLA", "AMD", "SPY", "QQQ"]
RISK_PCT = 0.02
DAILY_LOSS_LIMIT = 0.06
LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
ALERT_DIR = os.path.join(os.path.dirname(__file__), "alerts")
# ──────────────────────────────────────────────────────────

def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}")

def calculate_atr(df, period=14):
    """Average True Range — measures volatility for dynamic stop sizing."""
    df = df.copy()
    df["tr"] = pd.concat([
        df["high"] - df["low"],
        (df["high"] - df["close"].shift()).abs(),
        (df["low"] - df["close"].shift()).abs()
    ], axis=1).max(axis=1)
    return df["tr"].rolling(window=period).mean().iloc[-1]

def is_market_open():
    from zoneinfo import ZoneInfo
    now = datetime.now(ZoneInfo("America/New_York"))
    # Skip weekends
    if now.weekday() >= 5:
        return False
    # Market hours 9:30 AM to 4:00 PM ET
    market_open = now.replace(hour=9, minute=30, second=0, microsecond=0)
    market_close = now.replace(hour=16, minute=0, second=0, microsecond=0)
    return market_open <= now <= market_close

def analyze(ticker, equity):
    try:
        daily_df = get_daily(ticker)
        h1_df = get_1h(ticker)
        m15_df = get_15m(ticker)

        if daily_df is None or h1_df is None or m15_df is None:
            log(f"{ticker} — data unavailable, skipping")
            return None

        # Step 1: Daily bias
        daily_bias = get_daily_bias(daily_df)
        if daily_bias == "neutral":
            log(f"{ticker} — daily bias neutral, skipping")
            return None

        direction = "long" if daily_bias == "bullish" else "short"

        # Step 2: 1H structure confirmation
        h1_structure = get_h1_structure(h1_df, daily_bias)
        if h1_structure == "none":
            log(f"{ticker} — no 1H structure confirmation, skipping")
            return None

        # Step 3: 15M trigger (FVG or liquidity)
        fvg_trigger = get_m15_trigger(m15_df, direction)
        liq_trigger = get_liquidity_trigger(m15_df, direction)

        trigger = fvg_trigger if fvg_trigger != "none" else liq_trigger
        trigger_type = "FVG" if fvg_trigger != "none" else "Liquidity Sweep/OB"

        if trigger == "none":
            log(f"{ticker} — no 15M trigger, skipping")
            return None

        # Build trade plan
        current_price = m15_df["close"].iloc[-1]
        swing_high, swing_low = get_swing_levels(m15_df, lookback=20)

        # ATR-based dynamic stop — uses 1.5x ATR as minimum stop distance
        atr = calculate_atr(m15_df)
        atr_stop_distance = atr * 1.5

        if direction == "long":
            entry = current_price
            swing_stop = swing_low
            atr_stop = entry - atr_stop_distance
            stop = min(swing_stop, atr_stop)  # use the wider stop
            target1 = entry + (entry - stop) * 2
            target2 = entry + (entry - stop) * 3
        else:
            entry = current_price
            swing_stop = swing_high
            atr_stop = entry + atr_stop_distance
            stop = max(swing_stop, atr_stop)  # use the wider stop
            target1 = entry - (stop - entry) * 2
            target2 = entry - (stop - entry) * 3

        if stop is None or entry == stop:
            log(f"{ticker} — invalid stop level, skipping")
            return None

        rr = abs(target1 - entry) / abs(entry - stop)
        if rr < 2:
            log(f"{ticker} — R:R below 2:1, skipping")
            return None

        size = get_position_size(equity, RISK_PCT, entry, stop)
        risk_dollars = round(equity * RISK_PCT, 2)

        setup = {
            "ticker": ticker,
            "direction": direction.upper(),
            "entry": round(entry, 2),
            "stop": round(stop, 2),
            "target1": round(target1, 2),
            "target2": round(target2, 2),
            "risk_dollars": risk_dollars,
            "position_size": size,
            "rr": round(rr, 2),
            "trigger_type": trigger_type,
            "daily_bias": daily_bias,
            "h1_structure": h1_structure,
            "confidence": "High" if rr >= 3 else "Medium",
            "atr": round(float(atr), 4),
            "timestamp": datetime.now().isoformat()
        }

        return setup

    except Exception as e:
        log(f"{ticker} — ERROR: {e}")
        return None

def print_setup(s):
    print(f"""
╔══════════════════════════════════════════╗
  SETUP FOUND: {s['ticker']} {s['direction']}
══════════════════════════════════════════
  Entry:       ${s['entry']}
  Stop:        ${s['stop']}
  Target 1:    ${s['target1']}  (2R)
  Target 2:    ${s['target2']}  (3R)
  Risk:        ${s['risk_dollars']}
  Size:        {s['position_size']} shares
  R:R:         {s['rr']}:1
  Trigger:     {s['trigger_type']}
  Confidence:  {s['confidence']}
  Daily Bias:  {s['daily_bias']}
  1H Structure:{s['h1_structure']}
╚══════════════════════════════════════════╝
""")

def save_setup(setup):
    date_str = datetime.now().strftime("%Y-%m-%d")
    log_file = os.path.join(LOG_DIR, f"setups_{date_str}.json")

    existing = []
    if os.path.exists(log_file):
        with open(log_file, "r") as f:
            existing = json.load(f)

    existing.append(setup)
    with open(log_file, "w") as f:
        json.dump(existing, f, indent=2)

    if setup["confidence"] == "High":
        alert_file = os.path.join(ALERT_DIR, "priority.log")
        with open(alert_file, "a") as f:
            f.write(f"[{setup['timestamp']}] {setup['ticker']} {setup['direction']} — R:R {setup['rr']}:1\n")

    # Send email for ALL setups (High and Medium)
    send_email_alert(setup)

def run_scan():
    log("━━━ Scan starting ━━━")
    
    if not is_market_open():
        log("Market closed — skipping scan")
        return

    if is_halted(DAILY_LOSS_LIMIT):
        log("⚠️  HALTED — daily loss limit reached. No scanning.")
        return

    if is_halted(DAILY_LOSS_LIMIT):
        log("⚠️  HALTED — daily loss limit reached. No scanning.")
        return

    equity = get_equity()
    log(f"Account equity: ${equity:,.2f} | Risk per trade: ${round(equity * RISK_PCT, 2)}")

    setups = []
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = {executor.submit(analyze, ticker, equity): ticker for ticker in WATCHLIST}
        for future in futures:
            result = future.result()
            if result:
                setups.append(result)

    if not setups:
        log("Scan complete — no setups found")
        return

    for setup in setups:
        print_setup(setup)
        save_setup(setup)

def main():
    log("Trading Scanner started")
    log(f"Watchlist: {', '.join(WATCHLIST)}")

    while True:
        run_scan()
        # Sleep until next minute boundary
        now = datetime.now()
        sleep_secs = 60 - now.second
        log(f"Next scan in {sleep_secs}s...")
        time.sleep(sleep_secs)

if __name__ == "__main__":
    main()