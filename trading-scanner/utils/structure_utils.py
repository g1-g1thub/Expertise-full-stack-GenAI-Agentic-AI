import pandas as pd
import numpy as np

def calculate_ema(series, period):
    return series.ewm(span=period, adjust=False).mean()

def get_daily_bias(df):
    if df is None or len(df) < 20:
        return "neutral"

    df = df.tail(20).copy()
    highs = df["high"].values.tolist()
    lows = df["low"].values.tolist()

    # EMA filter — price must be above/below 20 EMA
    ema20 = calculate_ema(df["close"], 20)
    current_close = df["close"].iloc[-1]
    current_ema = ema20.iloc[-1]

    hh = highs[-1] > max(highs[:-1])
    hl = lows[-1] > min(lows[:-1])
    lh = highs[-1] < max(highs[:-1])
    ll = lows[-1] < min(lows[:-1])

    if hh and hl and current_close > current_ema:
        return "bullish"
    elif lh and ll and current_close < current_ema:
        return "bearish"
    else:
        return "neutral"

def detect_bos_choch(df, direction):
    if df is None or len(df) < 10:
        return "none"

    df = df.tail(48).copy()
    closes = df["close"].values.tolist()
    highs = df["high"].values.tolist()
    lows = df["low"].values.tolist()
    volumes = df["volume"].values.tolist()

    # Volume must be above 20-period average on break candle
    avg_volume = sum(volumes[-20:]) / 20

    if direction == "long":
        recent_high = max(highs[-10:-1])
        if closes[-1] > recent_high and volumes[-1] > avg_volume:
            return "confirmed_long"

    elif direction == "short":
        recent_low = min(lows[-10:-1])
        if closes[-1] < recent_low and volumes[-1] > avg_volume:
            return "confirmed_short"

    return "none"

def get_swing_levels(df, lookback=20):
    if df is None or len(df) < lookback:
        return None, None

    df = df.tail(lookback)
    swing_high = df["high"].max()
    swing_low = df["low"].min()
    return float(swing_high), float(swing_low)

def get_h1_structure(df, daily_bias):
    if daily_bias == "bullish":
        return detect_bos_choch(df, "long")
    elif daily_bias == "bearish":
        return detect_bos_choch(df, "short")
    return "none"

def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = delta.where(delta > 0, 0).rolling(window=period).mean()
    loss = -delta.where(delta < 0, 0).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def check_rsi_divergence(df, direction):
    """
    Checks for RSI divergence on 1H.
    Bullish divergence: price making lower lows but RSI making higher lows.
    Bearish divergence: price making higher highs but RSI making lower highs.
    """
    if df is None or len(df) < 20:
        return False

    df = df.tail(30).copy()
    rsi = calculate_rsi(df["close"])

    if direction == "long":
        price_ll = df["low"].iloc[-1] < df["low"].iloc[-10]
        rsi_hl = rsi.iloc[-1] > rsi.iloc[-10]
        return price_ll and rsi_hl

    elif direction == "short":
        price_hh = df["high"].iloc[-1] > df["high"].iloc[-10]
        rsi_lh = rsi.iloc[-1] < rsi.iloc[-10]
        return price_hh and rsi_lh

    return False