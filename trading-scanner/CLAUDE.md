# Trading Scanner Agent — System Context

## Project Overview
This is a live intraday trading opportunity scanner that runs every minute,
scanning a watchlist of stocks for high-probability setups using a 3-step
multi-timeframe confirmation process.

## Folder Structure
trading-scanner/

├── scanner.py              # Main loop — runs every minute

├── CLAUDE.md               # This file — Claude Code context

├── .env                    # API keys (never edit or expose)

├── clients/

│   ├── polygon_client.py   # Data fetching via yfinance

│   └── alpaca_client.py    # Account equity, position sizing, halt check

├── utils/

│   ├── structure_utils.py  # Daily bias, BOS/CHOCH, swing levels

│   ├── fvg_utils.py        # Fair Value Gap detection

│   └── liquidity_utils.py  # Liquidity sweep, Order Block detection

├── logs/                   # Daily JSON logs of all setups found

└── alerts/                 # priority.log for High confidence setups
## Trading Methodology

### 3-Step Multi-Timeframe Confirmation
1. **Daily** — Trend bias (bullish/bearish/neutral). Skip if neutral.
2. **1H** — BOS or CHOCH confirmation aligned with daily bias.
3. **15M** — Trigger via FVG tap, liquidity sweep, or order block tap.

All 3 must align to generate a setup.

### Risk Rules
- Risk per trade: 2% of account equity
- Daily loss limit: 6% — scanner halts if breached
- Minimum R:R: 2:1 (prefer 3:1)
- Stop: below/above nearest swing low/high
- Targets: 2R and 3R from entry

### Watchlist
AAPL, NVDA, TSLA, AMD, SPY, QQQ

## Data Sources
- **Price data**: yfinance (free, no API key needed)
  - Daily: 30 day history, 1d interval
  - 1H: 10 day history, 1h interval
  - 15M: 5 day history, 15m interval
- **Account data**: Alpaca Paper Trading API

## How the Scanner Works
1. Checks if daily loss limit is hit (halts if so)
2. Fetches account equity from Alpaca
3. For each ticker sequentially:
   - Fetches Daily, 1H, 15M bars via yfinance
   - Runs daily bias → 1H structure → 15M trigger checks
   - If all pass: builds trade plan with entry/stop/targets/size
4. Logs setups to logs/setups_YYYY-MM-DD.json
5. High confidence setups also written to alerts/priority.log
6. Sleeps until next minute boundary

## Output Format
When a setup is found, it prints:
- Ticker, direction (LONG/SHORT)
- Entry, Stop, Target 1 (2R), Target 2 (3R)
- Risk in dollars, position size in shares
- Trigger type (FVG / Liquidity Sweep / Order Block)
- Confidence (High = 3R+, Medium = 2R)

## How to Run
```powershell
cd C:\Users\jeeva\.vscode\trading-scanner
python scanner.py
```

## Common Tasks for Claude Code
- "Add [TICKER] to the watchlist" → edit WATCHLIST in scanner.py
- "Why did [TICKER] get skipped?" → check logs or re-run analyze()
- "Backtest the FVG signal on AAPL" → use get_15m() + detect_fvg()
- "Explain this setup" → parse the setup dict and describe in plain English
- "Add volume confirmation" → edit structure_utils.py or fvg_utils.py
- "Show me today's setups" → read logs/setups_YYYY-MM-DD.json

## Important Rules
- Never expose or hardcode API keys
- Never take trades mid-range — entries at structure only
- Never generate a setup with R:R below 2:1
- Always check is_halted() before scanning
- Do not chase — if price moved >0.5% past entry zone, skip