# Time the Market - Stock Analysis Tool

A Python tool for analyzing stock market data by calculating returns after skipping the best and worst performing periods. This tool helps understand the impact of market timing strategies by removing extreme market movements.

## Features

- **Multiple Time Periods**: Analyze daily, monthly, and yearly returns
- **Flexible Input**: Support for separate price/dividend files or pre-processed files
- **Percentage-based Filtering**: Skip a percentage of best/worst periods
- **Fixed Number Filtering**: Skip a specific number of best/worst periods
- **Date Range Filtering**: Analyze specific time periods with start/end years
- **Dividend Support**: Include dividend adjustments in calculations
- **Colored Output**: Green for annualized returns, orange for accumulated returns
- **Comprehensive Statistics**: Detailed breakdown of skipped periods

## Installation

No external dependencies required. Uses only Python standard library:

```bash
python time-the-market.py --help
```

## Basic Usage

### Using Pre-processed Data (Recommended)

```bash
# Skip only the best 0.5% of days
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv -bdp 0.5

# Skip only the worst 0.5% of days
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv -wdp 0.5
```

### Using Separate Files

```bash
# Skip only the best 0.5% of days
python time-the-market.py --input-file-no-dividends sp500-no-dividend.csv --dividend-file sp500-dividends.csv -bdp 0.5

# Skip only the worst 0.5% of days
python time-the-market.py --input-file-no-dividends sp500-no-dividend.csv --dividend-file sp500-dividends.csv -wdp 0.5
```

## Command Line Arguments

### Input Options
- `--input-file-with-dividends`: CSV file with dividends already applied (default: sp500-with-dividends.csv)
- `--input-file-no-dividends`: CSV file without dividends
- `--dividend-file`: Separate dividend CSV file
- `--start-year`: Start year for analysis (ignore data before this year)
- `--end-year`: End year for analysis (ignore data after this year)

### Fixed Number Skipping
- `-bd, --skip-best-day`: Number of best performing days to skip
- `-wd, --skip-worst-day`: Number of worst performing days to skip
- `-bm, --skip-best-month`: Number of best performing months to skip
- `-wm, --skip-worst-month`: Number of worst performing months to skip
- `-by, --skip-best-year`: Number of best performing years to skip
- `-wy, --skip-worst-year`: Number of worst performing years to skip

### Percentage-based Skipping
- `-bdp, --skip-best-day-percent`: Percentage of best performing days to skip
- `-wdp, --skip-worst-day-percent`: Percentage of worst performing days to skip
- `-bmp, --skip-best-month-percent`: Percentage of best performing months to skip
- `-wmp, --skip-worst-month-percent`: Percentage of worst performing months to skip
- `-byp, --skip-best-year-percent`: Percentage of best performing years to skip
- `-wyp, --skip-worst-year-percent`: Percentage of worst performing years to skip

### Month return thresholds (3rd Friday month start)
These options use a separate monthly return definition: each month’s level is the **adjusted close on the third Friday** of that calendar month. If that date has no row in your data (e.g. market holiday), the **previous calendar day** is used; if that also has no quote, the next trading day **on or after** that Friday within the same month is used. The monthly return is the percentage change from the **prior month’s** anchor to the **current month’s** anchor.

- `-bmpct PCT, --skip-best-month-pct-threshold`: Skip every month whose gain vs the prior month’s anchor is **strictly greater than** `PCT` (e.g. `-bmpct 5` skips months with more than 5% gain).
- `-wmpct PCT, --skip-worst-month-pct-threshold`: Skip every month whose loss vs the prior month’s anchor is **strictly worse than** `-PCT` (e.g. `-wmpct 5` skips months with a return below -5%).

### Output Options
- `--output-file-with-dividends`: Save dividend-adjusted data to CSV file

## Sample Output

### Example: Skip 0.5% Best Days Only

```bash
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv -bdp 0.5
```

**Output:**
```
Loading data with dividends from sp500-with-dividends.csv...
Loaded 24128 data points from 1927-12-30 to 2024-01-19
Data already includes dividends (final price: $6972.65)
Calculating daily returns...
Calculating monthly returns...
Calculating yearly returns...
Percentage-based day calculations:
  Best days: 0 (fixed) + 121 (0.5% of 24128 days) = 121
Original annualized return: 6.41%
Original accumulated return: 389.6x
Skipping 121 best days and 0 worst days...
Annualized return after skipping best/worst days: 1.55%
Annualized return difference: -4.86%
Accumulated return after skipping best/worst days: 3.4x
Accumulated return difference: -386.2x

Statistics:
  Original data points: 24128
  Data points after filtering: 24007
  Days removed: 121
  Percentage of days skipped: 0.50%

Best 121 days skipped (sorted by absolute value):
  1929-10-30: 11.43%
  1933-03-15: 8.08%
  1929-11-14: 8.05%
  1931-06-22: 8.01%
  1931-10-06: 7.92%
  1932-09-21: 6.77%
  1931-01-08: 6.08%
  1929-10-07: 5.85%
  1931-10-08: 5.70%
  1931-06-03: 5.63%
  ... and 111 more days
```

### Example: Skip 0.5% Worst Days Only

```bash
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv -wdp 0.5
```

**Output:**
```
Loading data with dividends from sp500-with-dividends.csv...
Loaded 24128 data points from 1927-12-30 to 2024-01-19
Data already includes dividends (final price: $6972.65)
Calculating daily returns...
Calculating monthly returns...
Calculating yearly returns...
Percentage-based day calculations:
  Worst days: 0 (fixed) + 121 (0.5% of 24128 days) = 121
Original annualized return: 6.41%
Original accumulated return: 389.6x
Skipping 0 best days and 121 worst days...
Annualized return after skipping best/worst days: 11.83%
Annualized return difference: +5.42%
Accumulated return after skipping best/worst days: 46137.6x
Accumulated return difference: +45748.0x

Statistics:
  Original data points: 24128
  Data points after filtering: 24007
  Days removed: 121
  Percentage of days skipped: 0.50%

Worst 121 days skipped (sorted by absolute value):
  1929-10-28: -12.03%
  1929-10-29: -9.35%
  1929-11-06: -9.13%
  1987-10-19: -8.42%
  2020-03-16: -7.24%
  1930-06-16: -6.82%
  1931-10-05: -6.01%
  2020-03-12: -5.77%
  1929-11-11: -5.70%
  1933-07-20: -5.69%
  ... and 111 more days
```

## Usage Examples

### 1. Analyze Recent Market Performance (2000 onwards)

```bash
# Skip only the worst 1% of days in recent markets
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv --start-year 2000 -wdp 1
```

### 2. Compare Different Decades

```bash
# 1980s - Skip worst 0.5% of days
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv --start-year 1980 --end-year 1989 -wdp 0.5

# 1990s - Skip best 0.5% of days
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv --start-year 1990 --end-year 1999 -bdp 0.5

# 2000s - Skip worst 0.5% of days
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv --start-year 2000 --end-year 2009 -wdp 0.5
```

### 3. Skip Best/Worst Months

```bash
# Skip only the worst 3 months
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv -wm 3

# Skip only the best 3 months
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv -bm 3
```

### 4. Skip Best/Worst Years

```bash
# Skip only the worst 5 years
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv -wy 5

# Skip only the best 5 years
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv -by 5
```

### 5. Combine Fixed Numbers and Percentages

```bash
# Skip best 5 days + best 0.1% of days
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv -bd 5 -bdp 0.1

# Skip worst 3 days + worst 0.1% of days
python time-the-market.py --input-file-with-dividends sp500-with-dividends.csv -wd 3 -wdp 0.1
```

## Data Format

### Price Data CSV
```csv
Date,Adj Close
1927-12-30,17.85
1928-01-03,17.95
...
```

### Dividend Data CSV
```csv
1927-12-30,0.02
1928-01-03,0.02
...
```

## Key Insights

### Market Timing Impact

The tool reveals how much market timing strategies can affect returns:

- **Skipping 0.5% best days only**: -4.86% annualized return (missing gains)
- **Skipping 0.5% worst days only**: +5.42% annualized return improvement
- **Skipping 1% worst days only**: +10.84% annualized return improvement
- **Skipping 5% worst days only**: +54.2% annualized return improvement

### Historical Extreme Events

The analysis highlights significant market events:

- **1929 Crash**: Multiple extreme days in October 1929
- **1987 Crash**: October 19, 1987 (-8.42%)
- **2020 COVID Crash**: March 2020 with multiple extreme days
- **Great Depression**: 1931-1932 with extreme monthly moves

### Return Metrics

- **Annualized Return**: Compound annual growth rate (CAGR)
- **Accumulated Return**: Total return as a multiplier (e.g., 389.6x means $1 becomes $389.60)
- **Difference**: Impact of skipping extreme periods

## Color Coding

- **Green**: Annualized return values
- **Orange**: Accumulated return values (multiplier format)

## Limitations

- Assumes dividend reinvestment
- Historical data may not predict future performance
- Market timing strategies may not be consistently achievable
- Transaction costs and taxes not included

## Contributing

Feel free to submit issues and enhancement requests!

## License

This tool is provided for educational and research purposes.
