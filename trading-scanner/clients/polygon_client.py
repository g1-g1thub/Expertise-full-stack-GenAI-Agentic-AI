import warnings
warnings.filterwarnings("ignore")
import yfinance as yf
import pandas as pd

def get_bars(ticker, interval, period):
    try:
        df = yf.download(ticker, interval=interval, period=period, 
                        progress=False, auto_adjust=True)
        if df is None or df.empty:
            return None
        # Flatten MultiIndex columns
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [col[0].lower() for col in df.columns]
        else:
            df.columns = [col.lower() for col in df.columns]
        df.index.name = "time"
        return df
    except Exception as e:
        print(f"  yfinance error for {ticker}: {e}")
        return None

def get_daily(ticker):
    return get_bars(ticker, "1d", "30d")

def get_1h(ticker):
    return get_bars(ticker, "1h", "10d")

def get_15m(ticker):
    return get_bars(ticker, "15m", "5d")