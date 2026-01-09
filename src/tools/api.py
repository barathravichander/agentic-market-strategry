"""
Stock Market Data API using Finnhub + Tiingo
Provides financial metrics, statements, insider trades, and price data
"""
from typing import Dict, Any, List
import pandas as pd
import finnhub
import requests
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv()

# Initialize Finnhub client
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")
if not FINNHUB_API_KEY:
    raise ValueError("FINNHUB_API_KEY not found in environment variables")

finnhub_client = finnhub.Client(api_key=FINNHUB_API_KEY)

# Initialize Tiingo
TIINGO_API_KEY = os.getenv("TIINGO_API_KEY")
TIINGO_HEADERS = {
    'Content-Type': 'application/json',
    'Authorization': f'Token {TIINGO_API_KEY}'
} if TIINGO_API_KEY else None


def get_financial_metrics(ticker: str) -> List[Dict[str, Any]]:
    """Get financial metrics data using Finnhub API"""
    try:
        # Get basic financials from Finnhub
        financials = finnhub_client.company_basic_financials(ticker, 'all')
        
        if not financials or 'metric' not in financials:
            print(f"Warning: No financial metrics found for {ticker}")
            return [_get_empty_metrics()]
        
        metric = financials.get('metric', {})
        
        # Build metrics data
        metrics = {
            "market_cap": metric.get("marketCapitalization", 0) * 1e6 if metric.get("marketCapitalization") else 0,
            "pe_ratio": metric.get("peNormalizedAnnual", 0) or metric.get("peTTM", 0),
            "price_to_book": metric.get("pbAnnual", 0) or metric.get("pbQuarterly", 0),
            "dividend_yield": metric.get("dividendYieldIndicatedAnnual", 0),
            "revenue": metric.get("revenuePerShareTTM", 0),
            "net_income": metric.get("netIncomeEmployeeTTM", 0),
            "return_on_equity": metric.get("roeTTM", 0),
            "net_margin": metric.get("netProfitMarginTTM", 0),
            "operating_margin": metric.get("operatingMarginTTM", 0),
            "revenue_growth": metric.get("revenueGrowthQuarterlyYoy", 0),
            "earnings_growth": metric.get("epsGrowthQuarterlyYoy", 0),
            "book_value_growth": metric.get("bookValuePerShareGrowth5Y", 0),
            "current_ratio": metric.get("currentRatioQuarterly", 0),
            "debt_to_equity": metric.get("totalDebtToEquityQuarterly", 0),
            "free_cash_flow_per_share": metric.get("freeCashFlowPerShareTTM", 0),
            "earnings_per_share": metric.get("epsBasicExclExtraItemsTTM", 0),
            "price_to_earnings_ratio": metric.get("peTTM", 0),
            "price_to_book_ratio": metric.get("pbQuarterly", 0),
            "price_to_sales_ratio": metric.get("psTTM", 0),
            "data_timestamp": datetime.now().strftime("%Y-%m-%d"),
            "days_since_update": 0,
            "is_data_recent": True
        }
        
        return [metrics]
        
    except Exception as e:
        print(f"Error getting financial metrics: {e}")
        return [_get_empty_metrics()]


def _get_empty_metrics() -> Dict[str, Any]:
    """Return empty metrics structure"""
    return {
        "market_cap": 0,
        "pe_ratio": 0,
        "price_to_book": 0,
        "dividend_yield": 0,
        "revenue": 0,
        "net_income": 0,
        "return_on_equity": 0,
        "net_margin": 0,
        "operating_margin": 0,
        "revenue_growth": 0,
        "earnings_growth": 0,
        "book_value_growth": 0,
        "current_ratio": 0,
        "debt_to_equity": 0,
        "free_cash_flow_per_share": 0,
        "earnings_per_share": 0,
        "price_to_earnings_ratio": 0,
        "price_to_book_ratio": 0,
        "price_to_sales_ratio": 0,
        "data_timestamp": None,
        "days_since_update": None,
        "is_data_recent": False
    }


def get_financial_statements(ticker: str) -> List[Dict[str, Any]]:
    """Get financial statements data using Finnhub"""
    try:
        # Get reported financials
        financials = finnhub_client.financials_reported(symbol=ticker, freq='quarterly')
        
        if not financials or 'data' not in financials or len(financials['data']) == 0:
            print(f"Warning: No financial statements found for {ticker}")
            return [_get_empty_statement(), _get_empty_statement()]
        
        line_items = []
        for report in financials['data'][:2]:  # Get last 2 quarters
            report_data = report.get('report', {})
            
            # Extract from different sections
            cf = report_data.get('cf', [])  # Cash flow
            ic = report_data.get('ic', [])  # Income statement
            bs = report_data.get('bs', [])  # Balance sheet
            
            # Helper to find value by concept
            def find_value(items, *concepts):
                for item in items:
                    if item.get('concept') in concepts:
                        return item.get('value', 0)
                return 0
            
            line_item = {
                "free_cash_flow": find_value(cf, 'FreeCashFlow', 'us-gaap_FreeCashFlow'),
                "net_income": find_value(ic, 'NetIncomeLoss', 'us-gaap_NetIncomeLoss'),
                "depreciation_and_amortization": find_value(cf, 'DepreciationAndAmortization', 'us-gaap_DepreciationDepletionAndAmortization'),
                "capital_expenditure": find_value(cf, 'CapitalExpenditure', 'us-gaap_PaymentsToAcquirePropertyPlantAndEquipment'),
                "working_capital": find_value(bs, 'WorkingCapital', 'us-gaap_WorkingCapital')
            }
            line_items.append(line_item)
        
        # Ensure we have 2 items
        while len(line_items) < 2:
            line_items.append(line_items[0] if line_items else _get_empty_statement())
        
        return line_items
        
    except Exception as e:
        print(f"Warning: Error getting financial statements: {e}")
        return [_get_empty_statement(), _get_empty_statement()]


def _get_empty_statement() -> Dict[str, Any]:
    """Return empty statement structure"""
    return {
        "free_cash_flow": 0,
        "net_income": 0,
        "depreciation_and_amortization": 0,
        "capital_expenditure": 0,
        "working_capital": 0
    }


def get_insider_trades(ticker: str) -> List[Dict[str, Any]]:
    """Get insider trades data using Finnhub"""
    try:
        # Get insider transactions
        transactions = finnhub_client.stock_insider_transactions(ticker)
        
        if not transactions or 'data' not in transactions:
            return []
        
        trades = []
        for trade in transactions['data'][:20]:  # Limit to 20 trades
            shares = trade.get('share', 0)
            trades.append({
                "transaction_shares": abs(int(shares)) if shares else 0,
                "transaction_type": "BUY" if (trade.get('transactionCode') in ['P', 'A']) else "SELL",
                "value": float(trade.get('value', 0)) if trade.get('value') else 0,
                "date": trade.get('transactionDate', '')
            })
        
        return sorted(trades, key=lambda x: x["date"], reverse=True)
        
    except Exception as e:
        print(f"Warning: Error getting insider trades: {e}")
        return []


def get_market_data(ticker: str) -> Dict[str, Any]:
    """Get market data using Finnhub"""
    try:
        quote = finnhub_client.quote(ticker)
        
        if not quote:
            return _get_empty_market_data()
        
        return {
            "market_cap": 0,  # Not directly available from quote
            "volume": quote.get('v', 0),
            "average_volume": 0,
            "fifty_two_week_high": quote.get('h', 0),
            "fifty_two_week_low": quote.get('l', 0),
            "current_price": quote.get('c', 0),
            "previous_close": quote.get('pc', 0),
            "open": quote.get('o', 0),
            "high": quote.get('h', 0),
            "low": quote.get('l', 0),
            "change": quote.get('d', 0),
            "percent_change": quote.get('dp', 0),
            "market_cap": quote.get('mc', 0) # Some tickers might have it in quote
        }
        
    except Exception as e:
        print(f"Warning: Error getting market data: {e}")
        return _get_empty_market_data()


    return {
        "market_cap": 0,
        "volume": 0,
        "average_volume": 0,
        "fifty_two_week_high": 0,
        "fifty_two_week_low": 0,
        "current_price": 0,
        "change": 0,
        "percent_change": 0
    }


def get_price_history(ticker: str, start_date: str = None, end_date: str = None) -> List[Dict[str, Any]]:
    """Get historical price data using Tiingo API (1000 calls/day free)"""
    try:
        if not TIINGO_API_KEY:
            print("Warning: TIINGO_API_KEY not found")
            return []
        
        # Set date range
        if not end_date:
            end_dt = datetime.now()
        else:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        
        if not start_date:
            start_dt = end_dt - timedelta(days=90)
        else:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        
        # Call Tiingo API
        url = f'https://api.tiingo.com/tiingo/daily/{ticker}/prices'
        params = {
            'startDate': start_dt.strftime('%Y-%m-%d'),
            'endDate': end_dt.strftime('%Y-%m-%d')
        }
        
        response = requests.get(url, headers=TIINGO_HEADERS, params=params)
        
        if response.status_code != 200:
            print(f"Warning: Tiingo API error {response.status_code} for {ticker}")
            return []
        
        data = response.json()
        if not data:
            print(f"Warning: No price data found for {ticker}")
            return []
        
        prices = []
        for item in data:
            price_dict = {
                "time": item['date'][:10],  # Extract YYYY-MM-DD
                "open": float(item['open']),
                "high": float(item['high']),
                "low": float(item['low']),
                "close": float(item['close']),
                "volume": int(item['volume'])
            }
            prices.append(price_dict)
        
        print(f"Got {len(prices)} days of price data from Tiingo for {ticker}")
        return prices
        
    except Exception as e:
        print(f"Error getting price history from Tiingo: {e}")
        return []


def prices_to_df(prices: List[Dict[str, Any]]) -> pd.DataFrame:
    """Convert price list to DataFrame, maintaining original format"""
    if not prices:
        return pd.DataFrame(columns=["open", "close", "high", "low", "volume"])
    
    df = pd.DataFrame(prices)
    df["Date"] = pd.to_datetime(df["time"])
    df.set_index("Date", inplace=True)
    numeric_cols = ["open", "close", "high", "low", "volume"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df.sort_index(inplace=True)
    return df


def get_price_data(ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
    """Get price data and convert to DataFrame using Tiingo API"""
    try:
        if not TIINGO_API_KEY:
            print("Warning: TIINGO_API_KEY not found")
            return pd.DataFrame(columns=["Date", "open", "high", "low", "close", "volume"])
        
        # Parse dates
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        
        # If single day, extend end date
        if start == end:
            end = start + timedelta(days=1)
        
        # Call Tiingo API
        url = f'https://api.tiingo.com/tiingo/daily/{ticker}/prices'
        params = {
            'startDate': start.strftime('%Y-%m-%d'),
            'endDate': end.strftime('%Y-%m-%d')
        }
        
        response = requests.get(url, headers=TIINGO_HEADERS, params=params)
        
        if response.status_code != 200:
            print(f"Warning: Tiingo API error {response.status_code}")
            return pd.DataFrame(columns=["Date", "open", "high", "low", "close", "volume"])
        
        data = response.json()
        if not data:
            print(f"Warning: No price data found for {ticker} between {start_date} and {end_date}")
            return pd.DataFrame(columns=["Date", "open", "high", "low", "close", "volume"])
        
        # Build DataFrame
        df_data = {
            "Date": [item['date'][:10] for item in data],
            "open": [item['open'] for item in data],
            "high": [item['high'] for item in data],
            "low": [item['low'] for item in data],
            "close": [item['close'] for item in data],
            "volume": [item['volume'] for item in data]
        }
        
        df = pd.DataFrame(df_data)
        df = df.set_index("Date")
        
        return df
        
    except Exception as e:
        print(f"Error in get_price_data for {ticker}: {str(e)}")
        return pd.DataFrame(columns=["Date", "open", "high", "low", "close", "volume"])
