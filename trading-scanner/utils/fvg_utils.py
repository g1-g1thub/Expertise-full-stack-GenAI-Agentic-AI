import pandas as pd

def detect_fvg(df, direction):
    """
    Detects Fair Value Gaps on 15M chart.
    A bullish FVG: candle[i-2].high < candle[i].low (gap up)
    A bearish FVG: candle[i-2].low > candle[i].high (gap down)
    Returns the most recent FVG zone or None.
    """
    if df is None or len(df) < 3:
        return None

    df = df.tail(96).reset_index()
    fvgs = []

    for i in range(2, len(df)):
        c0 = df.iloc[i - 2]  # two candles back
        c2 = df.iloc[i]      # current candle

        if direction == "long":
            # Bullish FVG: gap between c0 high and c2 low
            if c0["high"] < c2["low"]:
                fvgs.append({
                    "type": "bullish_fvg",
                    "top": c2["low"],
                    "bottom": c0["high"],
                    "time": c2["time"]
                })

        elif direction == "short":
            # Bearish FVG: gap between c0 low and c2 high
            if c0["low"] > c2["high"]:
                fvgs.append({
                    "type": "bearish_fvg",
                    "top": c0["low"],
                    "bottom": c2["high"],
                    "time": c2["time"]
                })

    if not fvgs:
        return None

    # Return the most recent FVG
    return fvgs[-1]

def price_in_fvg(current_price, fvg):
    """
    Checks if current price is inside an FVG zone (potential entry).
    """
    if fvg is None:
        return False
    return fvg["bottom"] <= current_price <= fvg["top"]

def get_m15_trigger(df, direction):
    """
    Wrapper: returns 'long_trigger', 'short_trigger', or 'none'
    based on whether price is currently tapping into an FVG.
    """
    if df is None or len(df) < 3:
        return "none"

    current_price = df["close"].iloc[-1]
    fvg = detect_fvg(df, direction)

    if fvg and price_in_fvg(current_price, fvg):
        return f"{direction}_trigger"

    return "none"