import pandas as pd
import numpy as np
import datetime
import time


start_time = time.time()
print("--- Starting Backtest ---")

# Configuration
SPOT_FILE = 'BANKNIFTY_SPOT.csv'
OPT_FILE = 'Options_data_2023.csv'
TARGET_PREMIUM = 50.0
SL_PCT = 0.50
LOT_SIZE = 15
QUANTITY = 1 * LOT_SIZE
INITIAL_CAPITAL = 100000.0 # capital set as 1 lakh to calculate figures
#data loading from excel files
print(f"[{time.time() - start_time:.2f}s] Loading data...")
#loading spot data
spot_df = pd.read_csv(SPOT_FILE)
date_col = 'ts' if 'ts' in spot_df.columns else 'date'
spot_df['datetime'] = pd.to_datetime(spot_df[date_col], dayfirst=True, errors='coerce')
spot_df = spot_df.dropna(subset=['datetime']).set_index('datetime').sort_index()

#loading options data 
opt_df = pd.read_csv(OPT_FILE, dtype={
    'Ticker': 'str', 'Call/Put': 'category', 'Open': 'float32', 
    'High': 'float32', 'Low': 'float32', 'Close': 'float32'
})

print(f"[{time.time() - start_time:.2f}s] Parsing dates (this might take a moment)...")
opt_df['datetime'] = pd.to_datetime(opt_df['Date'].astype(str) + ' ' + opt_df['Time'].astype(str), dayfirst=True, errors='coerce')

opt_df = opt_df.dropna(subset=['datetime'])
opt_df.sort_values(['datetime', 'Ticker'], inplace=True)
opt_df['Date_Str'] = opt_df['datetime'].dt.strftime('%Y-%m-%d')

print(f"[{time.time() - start_time:.2f}s] Data loaded & Sorted. Rows: {len(opt_df)}")

if len(opt_df) == 0:
    print("ERROR: No data loaded. Please check your CSV date format.")
    exit()
#backtest engine by groupby
print(f"[{time.time() - start_time:.2f}s] Processing trades...")

trades = []
current_capital = INITIAL_CAPITAL

daily_groups = opt_df.groupby('Date_Str', sort=False)

for date_str, day_data in daily_groups:
    
    # We look for any time that contains 09:20 
    entry_candidates = day_data[day_data['Time'].astype(str).str.contains('9:20')]
    
    if entry_candidates.empty:
        
        entry_candidates = day_data[day_data['Time'].astype(str).str.contains('09:20')]
        if entry_candidates.empty:
            continue

    #Strike Selection
    ce_opts = entry_candidates[entry_candidates['Call/Put'] == 'CE']
    pe_opts = entry_candidates[entry_candidates['Call/Put'] == 'PE']

    if ce_opts.empty or pe_opts.empty:
        continue

    #Find closest to 50
    selected_ce = ce_opts.loc[(ce_opts['Close'] - TARGET_PREMIUM).abs().idxmin()]
    selected_pe = pe_opts.loc[(pe_opts['Close'] - TARGET_PREMIUM).abs().idxmin()]
    
    legs = [selected_ce, selected_pe]
    
    for leg in legs:
        ticker = leg['Ticker']
        entry_price = float(leg['Close'])
        opt_type = leg['Call/Put']
        
        stop_loss_price = entry_price * (1 + SL_PCT)
        
        entry_dt = leg['datetime']
        ticker_data = day_data[(day_data['Ticker'] == ticker) & 
                               (day_data['datetime'] > entry_dt)]
        
        if ticker_data.empty:
            continue

        #Check Exit (Vectorized)
        sl_hit_mask = ticker_data['High'] >= stop_loss_price
        
        exit_time = "15:20:00"
        exit_price = 0.0
        exit_date = date_str
        
        if sl_hit_mask.any():
            # SL Hit
            first_hit_idx = sl_hit_mask.idxmax()
            row_hit = ticker_data.loc[first_hit_idx]
            exit_time = row_hit['Time']
            exit_price = stop_loss_price
        else:
            # Time Exit (Look for 15:20)
            exit_rows = ticker_data[ticker_data['Time'].astype(str).str.contains('15:20')]
            if not exit_rows.empty:
                exit_price = float(exit_rows.iloc[0]['Close'])
            else:
                exit_price = float(ticker_data.iloc[-1]['Close'])
                exit_time = ticker_data.iloc[-1]['Time']

        #Calculations
        gross_pnl = (entry_price - exit_price) * QUANTITY
        pnl_pct = (gross_pnl / (entry_price * QUANTITY)) * 100 if entry_price > 0 else 0
        current_capital += gross_pnl

        try:
            lookup_ts = pd.to_datetime(f"{date_str} 09:20:00", dayfirst=True)
            if not spot_df.empty:
                idx_loc = spot_df.index.get_indexer([lookup_ts], method='nearest')[0]
                if idx_loc != -1:
                    bn_close = spot_df.iloc[idx_loc]['c']
                else:
                    bn_close = 0
            else:
                bn_close = 0
        except:
            bn_close = 0

        trades.append({
            "Ticker": ticker,
            "Option_Type": opt_type,
            "EntryDate": date_str,
            "EntryTime": "09:20:00",
            "EntryPrice": round(entry_price, 2),
            "ExitDate": exit_date,
            "ExitTime": exit_time,
            "ExitPrice": round(exit_price, 2),
            "Banknifty_Close": bn_close,
            "LotSize": LOT_SIZE,
            "Quantity": QUANTITY,
            "EntryValue": round(entry_price * QUANTITY, 2),
            "ExitValue": round(exit_price * QUANTITY, 2),
            "Gross PnL": round(gross_pnl, 2),
            "PnL%": f"{round(pnl_pct, 1)}%",
            "Cumulative PnL": round(current_capital - INITIAL_CAPITAL, 2),
            "AvailableCap": round(current_capital, 2)
        })

print(f"[{time.time() - start_time:.2f}s] Backtest loop finished.")

#OUTPUTS

if not trades:
    print("No trades were generated. Check if 09:20 timestamps exist in your data.")
else:
    trade_df = pd.DataFrame(trades)
    trade_df.to_csv('trade_sheet.csv', index=False)

    # Stats Calculation
    daily_pnl = trade_df.groupby('EntryDate')['Gross PnL'].sum()
    cumulative_pnl = daily_pnl.cumsum()
    nav_curve = INITIAL_CAPITAL + cumulative_pnl

    # Drawdown
    running_peak = nav_curve.cummax()
    drawdown = (nav_curve - running_peak) / running_peak
    max_dd = drawdown.min() * 100

    # CAGR
    days = (pd.to_datetime(trade_df['EntryDate'].max()) - 
            pd.to_datetime(trade_df['EntryDate'].min())).days
    total_ret = (nav_curve.iloc[-1] / INITIAL_CAPITAL) - 1
    cagr = ((1 + total_ret) ** (365 / max(days, 1)) - 1) * 100

    # Monthly PnL
    daily_pnl.index = pd.to_datetime(daily_pnl.index)
    monthly_pnl = daily_pnl.resample('ME').sum()
    monthly_df = monthly_pnl.reset_index()
    monthly_df.columns = ['Month', 'PnL']

    stats_data = {
        'Metric': ['CAGR', 'Max Drawdown', 'Total Trades', 'Final Capital'],
        'Value': [f"{cagr:.2f}%", f"{max_dd:.2f}%", len(trade_df), f"{current_capital:.2f}"]
    }

    with open('statistical_analysis.csv', 'w') as f:
        pd.DataFrame(stats_data).to_csv(f, index=False)
        f.write("\n\n")
        monthly_df.to_csv(f, index=False)

    total_time = time.time() - start_time
    print(f"[{total_time:.2f}s] Process Complete.")
    print(f"Total execution time: {total_time:.2f} seconds.")
    print("Files generated: 'trade_sheet.csv' and 'statistical_analysis.csv'")