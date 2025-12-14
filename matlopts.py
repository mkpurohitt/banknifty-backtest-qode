import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv('trade_sheet.csv')
df['EntryDate'] = pd.to_datetime(df['EntryDate'])

# Re-calculate Curve for Plotting
daily_pnl = df.groupby('EntryDate')['Gross PnL'].sum()
cumulative_pnl = daily_pnl.cumsum()
initial_capital = 100000
nav_curve = initial_capital + cumulative_pnl

running_peak = nav_curve.cummax()
drawdown_pct = ((nav_curve - running_peak) / running_peak) * 100

#Plot 1 equity curve 
plt.figure(figsize=(10, 6))
plt.plot(nav_curve.index, nav_curve.values, color='green', linewidth=1.5)
plt.title('Strategy Equity Curve (Base 100k)', fontsize=14)
plt.xlabel('Date')
plt.ylabel('Capital')
plt.grid(True, linestyle='--', alpha=0.6)
plt.tight_layout()
plt.savefig('equity_curve.png')
print("Generated 'equity_curve.png'")

#Plot 2 drawdown
plt.figure(figsize=(10, 6))
plt.fill_between(drawdown_pct.index, drawdown_pct.values, color='red', alpha=0.3)
plt.plot(drawdown_pct.index, drawdown_pct.values, color='red', linewidth=1)
plt.title('Strategy Drawdown %', fontsize=14)
plt.xlabel('Date')
plt.ylabel('Drawdown %')
plt.grid(True, linestyle='--', alpha=0.6)
plt.tight_layout()
plt.savefig('drawdown.png')
print("Generated 'drawdown.png'")