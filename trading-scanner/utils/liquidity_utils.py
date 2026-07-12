import pandas as pd

def detect_liquidity_sweep(df, direction):
    """
    Detects a liquidity sweep on the 15M chart.
    Bullish sweep: price wicks below a recent swing low then closes back above it.
    Bearish sweep: price wicks above a recent swing high then closes back below it.
    Returns sweep info dict or None.
    """
    if df is None or len(df) < 10:
        return None

    df = df.tail(96).reset_index()
    lookback = 20  # candles to define the swing level

    for i in range(lookback, len(df)):
        window = df.iloc[i - lookback:i]
        current = df.iloc[i]

        if direction == "long":
            swing_low = window["low"].min()
            # Wick below swing low but close back above it
            if current["low"] < swing_low and current["close"] > swing_low:
                return {
                    "type": "bullish_sweep",
                    "swept_level": swing_low,
                    "wick_low": current["low"],
                    "close": current["close"],
                    "time": current["time"]
                }

        elif direction == "short":
            swing_high = window["high"].max()
            # Wick above swing high but close back below it
            if current["high"] > swing_high and current["close"] < swing_high:
                return {
                    "type": "bearish_sweep",
                    "swept_level": swing_high,
                    "wick_high": current["high"],
                    "close": current["close"],
                    "time": current["time"]
                }

    return None

def detect_order_block(df, direction):
    """
    Detects the most recent order block on the 15M chart.
    Bullish OB: last bearish candle before a strong bullish move.
    Bearish OB: last bullish candle before a strong bearish move.
    Returns OB zone dict or None.
    """
    if df is None or len(df) < 5:
        return None

    df = df.tail(96).reset_index()

    for i in range(3, len(df)):
        prev = df.iloc[i - 1]
        curr = df.iloc[i]

        if direction == "long":
            # Last red candle before a strong green candle
            prev_bearish = prev["close"] < prev["open"]
            curr_bullish = curr["close"] > curr["open"]
            strong_move = (curr["close"] - curr["open"]) > (prev["open"] - prev["close"]) * 1.5
            if prev_bearish and curr_bullish and strong_move:
                return {
                    "type": "bullish_ob",
                    "top": prev["open"],
                    "bottom": prev["close"],
                    "time": prev["time"]
                }

        elif direction == "short":
            # Last green candle before a strong red candle
            prev_bullish = prev["close"] > prev["open"]
            curr_bearish = curr["close"] < curr["open"]
            strong_move = (curr["open"] - curr["close"]) > (prev["close"] - prev["open"]) * 1.5
            if prev_bullish and curr_bearish and strong_move:
                return {
                    "type": "bearish_ob",
                    "top": prev["close"],
                    "bottom": prev["open"],
                    "time": prev["time"]
                }

    return None

def price_in_zone(current_price, zone):
    """
    Checks if current price is inside a sweep or OB zone.
    """
    if zone is None:
        return False
    return zone["bottom"] <= current_price <= zone["top"]

def get_liquidity_trigger(df, direction):
    """
    Wrapper: checks for sweep or OB tap as a trigger.
    Returns 'long_trigger', 'short_trigger', or 'none'.
    """
    if df is None:
        return "none"

    current_price = df["close"].iloc[-1]

    sweep = detect_liquidity_sweep(df, direction)
    if sweep:
        return f"{direction}_trigger"

    ob = detect_order_block(df, direction)
    if ob and price_in_zone(current_price, ob):
        return f"{direction}_trigger"

    return "none"