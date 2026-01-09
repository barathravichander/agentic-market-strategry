"""
Investment Agent Dashboard - Rich UI with Dash
Analyze stocks and get AI-powered investment recommendations
"""
import dash
from dash import dcc, html, callback, Input, Output, State
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import plotly.express as px
import json
import sys
import os

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import threading
import time
from main import run_hedge_fund, get_progress

# Global to store analysis results from background threads
analysis_results = {}
analysis_errors = {}

# Top 10 popular stocks
TOP_STOCKS = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'TSLA', 'META', 'BRK.B', 'JPM', 'V']

# Initialize Dash app with Bootstrap theme
app = dash.Dash(
    __name__, 
    external_stylesheets=[dbc.themes.CYBORG, dbc.icons.FONT_AWESOME],
    title="Agentic Investment Advisor"
)

# Custom CSS
app.index_string = '''
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <style>
            body {
                background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
                min-height: 100vh;
            }
            .card-glass {
                background: rgba(255, 255, 255, 0.05);
                backdrop-filter: blur(10px);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 15px;
            }
            .hero-card {
                background: rgba(0, 255, 136, 0.08);
                border: 2px solid rgba(0, 255, 136, 0.3);
                border-radius: 20px;
                box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
            }
            .signal-card {
                background: rgba(255, 255, 255, 0.03);
                border-radius: 12px;
                padding: 15px;
                transition: transform 0.2s;
            }
            .signal-card:hover {
                transform: translateY(-5px);
                background: rgba(255, 255, 255, 0.06);
            }
            .signal-bullish { color: #00ff88; }
            .signal-bearish { color: #ff4757; }
            .signal-neutral { color: #ffa502; }
            .recommendation-buy {
                background: linear-gradient(135deg, #00b894, #00cec9);
                color: white;
                padding: 15px 25px;
                border-radius: 12px;
                display: inline-block;
            }
            .recommendation-sell {
                background: linear-gradient(135deg, #d63031, #e17055);
                color: white;
                padding: 15px 25px;
                border-radius: 12px;
                display: inline-block;
            }
            .recommendation-hold {
                background: linear-gradient(135deg, #fdcb6e, #f39c12);
                color: white;
                padding: 15px 25px;
                border-radius: 12px;
                display: inline-block;
            }
            .stock-btn {
                margin: 5px;
                border-radius: 25px;
            }
            .glow-text {
                text-shadow: 0 0 20px rgba(0, 255, 136, 0.5);
            }
            .insight-summary {
                font-size: 1.25rem;
                line-height: 1.6;
                color: #e0e0e0;
            }
            .price-ticker {
                font-family: 'Courier New', Courier, monospace;
                letter-spacing: -2px;
            }
            .info-icon {
                font-size: 0.8rem;
                color: #6c757d;
                margin-left: 5px;
                cursor: help;
            }
            .fade-in {
                animation: fadeIn 0.8s ease-in-out;
            }
            @keyframes fadeIn {
                from { opacity: 0; transform: translateY(10px); }
                to { opacity: 1; transform: translateY(0); }
            }
            .stock-card {
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 12px;
                padding: 10px;
                cursor: pointer;
                transition: all 0.3s ease;
                text-align: center;
                height: 100%;
            }
            .stock-card:hover {
                transform: translateY(-3px);
                background: rgba(255, 255, 255, 0.1);
                border-color: rgba(0, 255, 136, 0.4);
                box-shadow: 0 5px 15px rgba(0, 255, 136, 0.1);
            }
            .stock-card.selected {
                border-color: #00ff88;
                background: rgba(0, 255, 136, 0.1);
            }
            .stock-card-ticker {
                font-weight: 800;
                font-size: 1.1rem;
                margin-bottom: 2px;
                color: #fff;
            }
            .stock-card-price {
                font-family: 'Courier New', Courier, monospace;
                font-weight: bold;
                font-size: 0.9rem;
            }
            .stock-card-pct {
                font-size: 0.8rem;
                font-weight: bold;
            }
            .grid-container {
                display: grid;
                grid-template-columns: repeat(5, 1fr);
                gap: 15px;
                margin-bottom: 20px;
            }
            @media (max-width: 992px) {
                .grid-container { grid-template-columns: repeat(3, 1fr); }
            }
            @media (max-width: 576px) {
                .grid-container { grid-template-columns: repeat(2, 1fr); }
            }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
'''

def create_stock_grid_item(ticker):
    """Create a single stock card for the grid"""
    from tools.api import get_market_data
    try:
        md = get_market_data(ticker)
        price = md.get("current_price", 0)
        change_pct = md.get("percent_change", 0)
        color = "#00ff88" if change_pct >= 0 else "#ff4757"
        sign = "+" if change_pct >= 0 else ""
        
        return html.Div([
            html.Div(ticker, className="stock-card-ticker"),
            html.Div(f"${price:,.2f}", className="stock-card-price", style={"color": "#fff"}),
            html.Div(f"{sign}{change_pct:.2f}%", className="stock-card-pct", style={"color": color})
        ], className="stock-card", id={"type": "quick-stock", "index": ticker})
    except:
        return html.Div([
            html.Div(ticker, className="stock-card-ticker"),
            html.Div("Error", className="text-muted small")
        ], className="stock-card", id={"type": "quick-stock", "index": ticker})

def render_top_stocks_grid():
    """Render the full top 10 stocks grid"""
    return html.Div([
        html.H5([html.I(className="fas fa-fire me-2"), "Trending Stocks"], className="mb-3 text-muted"),
        html.Div([
            create_stock_grid_item(ticker) for ticker in TOP_STOCKS
        ], className="grid-container")
    ], className="mb-4 fade-in")

# Layout
app.layout = dbc.Container([
    # Header
    dbc.Row([
        dbc.Col([
            html.H1([
                html.I(className="fas fa-chart-line me-3"),
                "Agentic Investment Advisor"
            ], className="text-center my-4 glow-text", style={"color": "#00ff88"}),
            html.P("Powered by Gemini AI • Finnhub • Tiingo", 
                   className="text-center text-muted mb-4")
        ])
    ]),
    
    # Search Section
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            html.H5("1. Pick a Stock", className="mb-3"),
                            dbc.InputGroup([
                                dbc.Input(
                                    id="stock-input",
                                    placeholder="Ticker (e.g., AAPL)",
                                    type="text",
                                    style={"fontSize": "1.2rem"}
                                ),
                            ], size="lg"),
                        ], md=4),
                        
                        dbc.Col([
                            html.H5("2. Your Portfolio", className="mb-3"),
                            dbc.Row([
                                dbc.Col([
                                    html.Small("Available Cash ($)", className="text-muted"),
                                    dbc.Input(id="cash-input", type="number", value=100000, step=1000, className="mb-2"),
                                ], width=6),
                                dbc.Col([
                                    html.Small("Current Shares", className="text-muted"),
                                    dbc.Input(id="shares-input", type="number", value=0, step=1, className="mb-2"),
                                ], width=6),
                            ]),
                            html.Small("Used to calculate risk limits & allocation.", className="text-muted italic")
                        ], md=5, className="border-start border-secondary ps-4"),
                        
                        dbc.Col([
                            html.H5("\u00A0", className="mb-3"),
                            dbc.Button(
                                [html.I(className="fas fa-bolt me-2"), "Run Analysis"],
                                id="analyze-btn",
                                color="success",
                                size="lg",
                                className="w-100",
                                style={"height": "100%", "minHeight": "60px", "fontSize": "1.2rem", "fontWeight": "bold"}
                            )
                        ], md=3, className="d-flex align-items-center")
                    ])
                ])
            ], className="card-glass")
        ], md=10, className="mx-auto")
    ], className="mb-4"),
    
    # Top Stocks Grid
    dbc.Row([
        dbc.Col([
            html.Div(id="top-stocks-grid", children=render_top_stocks_grid())
        ], md=10, className="mx-auto")
    ], className="mb-4"),
    
    # Progress & Status Section (Moved above results)
    dbc.Row([
        dbc.Col([
            html.Div(id="progress-container", children=[
                html.Div([
                    html.Span(id="progress-status", className="text-info underline mb-2 d-block", style={"fontWeight": "bold"}),
                    dbc.Progress(id="progress-bar", value=0, striped=True, animated=True, color="info", className="mb-3", style={"height": "10px"}),
                ], id="progress-wrapper", style={"display": "none"})
            ])
        ], md=10, className="mx-auto")
    ]),
    
    # Analysis Output Area
    dbc.Row([
        dbc.Col([
            html.Div(id="analysis-output")
        ])
    ]),
    
    # Hidden components
    dcc.Interval(id="progress-interval", interval=500, disabled=True),
    dcc.Store(id="analysis-session-id"),
    
    # Hidden store for selected stock
    dcc.Store(id="selected-stock"),
    
], fluid=True, className="py-4")



def create_signal_card(signal_data):
    """Create a simplified signal card for an agent"""
    agent = signal_data.get("agent_name", "Unknown Agent")
    signal = signal_data.get("signal", "neutral").lower()
    conf = signal_data.get("confidence", "N/A")
    
    icon_map = {
        "bullish": "fa-arrow-trend-up",
        "bearish": "fa-arrow-trend-down",
        "neutral": "fa-arrows-left-right",
        "buy": "fa-circle-plus",
        "sell": "fa-circle-minus",
        "hold": "fa-pause"
    }
    
    color_class = f"signal-{signal}"
    icon = icon_map.get(signal, "fa-circle-info")
    
    return dbc.Col([
        html.Div([
            html.Div([
                html.I(className=f"fas {icon} {color_class} fa-2x mb-3"),
                html.H6(agent, className="text-muted mb-1"),
                html.H4(signal.upper(), className=f"{color_class} mb-1"),
                html.Small(f"Confidence: {conf}", className="text-muted")
            ], className="text-center")
        ], className="signal-card h-100")
    ], md=2, sm=4, xs=6, className="mb-3")


def create_gauge(value, title):
    """Create a gauge chart"""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title={'text': title},
        gauge={
            'axis': {'range': [0, 100]},
            'bar': {'color': "#00ff88"},
            'bgcolor': "rgba(255,255,255,0.1)",
            'steps': [
                {'range': [0, 33], 'color': 'rgba(255, 71, 87, 0.3)'},
                {'range': [33, 66], 'color': 'rgba(255, 165, 2, 0.3)'},
                {'range': [66, 100], 'color': 'rgba(0, 255, 136, 0.3)'}
            ]
        }
    ))
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font={'color': 'white'},
        height=200,
        margin=dict(l=20, r=20, t=40, b=20)
    )
    return fig


@callback(
    Output("stock-input", "value"),
    Input({"type": "quick-stock", "index": dash.ALL}, "n_clicks"),
    prevent_initial_call=True
)
def quick_stock_click(n_clicks):
    """Handle quick stock button clicks"""
    ctx = dash.callback_context
    if not ctx.triggered:
        return dash.no_update
    
    triggered_id = ctx.triggered[0]['prop_id']
    if 'quick-stock' in triggered_id:
        stock = json.loads(triggered_id.split('.')[0])['index']
        return stock
    return dash.no_update


@callback(
    [Output("analysis-session-id", "data"),
     Output("progress-interval", "disabled"),
     Output("progress-wrapper", "style"),
     Output("analyze-btn", "disabled"),
     Output("analysis-output", "children", allow_duplicate=True)],
    Input("analyze-btn", "n_clicks"),
    State("stock-input", "value"),
    State("cash-input", "value"),
    State("shares-input", "value"),
    prevent_initial_call=True
)
def start_analysis(n_clicks, ticker, cash, shares):
    """Start the asynchronous analysis thread"""
    if not ticker:
        return None, True, {"display": "none"}, False, dbc.Alert("Please enter a stock ticker symbol", color="warning")
    
    ticker = ticker.upper().strip()
    session_id = f"{ticker}_{int(time.time())}"
    
    # Setup dates
    from datetime import datetime, timedelta
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d')
    
    def run_analysis_thread(tid, t, sd, ed, c, s):
        try:
            result = run_hedge_fund(
                ticker=t,
                start_date=sd,
                end_date=ed,
                portfolio={"cash": float(c or 0), "stock": int(s or 0)},
                show_reasoning=True
            )
            analysis_results[tid] = result
        except Exception as e:
            analysis_errors[tid] = str(e)

    # Start thread
    thread = threading.Thread(target=run_analysis_thread, args=(session_id, ticker, start_date, end_date, cash, shares))
    thread.daemon = True
    thread.start()
    
    return session_id, False, {"display": "block"}, True, html.Div()

@callback(
    [Output("progress-bar", "value"),
     Output("progress-status", "children"),
     Output("analysis-output", "children"),
     Output("progress-interval", "disabled", allow_duplicate=True),
     Output("progress-wrapper", "style", allow_duplicate=True),
     Output("analyze-btn", "disabled", allow_duplicate=True)],
    Input("progress-interval", "n_intervals"),
    State("analysis-session-id", "data"),
    prevent_initial_call=True
)
def update_analysis_progress(n, session_id):
    if not session_id:
        return 0, "", dash.no_update, True, {"display": "none"}, False
    
    # Check for errors
    if session_id in analysis_errors:
        error_msg = analysis_errors.pop(session_id)
        return 0, "Error", dbc.Alert(f"Analysis Failed: {error_msg}", color="danger"), True, {"display": "none"}, False

    # Check for completion
    if session_id in analysis_results:
        final_state = analysis_results.pop(session_id)
        return 100, "Complete", render_analysis_results(final_state), True, {"display": "none"}, False
    
    # Still running, get progress from main
    prog = get_progress()
    return prog["percent"], f"{prog['status']}...", dash.no_update, False, {"display": "block"}, True


def render_analysis_results(final_state):
    """Refactored original analyze_stock logic into a rendering function"""
    try:
        if not final_state:
            return dbc.Alert("No analysis state returned", color="danger")
            
        ticker = final_state["data"]["ticker"]
        cash = final_state["data"]["portfolio"]["cash"]
        shares = final_state["data"]["portfolio"]["stock"]
        
        result_str = final_state["messages"][-1].content
        
        # Get risk metrics from risk agent message
        risk_message = next((msg for msg in final_state["messages"] if msg.name == "risk_management_agent"), None)
        risk_data = {}
        if risk_message:
            try:
                risk_data = json.loads(risk_message.content)
            except:
                pass
        
        # Parse result (Portfolio Manager output)
        result = None
        # Sometimes there's extra whitespace or markdown formatting
        clean_str = result_str.strip()
        if clean_str.startswith('```'):
            # Remove markdown code blocks if present
            try:
                clean_str = clean_str.split('```')[1]
                if clean_str.startswith('json'):
                    clean_str = clean_str[4:]
            except:
                pass
        clean_str = clean_str.strip()
        
        # Fix common JSON issues
        # 1. Missing opening brace
        if not clean_str.startswith('{') and 'action' in clean_str:
            clean_str = '{' + clean_str
        
        # 2. Missing closing brace (truncated response)
        if clean_str.startswith('{') and not clean_str.rstrip().endswith('}'):
            open_braces = clean_str.count('{')
            close_braces = clean_str.count('}')
            clean_str = clean_str.rstrip()
            if clean_str.endswith('"'):
                clean_str += '}'
            clean_str += '}' * (open_braces - close_braces - 1) if open_braces > close_braces else ''
        
        try:
            result = json.loads(clean_str)
        except json.JSONDecodeError as e:
            # Try to extract just the key fields manually
            try:
                import re
                action_match = re.search(r'"?action"?\s*:\s*"(\w+)"', clean_str)
                quantity_match = re.search(r'"?quantity"?\s*:\s*(\d+)', clean_str)
                confidence_match = re.search(r'"?confidence"?\s*:\s*([\d.]+)', clean_str)
                
                if action_match:
                    result = {
                        "action": action_match.group(1),
                        "quantity": int(quantity_match.group(1)) if quantity_match else 0,
                        "confidence": float(confidence_match.group(1)) if confidence_match else 0.5,
                        "reasoning": "Analysis complete (response was truncated)",
                        "agent_signals": []
                    }
                else:
                    return dbc.Alert([
                        html.H5("JSON Parse Error"),
                        html.P(f"Error: {str(e)}"),
                        html.Pre(clean_str[:500], style={"fontSize": "0.8rem"})
                    ], color="danger")
            except:
                return dbc.Alert([
                    html.H5("JSON Parse Error"),
                    html.P(f"Error: {str(e)}"),
                    html.Pre(clean_str[:500], style={"fontSize": "0.8rem"})
                ], color="danger")
        
        if not isinstance(result, dict):
            return dbc.Alert(f"Unexpected result type: {type(result)}", color="danger")
        
        # Parse result
        action = result.get("action", "hold").upper()
        quantity = result.get("quantity", 0)
        confidence = result.get("confidence", 0.5)
        reasoning = result.get("reasoning", "No reasoning provided")
        agent_signals = result.get("agent_signals", [])
        expert_insight = result.get("expert_insight", {})
        
        # Get current market data for display
        from tools.api import get_market_data
        md = get_market_data(ticker)
        curr_price = md.get("current_price", 0)
        change = md.get("change", 0)
        pct_change = md.get("percent_change", 0)
        
        price_color = "#00ff88" if change >= 0 else "#ff4757"
        change_sign = "+" if change >= 0 else ""
        
        # Recommendations section
        rec_class = f"recommendation-{action.lower()}"
        rec_icon = {
            "BUY": "fa-rocket",
            "SELL": "fa-dumpster-fire", 
            "HOLD": "fa-hand-paper"
        }.get(action, "fa-question")
        
        # Expert Insights priority
        headline = expert_insight.get("headline", f"{action} Strategy: {ticker}")
        insight_reasoning = expert_insight.get("reasoning", reasoning) # Fallback to technical reasoning
        
        return dbc.Container([
            # 1. HERO SECTION: Price & recommendation
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col([
                                    html.Div([
                                        html.Div([
                                            html.H2(ticker, className="mb-0", style={"fontWeight": "900", "color": "#00ff88"}),
                                            html.Small("Real-time Quote", className="text-muted text-uppercase", style={"letterSpacing": "2px", "fontSize": "0.7rem"})
                                        ], className="mb-3"),
                                        html.Div([
                                            html.Span(f"${curr_price:,.2f}", className="price-ticker", style={"fontSize": "4rem", "fontWeight": "bold", "marginRight": "15px"}),
                                            html.Div([
                                                html.Div(f"{change_sign}{change:,.2f}", style={"fontSize": "1.2rem", "color": price_color, "fontWeight": "bold"}),
                                                html.Div(f"{change_sign}{pct_change:.2f}%", style={"fontSize": "1.2rem", "color": price_color, "fontWeight": "bold"})
                                            ], style={"display": "inline-block", "verticalAlign": "bottom", "marginBottom": "10px"})
                                        ], className="mb-4"),
                                        html.Div([
                                            html.H5("OFFICIAL SIGNAL", className="text-muted mb-2", style={"letterSpacing": "3px", "fontSize": "0.75rem"}),
                                            html.Div([
                                                html.Span([
                                                    html.I(className=f"fas {rec_icon} me-2"),
                                                    f"{action}"
                                                ], className=rec_class, style={"fontSize": "1.2rem", "fontWeight": "bold"}),
                                                html.Span(f" {confidence:.0%}", className="ms-2 text-muted", style={"fontSize": "1.2rem", "fontWeight": "300"})
                                            ])
                                        ])
                                    ])
                                ], md=6),
                                
                                dbc.Col([
                                    html.Div([
                                        html.H4(headline, className="mb-3", style={"color": "#00ff88", "fontWeight": "bold"}),
                                        html.P(insight_reasoning, className="insight-summary", style={"fontStyle": "italic"}),
                                    ], className="h-100 d-flex flex-column justify-content-center")
                                ], md=6, className="border-start border-secondary ps-4")
                            ])
                        ])
                    ], className="hero-card p-4 mb-4 fade-in")
                ])
            ]),

            # 2. STRATEGY DETAILS
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col([
                                    html.Div([
                                        html.Small([
                                            "Price Target ",
                                            html.I(className="fas fa-info-circle info-icon", id="target-info")
                                        ], className="text-muted d-block text-uppercase", style={"letterSpacing": "1px"}),
                                        html.H4(expert_insight.get("price_target") or "—", className="text-warning", style={"fontWeight": "bold"}),
                                        dbc.Tooltip("AI-projected value based on fundamentals and technical models.", target="target-info")
                                    ])
                                ], md=3, xs=6),
                                dbc.Col([
                                    html.Div([
                                        html.Small([
                                            "Entry Level ",
                                            html.I(className="fas fa-info-circle info-icon", id="entry-info")
                                        ], className="text-muted d-block text-uppercase", style={"letterSpacing": "1px"}),
                                        html.H4(expert_insight.get("next_buy_level") or "—", className="text-info", style={"fontWeight": "bold"}),
                                        dbc.Tooltip("Optimal price range to initiate or increase position.", target="entry-info")
                                    ])
                                ], md=3, xs=6),
                                dbc.Col([
                                    html.Small("Allocation", className="text-muted d-block text-uppercase", style={"letterSpacing": "1px"}),
                                    html.H4(expert_insight.get("allocation_advice") or "—", style={"fontWeight": "bold"})
                                ], md=3, xs=6),
                                dbc.Col([
                                    html.Small("Strategy", className="text-muted d-block text-uppercase", style={"letterSpacing": "1px"}),
                                    html.H4(expert_insight.get("strategy") or "—", style={"color": "#a29bfe", "fontWeight": "bold"})
                                ], md=3, xs=6),
                            ])
                        ])
                    ], className="card-glass mb-4"),
                    
                    # PROMINENT RECOMMENDATION
                    dbc.Card([
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col([
                                    html.Div([
                                        html.H5("INVESTMENT RECOMMENDATION", className="text-muted mb-2", style={"letterSpacing": "2px", "fontSize": "0.75rem"}),
                                        html.H3([
                                            f"Suggested {action}: ",
                                            html.Span(f"${(quantity * curr_price):,.2f}", className="text-success" if action == "BUY" else "text-danger" if action == "SELL" else "text-white"),
                                            html.Small(f" ({quantity} shares)", className="ms-2 text-muted", style={"fontSize": "1rem"})
                                        ], className="mb-0", style={"fontWeight": "bold"})
                                    ])
                                ], md=12)
                            ])
                        ])
                    ], className="card-glass border-success mb-4" if action == "BUY" else "card-glass mb-4", style={"borderWidth": "2px"} if action == "BUY" else {})
                ])
            ]),

            # 2.5 PORTFOLIO HEALTH & CAPACITY
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader(html.H5([html.I(className="fas fa-wallet me-2"), "Portfolio Health & Capacity"], className="mb-0")),
                        dbc.CardBody([
                            dbc.Row([
                                dbc.Col([
                                    html.Small("Total Portfolio Value", className="text-muted d-block"),
                                    html.H4(f"${(cash + shares * curr_price):,.2f}", className="text-white")
                                ], md=3, xs=6),
                                dbc.Col([
                                    html.Small("Concentration", className="text-muted d-block"),
                                    html.Div([
                                        html.H4(f"{(shares * curr_price / (cash + shares * curr_price) if (cash + shares * curr_price) > 0 else 0):.1%}", className="text-info mb-1"),
                                        dbc.Progress(
                                            value=(shares * curr_price / (cash + shares * curr_price) * 100 if (cash + shares * curr_price) > 0 else 0),
                                            color="info",
                                            style={"height": "4px", "backgroundColor": "rgba(255,255,255,0.1)"}
                                        )
                                    ])
                                ], md=3, xs=6),
                                dbc.Col([
                                    html.Small("Max Position Limit", className="text-muted d-block"),
                                    html.H4(f"${risk_data.get('max_position_size', 0):,.2f}", className="text-warning")
                                ], md=3, xs=6),
                                dbc.Col([
                                    html.Small("Remaining Capacity", className="text-muted d-block"),
                                    html.H4(
                                        f"${max(0, risk_data.get('max_position_size', 0) - (shares * curr_price)):,.2f}", 
                                        className="text-success" if risk_data.get('max_position_size', 0) > (shares * curr_price) else "text-danger"
                                    ),
                                    html.Small(
                                        "Risk limit reached" if risk_data.get('max_position_size', 0) <= (shares * curr_price) else "Available to invest",
                                        className=f"text-{'danger' if risk_data.get('max_position_size', 0) <= (shares * curr_price) else 'success'} underline",
                                        style={"fontSize": "0.7rem", "textDecoration": "underline"}
                                    )
                                ], md=3, xs=6),
                            ]),
                            html.Hr(className="my-3", style={"opacity": "0.1"}),
                            html.Div([
                                html.Small("CAPACITY STRATEGY", className="text-muted d-block mb-2", style={"letterSpacing": "1px", "fontSize": "0.7rem"}),
                                html.P(expert_insight.get("capacity_strategy") or "Strategic advice for remaining capacity will appear here.", 
                                       className="mb-0", style={"color": "#00ff88", "fontWeight": "500", "fontSize": "1.1rem"})
                            ])
                        ])
                    ], className="card-glass mb-4")
                ])
            ]),
            
            # 3. AGENT SIGNALS: Simplified
            dbc.Row([
                dbc.Col([
                    html.H5([
                        html.I(className="fas fa-microchip me-2"),
                        "Multi-Agent Intelligence Signals"
                    ], className="mb-3 text-muted"),
                    dbc.Row([
                        create_signal_card(signal) for signal in agent_signals
                    ], className="justify-content-center")
                ])
            ], className="mb-4"),
            
            # 4. TECHNICAL REASONING
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardHeader(html.H5("Deep Analysis Reasoning", className="mb-0")),
                        dbc.CardBody([
                            html.P(reasoning, style={"whiteSpace": "pre-wrap", "fontSize": "0.95rem", "color": "#ccc"})
                        ])
                    ], className="card-glass")
                ])
            ], className="mb-4")
        ])
        
    except Exception as e:
        return dbc.Alert([
            html.H5("Analysis Error"),
            html.P(str(e))
        ], color="danger")


if __name__ == "__main__":
    import socket
    # Get local IP
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        local_ip = s.getsockname()[0]
    except:
        local_ip = '127.0.0.1'
    finally:
        s.close()
    
    print("\n" + "="*50)
    print("🚀 Agentic Investment Advisor")
    print("="*50)
    print(f"Local:   http://127.0.0.1:8050")
    print(f"Network: http://{local_ip}:8050")
    print("="*50)
    print("Share the Network URL with others on your WiFi!")
    print("="*50 + "\n")
    app.run(debug=False, host='0.0.0.0', port=8050)
