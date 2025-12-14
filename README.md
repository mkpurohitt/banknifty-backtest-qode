# Bank Nifty 9:20 Short Strangle Backtest

## Project Overview
This project implements a systematic algorithmic trading strategy on the Bank Nifty index. It processes high-frequency options data (1-minute intervals) to simulate a "Short Strangle" strategy executed daily at 09:20 AM.

## Strategy Logic
* **Instrument:** Bank Nifty Weekly Options.
* **Entry:** Daily at 09:20 AM.
* **Legs:** Sell 1 CE and 1 PE closest to ₹50 premium.
* **Stop Loss:** 50% per leg (Vectorized check on 'High' prices).
* **Exit:** SL hit or Market Close (15:20 PM).

## Performance
* **Execution Speed:** Processes 1 year of 1-min data (~4 million rows) in under 20 seconds.
* **Tech Stack:** Python, Pandas (Vectorized), NumPy, Matplotlib.

## Files
* `assignment.py`: Main backtesting engine and geneartes trade_sheet.csv and statistical_analysis.csv.
* `make_plots.py`: Generates equity curve and drawdown visualizations for backtesting excel file.
* `backtest sheet.xlsx`: first sheet serves the guide 
                         second sheet are trade logs
                         third sheet serves the stastical analysis.
