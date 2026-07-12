import os
from dotenv import load_dotenv
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import GetAssetsRequest

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

trading_client = TradingClient(
    api_key=os.getenv("ALPACA_API_KEY"),
    secret_key=os.getenv("ALPACA_SECRET_KEY"),
    paper=True
)

def get_account():
    return trading_client.get_account()

def get_equity():
    account = get_account()
    return float(account.equity)

def get_risk_amount(risk_pct=0.02):
    """Returns dollar amount to risk per trade (default 2%)"""
    equity = get_equity()
    return round(equity * risk_pct, 2)

def get_position_size(equity, risk_pct, entry, stop):
    """
    Calculate share count based on risk.
    risk_pct: 0.02 for 2%
    entry/stop: price levels
    """
    risk_dollars = equity * risk_pct
    risk_per_share = abs(entry - stop)
    if risk_per_share == 0:
        return 0
    return int(risk_dollars / risk_per_share)

def is_halted(daily_loss_limit=0.06):
    """Returns True if daily loss exceeds 6% of starting equity"""
    account = get_account()
    equity = float(account.equity)
    last_equity = float(account.last_equity)
    daily_loss = (last_equity - equity) / last_equity
    return daily_loss >= daily_loss_limit