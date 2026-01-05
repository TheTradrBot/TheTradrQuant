#!/usr/bin/env python3
"""
Download OHLCV data via MT5 for all 37 assets to Desktop.

Period: 2014-01-01 to 2026-01-05
Timeframes: H1, H4, D1, W1, MN
Assets: All 37 (28 FX + 2 metals + 3 indices + 4 crypto)

Output: C:\Users\[username]\Desktop\mt5_data\

This script must run on Windows with MetaTrader5 terminal open.
"""

import os
import sys
import time
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass

# Try to import MT5
try:
    import MetaTrader5 as mt5
    MT5_AVAILABLE = True
except ImportError:
    print("❌ MetaTrader5 library not available")
    print("   Install with: pip install MetaTrader5")
    print("   Note: Only works on Windows with MT5 terminal open")
    MT5_AVAILABLE = False
    sys.exit(1)

# MT5 Config
MT5_SERVER = os.getenv("MT5_SERVER", "FOREX.comGlobal-Demo")
MT5_LOGIN = int(os.getenv("MT5_LOGIN", "0"))
MT5_PASSWORD = os.getenv("MT5_PASSWORD", "")

# Output to Desktop
OUTPUT_DIR = Path.home() / "Desktop" / "mt5_data"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Data range: 2014-2026
START_DATE = datetime(2014, 1, 1)
END_DATE = datetime(2026, 1, 5)

# 37 assets: 28 FX + 2 metals + 3 indices + 4 crypto
ALL_ASSETS = [
    # 28 FX pairs
    "EUR_USD", "GBP_USD", "USD_JPY", "USD_CHF", "USD_CAD", "AUD_USD", "NZD_USD",
    "EUR_GBP", "EUR_JPY", "EUR_CHF", "EUR_AUD", "EUR_CAD", "EUR_NZD",
    "GBP_JPY", "GBP_CHF", "GBP_AUD", "GBP_CAD", "GBP_NZD",
    "AUD_JPY", "AUD_CHF", "AUD_CAD", "AUD_NZD",
    "NZD_JPY", "NZD_CHF", "NZD_CAD", "CAD_JPY", "CAD_CHF", "CHF_JPY",
    
    # 2 Metals
    "XAU_USD", "XAG_USD",
    
    # 3 Indices
    "SPX500_USD", "NAS100_USD", "UK100_USD",
    
    # 4 Crypto
    "BTC_USD", "ETH_USD",
]

# Map internal symbols to MT5 broker symbols
MT5_SYMBOL_MAP = {
    # FX
    "EUR_USD": "EURUSD", "GBP_USD": "GBPUSD", "USD_JPY": "USDJPY", "USD_CHF": "USDCHF",
    "USD_CAD": "USDCAD", "AUD_USD": "AUDUSD", "NZD_USD": "NZDUSD", "EUR_GBP": "EURGBP",
    "EUR_JPY": "EURJPY", "EUR_CHF": "EURCHF", "EUR_AUD": "EURAUD", "EUR_CAD": "EURCAD",
    "EUR_NZD": "EURNZD", "GBP_JPY": "GBPJPY", "GBP_CHF": "GBPCHF", "GBP_AUD": "GBPAUD",
    "GBP_CAD": "GBPCAD", "GBP_NZD": "GBPNZD", "AUD_JPY": "AUDJPY", "AUD_CHF": "AUDCHF",
    "AUD_CAD": "AUDCAD", "AUD_NZD": "AUDNZD", "NZD_JPY": "NZDJPY", "NZD_CHF": "NZDCHF",
    "NZD_CAD": "NZDCAD", "CAD_JPY": "CADJPY", "CAD_CHF": "CADCHF", "CHF_JPY": "CHFJPY",
    
    # Metals
    "XAU_USD": "XAUUSD", "XAG_USD": "XAGUSD",
    
    # Indices
    "SPX500_USD": "US500", "NAS100_USD": "US100", "UK100_USD": "UK100",
    
    # Crypto
    "BTC_USD": "BTCUSD", "ETH_USD": "ETHUSD",
}

# Timeframes: H1, H4, D1, W1, MN
TIMEFRAMES = ["H1", "H4", "D1", "W1", "MN"]

TIMEFRAME_MAP = {
    "H1": mt5.TIMEFRAME_H1,
    "H4": mt5.TIMEFRAME_H4,
    "D1": mt5.TIMEFRAME_D1,
    "W1": mt5.TIMEFRAME_W1,
    "MN": mt5.TIMEFRAME_MN1,
}


def connect_mt5() -> bool:
    """Connect to MT5."""
    print(f"🔗 Connecting to {MT5_SERVER}...")
    
    if not mt5.initialize(server=MT5_SERVER, login=MT5_LOGIN, password=MT5_PASSWORD):
        print(f"❌ Connection failed: {mt5.last_error()}")
        return False
    
    print(f"✅ Connected to {MT5_SERVER}")
    account = mt5.account_info()
    if account:
        print(f"   Account: {account.login} | Balance: {account.balance} USD")
    
    return True


def download_timeframe_data(mt5_symbol: str, timeframe: str, count: int = 10000) -> Optional[pd.DataFrame]:
    """Download candles from MT5 using copy_rates_range."""
    tf = TIMEFRAME_MAP.get(timeframe)
    if tf is None:
        return None
    
    try:
        # Use copy_rates_range to get data for specific date range
        rates = mt5.copy_rates_range(mt5_symbol, tf, START_DATE, END_DATE)
        
        if rates is None or len(rates) == 0:
            return None
        
        # Convert to DataFrame
        rows = []
        for rate in rates:
            rows.append({
                "timestamp": datetime.fromtimestamp(rate[0]),
                "open": rate[1],
                "high": rate[2],
                "low": rate[3],
                "close": rate[4],
                "volume": int(rate[5])
            })
        
        df = pd.DataFrame(rows)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp').reset_index(drop=True)
        
        return df
    
    except Exception as e:
        return None


def save_csv(internal_symbol: str, timeframe: str, df: pd.DataFrame) -> bool:
    """Save DataFrame to CSV."""
    if df is None or len(df) == 0:
        return False
    
    try:
        # Remove underscore from internal symbol for filename
        symbol_name = internal_symbol.replace("_", "")
        csv_name = f"{symbol_name}_{timeframe}_2014_2026.csv"
        csv_path = OUTPUT_DIR / csv_name
        
        df.to_csv(csv_path, index=False)
        return True
    except Exception as e:
        return False


def download_symbol(internal_symbol: str) -> Dict[str, int]:
    """Download all timeframes for a symbol."""
    print(f"\n📊 {internal_symbol}")
    
    mt5_symbol = MT5_SYMBOL_MAP.get(internal_symbol)
    if not mt5_symbol:
        print(f"  ⚠️  No MT5 mapping")
        return {}
    
    # Check if symbol exists in MT5
    symbol_info = mt5.symbol_info(mt5_symbol)
    if symbol_info is None:
        print(f"  ❌ Symbol not found in MT5: {mt5_symbol}")
        return {}
    
    results = {}
    
    for timeframe in TIMEFRAMES:
        print(f"  {timeframe:3} → ", end="", flush=True)
        
        df = download_timeframe_data(mt5_symbol, timeframe)
        
        if df is not None and len(df) > 0:
            if save_csv(internal_symbol, timeframe, df):
                results[timeframe] = len(df)
                last_date = df['timestamp'].max()
                print(f"✅ {len(df):6} candles | {last_date.date()}")
            else:
                print("❌ Save failed")
        else:
            print("⚠️  No data")
        
        time.sleep(0.2)  # Rate limit
    
    return results


def main():
    if not MT5_AVAILABLE:
        sys.exit(1)
    
    print("=" * 80)
    print("MT5 DATA DOWNLOAD - 37 Assets to Desktop")
    print("=" * 80)
    
    # Check credentials
    if not MT5_LOGIN or not MT5_PASSWORD:
        print("❌ MT5_LOGIN or MT5_PASSWORD not set in .env")
        sys.exit(1)
    
    # Connect
    if not connect_mt5():
        sys.exit(1)
    
    print(f"\n📅 Period: {START_DATE.date()} to {END_DATE.date()}")
    print(f"📁 Output: {OUTPUT_DIR}")
    print(f"📊 Assets: {len(ALL_ASSETS)}")
    print(f"⏱️  Timeframes: {', '.join(TIMEFRAMES)}")
    
    print("\n" + "=" * 80)
    print("DOWNLOADING...")
    print("=" * 80)
    
    total_rows = 0
    success_count = 0
    failed = []
    
    for i, symbol in enumerate(ALL_ASSETS, 1):
        try:
            results = download_symbol(symbol)
            if results:
                success_count += 1
                total_rows += sum(results.values())
            else:
                failed.append(symbol)
        except Exception as e:
            print(f"  ❌ Exception: {e}")
            failed.append(symbol)
        
        # Progress
        print(f"  [{i}/{len(ALL_ASSETS)}]")
    
    # Cleanup
    mt5.shutdown()
    
    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"✅ Downloaded: {success_count}/{len(ALL_ASSETS)} assets")
    print(f"❌ Failed: {len(failed)}")
    print(f"📊 Total candles: {total_rows:,}")
    print(f"💾 Saved to: {OUTPUT_DIR}")
    
    if failed:
        print(f"\n⚠️  Failed symbols (not available in MT5):")
        for s in failed:
            print(f"  - {s}")
    
    print(f"\n✅ Done! Files are ready on Desktop.")


if __name__ == "__main__":
    main()
