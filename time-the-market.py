#!/usr/bin/env python3
"""
Time the Market - Stock Analysis Tool

This script analyzes stock data by calculating accumulated returns after skipping
the best and worst performing days based on daily price changes.
"""

import argparse
import calendar
import csv
from datetime import date, datetime, timedelta
from pathlib import Path
import sys
from typing import Optional

# ANSI color codes for terminal output
class Colors:
    GREEN = '\033[92m'     # Bright Green
    ORANGE = '\033[93m'    # Bright Yellow/Orange
    RESET = '\033[0m'

def colored_text(text, color):
    """Return colored text if output is to terminal, otherwise plain text"""
    if sys.stdout.isatty():
        return f"{color}{text}{Colors.RESET}"
    return text


def _csv_column(fieldnames, name_lower):
    """Return the actual header name whose stripped lower form equals name_lower."""
    for f in fieldnames or []:
        if f is not None and f.strip().lower() == name_lower:
            return f
    return None


def load_data(csv_file):
    """
    Load stock data from CSV file.

    Supports:
    - Yahoo-style: Date, Adj Close (and other OHLCV columns)
    - Simple series: date, price

    Column matching is case-insensitive. If both Adj Close and price exist, Adj Close is used.

    Args:
        csv_file (str): Path to the CSV file

    Returns:
        list: List of dictionaries with 'date' and 'adj_close' keys
    """
    try:
        data = []
        with open(csv_file, 'r') as file:
            reader = csv.DictReader(file)
            fieldnames = reader.fieldnames or []
            date_col = _csv_column(fieldnames, 'date')
            adj_col = _csv_column(fieldnames, 'adj close')
            price_col = _csv_column(fieldnames, 'price')
            if adj_col:
                value_col = adj_col
            elif price_col:
                value_col = price_col
            else:
                raise ValueError(
                    "CSV must include a date column and either Adj Close or price"
                )
            if not date_col:
                raise ValueError("CSV must include a date column")

            for row in reader:
                try:
                    raw_date = row.get(date_col)
                    raw_val = row.get(value_col)
                    if raw_date is None or raw_val is None or raw_date.strip() == '':
                        continue
                    d = datetime.strptime(raw_date.strip(), '%Y-%m-%d')
                    adj_close = float(raw_val.strip())
                    data.append({'date': d, 'adj_close': adj_close})
                except (ValueError, KeyError):
                    continue  # Skip invalid rows

        if not data:
            raise ValueError("No valid data found in CSV file")

        # Sort by date to ensure chronological order
        data.sort(key=lambda x: x['date'])

        return data

    except FileNotFoundError:
        raise FileNotFoundError(f"CSV file not found: {csv_file}")
    except Exception as e:
        raise Exception(f"Error loading CSV file: {e}")


def load_dividend_data(dividend_file):
    """
    Load dividend data from CSV file.

    Args:
        dividend_file (str): Path to the dividend CSV file

    Returns:
        list: List of dictionaries with 'date' and 'dividend' keys
    """
    try:
        data = []
        with open(dividend_file, 'r') as file:
            # Read CSV without headers (date, dividend format)
            for line in file:
                try:
                    parts = line.strip().split(',')
                    if len(parts) == 2:
                        date = datetime.strptime(parts[0], '%Y-%m-%d')
                        dividend = float(parts[1])
                        data.append({'date': date, 'dividend': dividend})
                except (ValueError, IndexError) as e:
                    continue  # Skip invalid rows

        if not data:
            raise ValueError("No valid dividend data found in CSV file")

        # Sort by date to ensure chronological order
        data.sort(key=lambda x: x['date'])

        return data

    except FileNotFoundError:
        raise FileNotFoundError(f"Dividend file not found: {dividend_file}")
    except Exception as e:
        raise Exception(f"Error loading dividend file: {e}")


def apply_dividends_to_prices(price_data, dividend_data):
    """
    Apply dividends to prices by distributing them quarterly.

    Args:
        price_data (list): List of price data dictionaries
        dividend_data (list): List of dividend data dictionaries (dividend yields as decimals)

    Returns:
        list: List of price data with dividends applied
    """
    # Create a copy of price data to modify
    adjusted_data = []
    for item in price_data:
        adjusted_data.append({
            'date': item['date'],
            'adj_close': item['adj_close'],
            'original_adj_close': item['adj_close']  # Keep original for reference
        })

    # Group dividends by year
    yearly_dividends = {}
    for dividend_item in dividend_data:
        year = dividend_item['date'].year
        if year not in yearly_dividends:
            yearly_dividends[year] = []
        yearly_dividends[year].append(dividend_item)

    # Apply dividends quarterly for each year
    for year, year_dividends in yearly_dividends.items():
        # Calculate average dividend yield for the year
        avg_dividend_yield = sum(item['dividend'] for item in year_dividends) / len(year_dividends)
        quarterly_yield = avg_dividend_yield / 4  # Split into 4 equal parts

        # Define quarter end dates
        quarter_ends = [
            datetime(year, 3, 31),
            datetime(year, 6, 30),
            datetime(year, 9, 30),
            datetime(year, 12, 31)
        ]

        # Apply quarterly dividends
        for quarter_end in quarter_ends:
            # Find the closest trading day before or on the quarter end
            closest_day = None
            min_days_diff = float('inf')

            for i, price_item in enumerate(adjusted_data):
                days_diff = (quarter_end - price_item['date']).days
                if 0 <= days_diff < min_days_diff:
                    min_days_diff = days_diff
                    closest_day = i

            # Apply dividend yield to all subsequent prices
            if closest_day is not None:
                # Calculate the dividend amount based on the price at the quarter end
                quarter_end_price = adjusted_data[closest_day]['adj_close']
                quarterly_dividend_amount = quarter_end_price * quarterly_yield

                for i in range(closest_day, len(adjusted_data)):
                    adjusted_data[i]['adj_close'] += quarterly_dividend_amount

    return adjusted_data


def calculate_daily_returns(data):
    """
    Calculate daily returns (percentage change) from adjusted close prices.

    Args:
        data (list): List of dictionaries with 'date' and 'adj_close' keys

    Returns:
        list: List of dictionaries with 'date', 'adj_close', and 'daily_return' keys
    """
    result = []

    for i in range(len(data)):
        if i == 0:
            # First day has 0% return
            result.append({
                'date': data[i]['date'],
                'adj_close': data[i]['adj_close'],
                'daily_return': 0.0
            })
        else:
            # Calculate daily return as percentage change
            prev_price = data[i-1]['adj_close']
            curr_price = data[i]['adj_close']
            daily_return = ((curr_price - prev_price) / prev_price) * 100

            result.append({
                'date': data[i]['date'],
                'adj_close': data[i]['adj_close'],
                'daily_return': daily_return
            })

    return result


def calculate_monthly_returns(data):
    """
    Calculate monthly returns (last day of month relative to last day of previous month).

    Args:
        data (list): List of dictionaries with 'date' and 'adj_close' keys

    Returns:
        list: List of dictionaries with 'date', 'adj_close', and 'monthly_return' keys
    """
    result = []

    # Group data by year and month
    monthly_data = {}
    for item in data:
        year_month = (item['date'].year, item['date'].month)
        if year_month not in monthly_data:
            monthly_data[year_month] = []
        monthly_data[year_month].append(item)

    # Sort year-month combinations
    sorted_months = sorted(monthly_data.keys())

    for i, (year, month) in enumerate(sorted_months):
        month_data = monthly_data[(year, month)]

        # Get the last day of the month (highest day number)
        last_day_of_month = max(month_data, key=lambda x: x['date'].day)

        if i == 0:
            # First month has 0% return
            result.append({
                'date': last_day_of_month['date'],
                'adj_close': last_day_of_month['adj_close'],
                'monthly_return': 0.0
            })
        else:
            # Get the last day of the previous month
            prev_year, prev_month = sorted_months[i-1]
            prev_month_data = monthly_data[(prev_year, prev_month)]
            last_day_of_prev_month = max(prev_month_data, key=lambda x: x['date'].day)

            # Calculate monthly return as percentage change
            prev_price = last_day_of_prev_month['adj_close']
            curr_price = last_day_of_month['adj_close']
            monthly_return = ((curr_price - prev_price) / prev_price) * 100

            result.append({
                'date': last_day_of_month['date'],
                'adj_close': last_day_of_month['adj_close'],
                'monthly_return': monthly_return
            })

    return result


def third_friday_of_month(year: int, month: int) -> date:
    """Calendar third Friday of the given month."""
    weeks = calendar.monthcalendar(year, month)
    fridays = [w[calendar.FRIDAY] for w in weeks if w[calendar.FRIDAY] != 0]
    return date(year, month, fridays[2])


def resolve_month_start_trading_day(year: int, month: int, trading_dates: set) -> Optional[date]:
    """
    Month start = third Friday of the month; if that date has no quote (e.g. holiday),
    use the calendar day before the third Friday. If neither has data, use the next
    trading day in that month (on or after the third Friday).
    """
    third_fri = third_friday_of_month(year, month)
    day_before = third_fri - timedelta(days=1)
    for d in (third_fri, day_before):
        if d in trading_dates:
            return d
    d = third_fri + timedelta(days=1)
    _, last = calendar.monthrange(year, month)
    end = date(year, month, last)
    while d <= end:
        if d in trading_dates:
            return d
        d += timedelta(days=1)
    return None


def calculate_monthly_returns_third_friday(data):
    """
    Monthly return from the previous month's start anchor to this month's start anchor.
    Each month's anchor is the third Friday of that month; if not a trading day in data,
    use the nearest prior trading day in the calendar, else the next trading day in that month.
    """
    if not data:
        return []

    trading_dates = {row['date'].date() for row in data}
    date_to_close = {}
    for row in data:
        date_to_close[row['date'].date()] = row['adj_close']

    monthly_data = {}
    for item in data:
        ym = (item['date'].year, item['date'].month)
        monthly_data.setdefault(ym, []).append(item)
    sorted_months = sorted(monthly_data.keys())

    result = []
    prev_anchor_date = None
    prev_price = None

    for year, month in sorted_months:
        anchor_d = resolve_month_start_trading_day(year, month, trading_dates)
        if anchor_d is None:
            continue
        price = date_to_close[anchor_d]
        anchor_dt = datetime(anchor_d.year, anchor_d.month, anchor_d.day)

        if prev_anchor_date is None:
            monthly_return = 0.0
        else:
            monthly_return = ((price - prev_price) / prev_price) * 100

        result.append({
            'date': anchor_dt,
            'adj_close': price,
            'monthly_return': monthly_return,
        })
        prev_anchor_date = anchor_d
        prev_price = price

    return result


def skip_months_by_return_pct_threshold(data, best_pct_threshold, worst_pct_threshold):
    """
    Skip months where monthly return is above best_pct_threshold (gain vs prior anchor)
    or below -worst_pct_threshold (loss vs prior anchor). Thresholds None are ignored.
    """
    skip_dates = set()
    for row in data:
        if best_pct_threshold is not None and row['monthly_return'] > best_pct_threshold:
            skip_dates.add(row['date'])
        if worst_pct_threshold is not None and row['monthly_return'] < -worst_pct_threshold:
            skip_dates.add(row['date'])
    return [row for row in data if row['date'] not in skip_dates]


def calculate_yearly_returns(data):
    """
    Calculate yearly returns (last day of year relative to last day of previous year).

    Args:
        data (list): List of dictionaries with 'date' and 'adj_close' keys

    Returns:
        list: List of dictionaries with 'date', 'adj_close', and 'yearly_return' keys
    """
    result = []

    # Group data by year
    yearly_data = {}
    for item in data:
        year = item['date'].year
        if year not in yearly_data:
            yearly_data[year] = []
        yearly_data[year].append(item)

    # Sort years
    sorted_years = sorted(yearly_data.keys())

    for i, year in enumerate(sorted_years):
        year_data = yearly_data[year]

        # Get the last day of the year (highest day number in December)
        last_day_of_year = max(year_data, key=lambda x: x['date'].day)

        if i == 0:
            # First year has 0% return
            result.append({
                'date': last_day_of_year['date'],
                'adj_close': last_day_of_year['adj_close'],
                'yearly_return': 0.0
            })
        else:
            # Get the last day of the previous year
            prev_year = sorted_years[i-1]
            prev_year_data = yearly_data[prev_year]
            last_day_of_prev_year = max(prev_year_data, key=lambda x: x['date'].day)

            # Calculate yearly return as percentage change
            prev_price = last_day_of_prev_year['adj_close']
            curr_price = last_day_of_year['adj_close']
            yearly_return = ((curr_price - prev_price) / prev_price) * 100

            result.append({
                'date': last_day_of_year['date'],
                'adj_close': last_day_of_year['adj_close'],
                'yearly_return': yearly_return
            })

    return result


def skip_best_worst_days(data, skip_best_days, skip_worst_days):
    """
    Skip the specified number of best and worst performing days.

    Args:
        data (list): List of dictionaries with 'date', 'adj_close', and 'daily_return' keys
        skip_best_days (int): Number of best performing days to skip
        skip_worst_days (int): Number of worst performing days to skip

    Returns:
        list: List with specified days removed
    """
    # Sort by daily return in descending order (best to worst)
    sorted_data = sorted(data, key=lambda x: x['daily_return'], reverse=True)

    # Get the best and worst days to skip
    best_days_to_skip = sorted_data[:skip_best_days]
    worst_days_to_skip = sorted_data[-skip_worst_days:] if skip_worst_days > 0 else []

    # Create sets of dates to skip for efficient lookup
    skip_dates = set()
    for day in best_days_to_skip + worst_days_to_skip:
        skip_dates.add(day['date'])

    # Filter out the days to skip
    result = [item for item in data if item['date'] not in skip_dates]

    return result


def skip_best_worst_months(data, skip_best_months, skip_worst_months):
    """
    Skip the specified number of best and worst performing months.

    Args:
        data (list): List of dictionaries with 'date', 'adj_close', and 'monthly_return' keys
        skip_best_months (int): Number of best performing months to skip
        skip_worst_months (int): Number of worst performing months to skip

    Returns:
        list: List with specified months removed
    """
    # Sort by monthly return in descending order (best to worst)
    sorted_data = sorted(data, key=lambda x: x['monthly_return'], reverse=True)

    # Get the best and worst months to skip
    best_months_to_skip = sorted_data[:skip_best_months]
    worst_months_to_skip = sorted_data[-skip_worst_months:] if skip_worst_months > 0 else []

    # Create sets of dates to skip for efficient lookup
    skip_dates = set()
    for month in best_months_to_skip + worst_months_to_skip:
        skip_dates.add(month['date'])

    # Filter out the months to skip
    result = [item for item in data if item['date'] not in skip_dates]

    return result


def skip_best_worst_years(data, skip_best_years, skip_worst_years):
    """
    Skip the specified number of best and worst performing years.

    Args:
        data (list): List of dictionaries with 'date', 'adj_close', and 'yearly_return' keys
        skip_best_years (int): Number of best performing years to skip
        skip_worst_years (int): Number of worst performing years to skip

    Returns:
        list: List with specified years removed
    """
    # Sort by yearly return in descending order (best to worst)
    sorted_data = sorted(data, key=lambda x: x['yearly_return'], reverse=True)

    # Get the best and worst years to skip
    best_years_to_skip = sorted_data[:skip_best_years]
    worst_years_to_skip = sorted_data[-skip_worst_years:] if skip_worst_years > 0 else []

    # Create sets of dates to skip for efficient lookup
    skip_dates = set()
    for year in best_years_to_skip + worst_years_to_skip:
        skip_dates.add(year['date'])

    # Filter out the years to skip
    result = [item for item in data if item['date'] not in skip_dates]

    return result


def calculate_annualized_return(data):
    """
    Calculate the annualized return from the adjusted close prices (including dividends).

    Since dividends are applied to subsequent prices, the final price already includes
    the cumulative effect of all dividends. This function calculates the total return
    (price appreciation + dividends) annualized over the time period.

    Args:
        data (list): List of dictionaries with 'date' and 'adj_close' keys

    Returns:
        float: Annualized return as a percentage (including dividends)
    """
    if len(data) < 2:
        return 0.0

    initial_price = data[0]['adj_close']
    final_price = data[-1]['adj_close']

    # Calculate the number of years between first and last date
    start_date = data[0]['date']
    end_date = data[-1]['date']
    years = (end_date - start_date).days / 365.25

    if years <= 0:
        return 0.0

    # Calculate CAGR: (final_price / initial_price)^(1/years) - 1
    # The final price includes cumulative dividends, so this gives total return
    total_return_ratio = final_price / initial_price
    annualized_return = (total_return_ratio ** (1 / years) - 1) * 100

    return annualized_return


def calculate_accumulated_return(data):
    """
    Calculate the total accumulated return from the adjusted close prices (including dividends).

    This function calculates the total return (price appreciation + dividends) over the entire period.

    Args:
        data (list): List of dictionaries with 'date' and 'adj_close' keys

    Returns:
        float: Total accumulated return as a percentage (including dividends)
    """
    if len(data) < 2:
        return 0.0

    initial_price = data[0]['adj_close']
    final_price = data[-1]['adj_close']

    # Calculate total return: (final_price / initial_price - 1) * 100
    # The final price includes cumulative dividends, so this gives total return
    accumulated_return = ((final_price / initial_price) - 1) * 100

    return accumulated_return


def calculate_annualized_return_from_returns(data_with_returns):
    """
    Calculate the annualized return by compounding daily returns.

    Args:
        data_with_returns (list): List of dictionaries with 'date' and 'daily_return' keys

    Returns:
        float: Annualized return as a percentage
    """
    if len(data_with_returns) < 1:
        return 0.0

    # Get all daily returns (first day is now 0.0)
    returns = [item['daily_return'] for item in data_with_returns]

    # Calculate compounded return: (1 + r1) * (1 + r2) * ... * (1 + rn) - 1
    # Convert percentage returns to decimal
    decimal_returns = [r / 100 for r in returns]

    # Calculate cumulative product
    cumulative_return = 1.0
    for r in decimal_returns:
        cumulative_return *= (1 + r)

    # Calculate the number of years between first and last date
    start_date = data_with_returns[0]['date']
    end_date = data_with_returns[-1]['date']
    years = (end_date - start_date).days / 365.25

    if years <= 0:
        return 0.0

    # Calculate annualized return: (cumulative_return)^(1/years) - 1
    annualized_return = (cumulative_return ** (1 / years) - 1) * 100
    return annualized_return


def calculate_annualized_return_from_monthly_returns(data_with_monthly_returns):
    """
    Calculate the annualized return by compounding monthly returns.

    Args:
        data_with_monthly_returns (list): List of dictionaries with 'date' and 'monthly_return' keys

    Returns:
        float: Annualized return as a percentage
    """
    if len(data_with_monthly_returns) < 1:
        return 0.0

    # Get all monthly returns (first month is now 0.0)
    returns = [item['monthly_return'] for item in data_with_monthly_returns]

    # Calculate compounded return: (1 + r1) * (1 + r2) * ... * (1 + rn) - 1
    # Convert percentage returns to decimal
    decimal_returns = [r / 100 for r in returns]

    # Calculate cumulative product
    cumulative_return = 1.0
    for r in decimal_returns:
        cumulative_return *= (1 + r)

    # Calculate the number of years between first and last date
    start_date = data_with_monthly_returns[0]['date']
    end_date = data_with_monthly_returns[-1]['date']
    years = (end_date - start_date).days / 365.25

    if years <= 0:
        return 0.0

    # Calculate annualized return: (cumulative_return)^(1/years) - 1
    annualized_return = (cumulative_return ** (1 / years) - 1) * 100
    return annualized_return


def calculate_annualized_return_from_yearly_returns(data_with_yearly_returns):
    """
    Calculate the annualized return by compounding yearly returns.

    Args:
        data_with_yearly_returns (list): List of dictionaries with 'date' and 'yearly_return' keys

    Returns:
        float: Annualized return as a percentage
    """
    if len(data_with_yearly_returns) < 1:
        return 0.0

    # Get all yearly returns (first year is now 0.0)
    returns = [item['yearly_return'] for item in data_with_yearly_returns]

    # Calculate compounded return: (1 + r1) * (1 + r2) * ... * (1 + rn) - 1
    # Convert percentage returns to decimal
    decimal_returns = [r / 100 for r in returns]

    # Calculate cumulative product
    cumulative_return = 1.0
    for r in decimal_returns:
        cumulative_return *= (1 + r)

    # Calculate the number of years between first and last date
    start_date = data_with_yearly_returns[0]['date']
    end_date = data_with_yearly_returns[-1]['date']
    years = (end_date - start_date).days / 365.25

    if years <= 0:
        return 0.0

    # Calculate annualized return: (cumulative_return)^(1/years) - 1
    annualized_return = (cumulative_return ** (1 / years) - 1) * 100
    return annualized_return


def calculate_accumulated_return_from_returns(data_with_returns):
    """
    Calculate the total accumulated return by compounding daily returns.

    Args:
        data_with_returns (list): List of dictionaries with 'date' and 'daily_return' keys

    Returns:
        float: Total accumulated return as a percentage
    """
    if len(data_with_returns) < 1:
        return 0.0

    # Get all daily returns (first day is now 0.0)
    returns = [item['daily_return'] for item in data_with_returns]

    # Calculate compounded return: (1 + r1) * (1 + r2) * ... * (1 + rn) - 1
    # Convert percentage returns to decimal
    decimal_returns = [r / 100 for r in returns]

    # Calculate cumulative product
    cumulative_return = 1.0
    for r in decimal_returns:
        cumulative_return *= (1 + r)

    # Calculate total accumulated return: (cumulative_return - 1) * 100
    accumulated_return = (cumulative_return - 1) * 100
    return accumulated_return


def calculate_accumulated_return_from_monthly_returns(data_with_monthly_returns):
    """
    Calculate the total accumulated return by compounding monthly returns.

    Args:
        data_with_monthly_returns (list): List of dictionaries with 'date' and 'monthly_return' keys

    Returns:
        float: Total accumulated return as a percentage
    """
    if len(data_with_monthly_returns) < 1:
        return 0.0

    # Get all monthly returns (first month is now 0.0)
    returns = [item['monthly_return'] for item in data_with_monthly_returns]

    # Calculate compounded return: (1 + r1) * (1 + r2) * ... * (1 + rn) - 1
    # Convert percentage returns to decimal
    decimal_returns = [r / 100 for r in returns]

    # Calculate cumulative product
    cumulative_return = 1.0
    for r in decimal_returns:
        cumulative_return *= (1 + r)

    # Calculate total accumulated return: (cumulative_return - 1) * 100
    accumulated_return = (cumulative_return - 1) * 100
    return accumulated_return


def calculate_accumulated_return_from_yearly_returns(data_with_yearly_returns):
    """
    Calculate the total accumulated return by compounding yearly returns.

    Args:
        data_with_yearly_returns (list): List of dictionaries with 'date' and 'yearly_return' keys

    Returns:
        float: Total accumulated return as a percentage
    """
    if len(data_with_yearly_returns) < 1:
        return 0.0

    # Get all yearly returns (first year is now 0.0)
    returns = [item['yearly_return'] for item in data_with_yearly_returns]

    # Calculate compounded return: (1 + r1) * (1 + r2) * ... * (1 + rn) - 1
    # Convert percentage returns to decimal
    decimal_returns = [r / 100 for r in returns]

    # Calculate cumulative product
    cumulative_return = 1.0
    for r in decimal_returns:
        cumulative_return *= (1 + r)

    # Calculate total accumulated return: (cumulative_return - 1) * 100
    accumulated_return = (cumulative_return - 1) * 100
    return accumulated_return


def main():
    """Main function to run the analysis."""
    parser = argparse.ArgumentParser(
        description="Calculate accumulated return after skipping best and worst performing days",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python time-the-market.py
  python time-the-market.py --skip-best-day 5 --skip-worst-day 3
  python time-the-market.py --input-file-with-dividends my_stock_data.csv --skip-best-day 10
        """
    )

    parser.add_argument(
        '--input-file-no-dividends',
        default=None,
        help='Input CSV file path (default: None)'
    )

    parser.add_argument(
        '--dividend-file',
        default=None,
        help='Dividend CSV file path (default: None)'
    )

    parser.add_argument(
        '--input-file-with-dividends',
        default=None,
        help='Input CSV file path with dividends already applied (default: None)'
    )

    parser.add_argument(
        '--output-file-with-dividends',
        default=None,
        help='Output CSV file to save price data with dividends applied (optional)'
    )

    parser.add_argument(
        '-bd', '--skip-best-day',
        type=int,
        default=0,
        help='Number of best performing days to skip (default: 0)'
    )

    parser.add_argument(
        '-wd', '--skip-worst-day',
        type=int,
        default=0,
        help='Number of worst performing days to skip (default: 0)'
    )

    parser.add_argument(
        '-bm', '--skip-best-month',
        type=int,
        default=0,
        help='Number of best performing months to skip (default: 0)'
    )

    parser.add_argument(
        '-wm', '--skip-worst-month',
        type=int,
        default=0,
        help='Number of worst performing months to skip (default: 0)'
    )

    parser.add_argument(
        '-by', '--skip-best-year',
        type=int,
        default=0,
        help='Number of best performing years to skip (default: 0)'
    )

    parser.add_argument(
        '-wy', '--skip-worst-year',
        type=int,
        default=0,
        help='Number of worst performing years to skip (default: 0)'
    )

    parser.add_argument(
        '-bdp', '--skip-best-day-percent',
        type=float,
        default=0.0,
        help='Percentage of best performing days to skip (e.g., 0.1 for 0.1%%) (default: 0.0)'
    )

    parser.add_argument(
        '-wdp', '--skip-worst-day-percent',
        type=float,
        default=0.0,
        help='Percentage of worst performing days to skip (e.g., 0.1 for 0.1%%) (default: 0.0)'
    )

    parser.add_argument(
        '-bmp', '--skip-best-month-percent',
        type=float,
        default=0.0,
        help='Percentage of best performing months to skip (e.g., 3.0 for 3%%) (default: 0.0)'
    )

    parser.add_argument(
        '-wmp', '--skip-worst-month-percent',
        type=float,
        default=0.0,
        help='Percentage of worst performing months to skip (e.g., 3.0 for 3%%) (default: 0.0)'
    )

    parser.add_argument(
        '-bmpct', '--skip-best-month-pct-threshold',
        type=float,
        default=None,
        metavar='PCT',
        help='Skip months whose gain vs prior month (3rd-Fri anchors) exceeds PCT%% (default: disabled)'
    )

    parser.add_argument(
        '-wmpct', '--skip-worst-month-pct-threshold',
        type=float,
        default=None,
        metavar='PCT',
        help='Skip months whose loss vs prior month (3rd-Fri anchors) exceeds PCT%% (default: disabled)'
    )

    parser.add_argument(
        '-byp', '--skip-best-year-percent',
        type=float,
        default=0.0,
        help='Percentage of best performing years to skip (e.g., 5.0 for 5%%) (default: 0.0)'
    )

    parser.add_argument(
        '-wyp', '--skip-worst-year-percent',
        type=float,
        default=0.0,
        help='Percentage of worst performing years to skip (e.g., 5.0 for 5%%) (default: 0.0)'
    )

    parser.add_argument(
        '--start-year',
        type=int,
        default=None,
        help='Start year for analysis (ignore all data before this year) (default: None)'
    )

    parser.add_argument(
        '--end-year',
        type=int,
        default=None,
        help='End year for analysis (ignore all data after this year) (default: None)'
    )

    args = parser.parse_args()

    # Validate argument combinations
    if args.input_file_with_dividends and (args.input_file_no_dividends is not None or args.dividend_file is not None):
        print("Error: When --input-file-with-dividends is specified, --input-file-no-dividends and --dividend-file must not be provided")
        return 1

    if args.input_file_with_dividends is None and args.input_file_no_dividends is None:
        print("Error: Either --input-file-with-dividends or --input-file-no-dividends must be specified")
        return 1

    try:
        # Load data based on input mode
        if args.input_file_with_dividends:
            # Load data from file that already has dividends applied
            print(f"Loading data with dividends from {args.input_file_with_dividends}...")
            data = load_data(args.input_file_with_dividends)
            print(f"Loaded {len(data)} data points from {data[0]['date'].date()} to {data[-1]['date'].date()}")
            print(f"Data already includes dividends (final price: ${data[-1]['adj_close']:.2f})")
        else:
            # Load data from separate input and dividend files
            print(f"Loading data from {args.input_file_no_dividends}...")
            data = load_data(args.input_file_no_dividends)
            print(f"Loaded {len(data)} data points from {data[0]['date'].date()} to {data[-1]['date'].date()}")

            # Load and apply dividends if dividend file exists
            if args.dividend_file:
                try:
                    print(f"Loading dividend data from {args.dividend_file}...")
                    dividend_data = load_dividend_data(args.dividend_file)
                    print(f"Loaded {len(dividend_data)} dividend records")

                    # Store original final price before dividend adjustment
                    original_final_price = data[-1]['adj_close']
                    print(f"Final price before dividend adjustment: ${original_final_price:.2f}")

                    # Apply dividends to prices
                    print("Applying dividends to prices...")
                    data = apply_dividends_to_prices(data, dividend_data)
                    print("Dividends applied successfully")

                    # Show final price after dividend adjustment
                    adjusted_final_price = data[-1]['adj_close']
                    print(f"Final price after dividend adjustment: ${adjusted_final_price:.2f}")
                    print(f"Total dividend impact: ${adjusted_final_price - original_final_price:.2f}")

                    # Save dividend-adjusted data to CSV if output file is specified
                    if args.output_file_with_dividends:
                        try:
                            with open(args.output_file_with_dividends, 'w', newline='') as csvfile:
                                writer = csv.writer(csvfile)
                                writer.writerow(['Date', 'Adj Close'])
                                for row in data:
                                    writer.writerow([row['date'].strftime('%Y-%m-%d'), f"{row['adj_close']:.2f}"])
                            print(f"Dividend-adjusted data saved to {args.output_file_with_dividends}")
                        except Exception as e:
                            print(f"Error saving dividend-adjusted data: {e}")

                except FileNotFoundError:
                    print(f"Dividend file {args.dividend_file} not found, proceeding without dividends. Please provide a dividend file.")
                except Exception as e:
                    print(f"Error loading dividends: {e}, proceeding without dividends. Please provide a valid dividend file.")
            else:
                print("No dividend file specified, proceeding without dividends")

        # Filter data by start and end year if specified
        original_data_length = len(data)
        if args.start_year is not None:
            data = [row for row in data if row['date'].year >= args.start_year]
        if args.end_year is not None:
            data = [row for row in data if row['date'].year <= args.end_year]

        if args.start_year is not None or args.end_year is not None:
            filtered_data_length = len(data)
            start_year_str = f"start year: {args.start_year}" if args.start_year is not None else "no start year"
            end_year_str = f"end year: {args.end_year}" if args.end_year is not None else "no end year"
            print(f"Filtered data from {original_data_length} to {filtered_data_length} records ({start_year_str}, {end_year_str})")
            print(f"Data range: {data[0]['date'].date()} to {data[-1]['date'].date()}")

        # Calculate daily returns
        print("Calculating daily returns...")
        data_with_returns = calculate_daily_returns(data)

        # Calculate monthly returns
        print("Calculating monthly returns...")
        data_with_monthly_returns = calculate_monthly_returns(data)

        # Calculate yearly returns
        print("Calculating yearly returns...")
        data_with_yearly_returns = calculate_yearly_returns(data)

        # Calculate number of periods to skip based on percentages
        total_days = len(data_with_returns)
        total_months = len(data_with_monthly_returns)
        total_years = len(data_with_yearly_returns)

        # Calculate actual numbers to skip from percentages
        skip_best_days = args.skip_best_day + int(round(args.skip_best_day_percent * total_days / 100))
        skip_worst_days = args.skip_worst_day + int(round(args.skip_worst_day_percent * total_days / 100))
        skip_best_months = args.skip_best_month + int(round(args.skip_best_month_percent * total_months / 100))
        skip_worst_months = args.skip_worst_month + int(round(args.skip_worst_month_percent * total_months / 100))
        skip_best_years = args.skip_best_year + int(round(args.skip_best_year_percent * total_years / 100))
        skip_worst_years = args.skip_worst_year + int(round(args.skip_worst_year_percent * total_years / 100))

        # Print percentage-based calculations if any are used
        if args.skip_best_day_percent > 0 or args.skip_worst_day_percent > 0:
            print(f"Percentage-based day calculations:")
            if args.skip_best_day_percent > 0:
                print(f"  Best days: {args.skip_best_day} (fixed) + {int(round(args.skip_best_day_percent * total_days / 100))} ({args.skip_best_day_percent}% of {total_days} days) = {skip_best_days}")
            if args.skip_worst_day_percent > 0:
                print(f"  Worst days: {args.skip_worst_day} (fixed) + {int(round(args.skip_worst_day_percent * total_days / 100))} ({args.skip_worst_day_percent}% of {total_days} days) = {skip_worst_days}")

        if args.skip_best_month_percent > 0 or args.skip_worst_month_percent > 0:
            print(f"Percentage-based month calculations:")
            if args.skip_best_month_percent > 0:
                print(f"  Best months: {args.skip_best_month} (fixed) + {int(round(args.skip_best_month_percent * total_months / 100))} ({args.skip_best_month_percent}% of {total_months} months) = {skip_best_months}")
            if args.skip_worst_month_percent > 0:
                print(f"  Worst months: {args.skip_worst_month} (fixed) + {int(round(args.skip_worst_month_percent * total_months / 100))} ({args.skip_worst_month_percent}% of {total_months} months) = {skip_worst_months}")

        if args.skip_best_year_percent > 0 or args.skip_worst_year_percent > 0:
            print(f"Percentage-based year calculations:")
            if args.skip_best_year_percent > 0:
                print(f"  Best years: {args.skip_best_year} (fixed) + {int(round(args.skip_best_year_percent * total_years / 100))} ({args.skip_best_year_percent}% of {total_years} years) = {skip_best_years}")
            if args.skip_worst_year_percent > 0:
                print(f"  Worst years: {args.skip_worst_year} (fixed) + {int(round(args.skip_worst_year_percent * total_years / 100))} ({args.skip_worst_year_percent}% of {total_years} years) = {skip_worst_years}")

        # Calculate original returns
        original_annualized_return = calculate_annualized_return(data)
        original_accumulated_return = calculate_accumulated_return(data)
        print(f"Original annualized return: {colored_text(f'{original_annualized_return:.2f}%', Colors.GREEN)}")
        print(f"Original accumulated return: {colored_text(f'{original_accumulated_return/100:.1f}x', Colors.ORANGE)}")

        # Skip best and worst days
        if skip_best_days > 0 or skip_worst_days > 0:
            print(f"Skipping {skip_best_days} best days and {skip_worst_days} worst days...")
            filtered_data = skip_best_worst_days(data_with_returns, skip_best_days, skip_worst_days)

            # Calculate returns from the filtered data (after removing best/worst days)
            filtered_annualized_return = calculate_annualized_return_from_returns(filtered_data)
            filtered_accumulated_return = calculate_accumulated_return_from_returns(filtered_data)
            print(f"Annualized return after skipping best/worst days: {colored_text(f'{filtered_annualized_return:.2f}%', Colors.GREEN)}")

            # Show the differences
            annualized_difference = filtered_annualized_return - original_annualized_return
            accumulated_difference = filtered_accumulated_return - original_accumulated_return
            print(f"Annualized return difference: {annualized_difference:+.2f}%")
            print(f"Accumulated return after skipping best/worst days: {colored_text(f'{filtered_accumulated_return/100:.1f}x', Colors.ORANGE)}")
            print(f"Accumulated return difference: {accumulated_difference/100:+.1f}x")

            # Show some statistics
            print(f"\nStatistics:")
            print(f"  Original data points: {len(data)}")
            print(f"  Data points after filtering: {len(filtered_data)}")
            print(f"  Days removed: {len(data) - len(filtered_data)}")
            print(f"  Percentage of days skipped: {((len(data) - len(filtered_data)) / len(data) * 100):.2f}%")

            # Show the best and worst days that were skipped
            if skip_best_days > 0 or skip_worst_days > 0:
                # Get the actual best and worst days that were skipped
                sorted_by_return = sorted(data_with_returns, key=lambda x: x['daily_return'], reverse=True)

                if skip_best_days > 0:
                    best_days = sorted_by_return[:skip_best_days]
                    # Sort the skipped best days by absolute value for display
                    best_days_sorted = sorted(best_days, key=lambda x: abs(x['daily_return']), reverse=True)
                    print(f"\nBest {skip_best_days} days skipped (sorted by absolute value):")
                    for day in best_days_sorted[:10]:  # Only show first 10
                        print(f"  {day['date'].date()}: {day['daily_return']:.2f}%")
                    if len(best_days_sorted) > 10:
                        print(f"  ... and {len(best_days_sorted) - 10} more days")

                if skip_worst_days > 0:
                    worst_days = sorted_by_return[-skip_worst_days:]
                    # Sort the skipped worst days by absolute value for display
                    worst_days_sorted = sorted(worst_days, key=lambda x: abs(x['daily_return']), reverse=True)
                    print(f"\nWorst {skip_worst_days} days skipped (sorted by absolute value):")
                    for day in worst_days_sorted[:10]:  # Only show first 10
                        print(f"  {day['date'].date()}: {day['daily_return']:.2f}%")
                    if len(worst_days_sorted) > 10:
                        print(f"  ... and {len(worst_days_sorted) - 10} more days")

                # Skip best and worst months
        if skip_best_months > 0 or skip_worst_months > 0:
            print(f"\nSkipping {skip_best_months} best months and {skip_worst_months} worst months...")
            filtered_monthly_data = skip_best_worst_months(data_with_monthly_returns, skip_best_months, skip_worst_months)

            # Calculate returns from the filtered monthly data (after removing best/worst months)
            filtered_monthly_annualized_return = calculate_annualized_return_from_monthly_returns(filtered_monthly_data)
            filtered_monthly_accumulated_return = calculate_accumulated_return_from_monthly_returns(filtered_monthly_data)
            print(f"Annualized return after skipping best/worst months: {colored_text(f'{filtered_monthly_annualized_return:.2f}%', Colors.GREEN)}")

            # Show the differences
            monthly_annualized_difference = filtered_monthly_annualized_return - original_annualized_return
            monthly_accumulated_difference = filtered_monthly_accumulated_return - original_accumulated_return
            print(f"Annualized return difference: {monthly_annualized_difference:+.2f}%")
            print(f"Accumulated return after skipping best/worst months: {colored_text(f'{filtered_monthly_accumulated_return/100:.1f}x', Colors.ORANGE)}")
            print(f"Accumulated return difference: {monthly_accumulated_difference/100:+.1f}x")

            # Show some statistics
            print(f"\nMonthly Statistics:")
            print(f"  Original months: {len(data_with_monthly_returns)}")
            print(f"  Months after filtering: {len(filtered_monthly_data)}")
            print(f"  Months removed: {len(data_with_monthly_returns) - len(filtered_monthly_data)}")
            print(f"  Percentage of months skipped: {((len(data_with_monthly_returns) - len(filtered_monthly_data)) / len(data_with_monthly_returns) * 100):.2f}%")

            # Show the best and worst months that were skipped
            if skip_best_months > 0 or skip_worst_months > 0:
                # Get the actual best and worst months that were skipped
                sorted_monthly_by_return = sorted(data_with_monthly_returns, key=lambda x: x['monthly_return'], reverse=True)

                if skip_best_months > 0:
                    best_months = sorted_monthly_by_return[:skip_best_months]
                    # Sort the skipped best months by absolute value for display
                    best_months_sorted = sorted(best_months, key=lambda x: abs(x['monthly_return']), reverse=True)
                    print(f"\nBest {skip_best_months} months skipped (sorted by absolute value):")
                    for month in best_months_sorted[:10]:  # Only show first 10
                        print(f"  {month['date'].strftime('%Y-%m')}: {month['monthly_return']:.2f}%")
                    if len(best_months_sorted) > 10:
                        print(f"  ... and {len(best_months_sorted) - 10} more months")

                if skip_worst_months > 0:
                    worst_months = sorted_monthly_by_return[-skip_worst_months:]
                    # Sort the skipped worst months by absolute value for display
                    worst_months_sorted = sorted(worst_months, key=lambda x: abs(x['monthly_return']), reverse=True)
                    print(f"\nWorst {skip_worst_months} months skipped (sorted by absolute value):")
                    for month in worst_months_sorted[:10]:  # Only show first 10
                        print(f"  {month['date'].strftime('%Y-%m')}: {month['monthly_return']:.2f}%")
                    if len(worst_months_sorted) > 10:
                        print(f"  ... and {len(worst_months_sorted) - 10} more months")

        if (
            args.skip_best_month_pct_threshold is not None
            or args.skip_worst_month_pct_threshold is not None
        ):
            print("\nSkipping months by 3rd-Friday month-start returns vs prior month...")
            monthly_3f = calculate_monthly_returns_third_friday(data)
            if args.skip_best_month_pct_threshold is not None:
                print(
                    f"  Skip month if gain vs prior anchor > {args.skip_best_month_pct_threshold:.4g}%"
                )
            if args.skip_worst_month_pct_threshold is not None:
                print(
                    f"  Skip month if loss vs prior anchor > {args.skip_worst_month_pct_threshold:.4g}%"
                )
            filtered_3f = skip_months_by_return_pct_threshold(
                monthly_3f,
                args.skip_best_month_pct_threshold,
                args.skip_worst_month_pct_threshold,
            )
            kept_dates = {r['date'] for r in filtered_3f}
            removed_rows = [r for r in monthly_3f if r['date'] not in kept_dates]

            ann = calculate_annualized_return_from_monthly_returns(filtered_3f)
            acc = calculate_accumulated_return_from_monthly_returns(filtered_3f)
            print(
                f"Annualized return after threshold month skips (3rd-Fri series): "
                f"{colored_text(f'{ann:.2f}%', Colors.GREEN)}"
            )
            diff_ann = ann - original_annualized_return
            diff_acc = acc - original_accumulated_return
            print(f"Annualized return difference: {diff_ann:+.2f}%")
            print(
                f"Accumulated return after threshold month skips: "
                f"{colored_text(f'{acc/100:.1f}x', Colors.ORANGE)}"
            )
            print(f"Accumulated return difference: {diff_acc/100:+.1f}x")

            print(f"\n3rd-Friday monthly series statistics:")
            print(f"  Months in series: {len(monthly_3f)}")
            print(f"  Months after filtering: {len(filtered_3f)}")
            print(f"  Months removed: {len(removed_rows)}")
            if monthly_3f:
                pct_skipped = len(removed_rows) / len(monthly_3f) * 100
                print(f"  Percentage of months skipped: {pct_skipped:.2f}%")

            if removed_rows:
                removed_sorted = sorted(
                    removed_rows, key=lambda x: abs(x['monthly_return']), reverse=True
                )
                print(f"\nMonths skipped by threshold (by |return|, up to 15):")
                for row in removed_sorted[:15]:
                    print(
                        f"  {row['date'].date()}: {row['monthly_return']:.2f}%"
                    )
                if len(removed_sorted) > 15:
                    print(f"  ... and {len(removed_sorted) - 15} more months")

        # Skip best and worst years
        if skip_best_years > 0 or skip_worst_years > 0:
            print(f"\nSkipping {skip_best_years} best years and {skip_worst_years} worst years...")
            filtered_yearly_data = skip_best_worst_years(data_with_yearly_returns, skip_best_years, skip_worst_years)

            # Calculate returns from the filtered yearly data (after removing best/worst years)
            filtered_yearly_annualized_return = calculate_annualized_return_from_yearly_returns(filtered_yearly_data)
            filtered_yearly_accumulated_return = calculate_accumulated_return_from_yearly_returns(filtered_yearly_data)
            print(f"Annualized return after skipping best/worst years: {colored_text(f'{filtered_yearly_annualized_return:.2f}%', Colors.GREEN)}")

            # Show the differences
            yearly_annualized_difference = filtered_yearly_annualized_return - original_annualized_return
            yearly_accumulated_difference = filtered_yearly_accumulated_return - original_accumulated_return
            print(f"Annualized return difference: {yearly_annualized_difference:+.2f}%")

            print(f"Accumulated return after skipping best/worst years: {colored_text(f'{filtered_yearly_accumulated_return/100:.1f}x', Colors.ORANGE)}")
            print(f"Accumulated return difference: {yearly_accumulated_difference/100:+.0f}x")

            # Show some statistics
            print(f"\nYearly Statistics:")
            print(f"  Original years: {len(data_with_yearly_returns)}")
            print(f"  Years after filtering: {len(filtered_yearly_data)}")
            print(f"  Years removed: {len(data_with_yearly_returns) - len(filtered_yearly_data)}")
            print(f"  Percentage of years skipped: {((len(data_with_yearly_returns) - len(filtered_yearly_data)) / len(data_with_yearly_returns) * 100):.2f}%")

            # Show the best and worst years that were skipped
            if skip_best_years > 0 or skip_worst_years > 0:
                # Get the actual best and worst years that were skipped
                sorted_yearly_by_return = sorted(data_with_yearly_returns, key=lambda x: x['yearly_return'], reverse=True)

                if skip_best_years > 0:
                    best_years = sorted_yearly_by_return[:skip_best_years]
                    # Sort the skipped best years by absolute value for display
                    best_years_sorted = sorted(best_years, key=lambda x: abs(x['yearly_return']), reverse=True)
                    print(f"\nBest {skip_best_years} years skipped (sorted by absolute value):")
                    for year in best_years_sorted[:10]:  # Only show first 10
                        print(f"  {year['date'].year}: {year['yearly_return']:.2f}%")
                    if len(best_years_sorted) > 10:
                        print(f"  ... and {len(best_years_sorted) - 10} more years")

                if skip_worst_years > 0:
                    worst_years = sorted_yearly_by_return[-skip_worst_years:]
                    # Sort the skipped worst years by absolute value for display
                    worst_years_sorted = sorted(worst_years, key=lambda x: abs(x['yearly_return']), reverse=True)
                    print(f"\nWorst {skip_worst_years} years skipped (sorted by absolute value):")
                    for year in worst_years_sorted[:10]:  # Only show first 10
                        print(f"  {year['date'].year}: {year['yearly_return']:.2f}%")
                    if len(worst_years_sorted) > 10:
                        print(f"  ... and {len(worst_years_sorted) - 10} more years")

        if (
            skip_best_days == 0
            and skip_worst_days == 0
            and skip_best_months == 0
            and skip_worst_months == 0
            and skip_best_years == 0
            and skip_worst_years == 0
            and args.skip_best_month_pct_threshold is None
            and args.skip_worst_month_pct_threshold is None
        ):
            print("No days, months, or years skipped (all skip parameters are 0)")

    except Exception as e:
        print(f"Error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
