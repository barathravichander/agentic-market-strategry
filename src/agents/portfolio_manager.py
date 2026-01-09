from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from tools.openrouter_config import get_chat_completion

from agents.state import AgentState, show_agent_reasoning


##### Portfolio Management Agent #####
def portfolio_management_agent(state: AgentState):
    """Makes final trading decisions and generates orders"""
    show_reasoning = state["metadata"]["show_reasoning"]
    portfolio = state["data"]["portfolio"]

    # Get the technical analyst, fundamentals agent, and risk management agent messages
    technical_message = next(
        msg for msg in state["messages"] if msg.name == "technical_analyst_agent")
    fundamentals_message = next(
        msg for msg in state["messages"] if msg.name == "fundamentals_agent")
    sentiment_message = next(
        msg for msg in state["messages"] if msg.name == "sentiment_agent")
    valuation_message = next(
        msg for msg in state["messages"] if msg.name == "valuation_agent")
    risk_message = next(
        msg for msg in state["messages"] if msg.name == "risk_management_agent")

    # Create the system message
    system_message = {
        "role": "system",
        "content": """You are an expert investment advisor providing actionable portfolio insights.
            Your job is to make a trading decision AND provide expert-level insights like a professional portfolio manager.

            ANALYSIS WEIGHTS:
            1. Technical Analysis (35%) - Entry/exit timing
            2. Fundamental Analysis (30%) - Business quality  
            3. Valuation Analysis (25%) - Fair value assessment
            4. Sentiment Analysis (10%) - Market mood

            IMPORTANT: You MUST respect the "max_position_size" and "trading_action" from Risk Management. 
            - If Risk Management says "buy", your "quantity" should be based on (max_position_size - current_position_value) / current_market_price, capped by available "Cash".
            - If Risk Management says "hold" or "reduce", do NOT suggest a "buy" quantity.
            - Mention "Portfolio Capacity" or "Risk Limits" in your "expert_insight.reasoning" if it restricts your ideal trade size.
            
            REQUIRED OUTPUT FORMAT (as valid JSON):
            {
                "action": "buy" | "sell" | "hold",
                "quantity": <positive integer>,
                "confidence": <float 0-1>,
                "agent_signals": [
                    {"agent_name": "Technical Analysis", "signal": "bullish|bearish|neutral", "confidence": "X%"},
                    {"agent_name": "Fundamental Analysis", "signal": "bullish|bearish|neutral", "confidence": "X%"},
                    {"agent_name": "Sentiment Analysis", "signal": "bullish|bearish|neutral", "confidence": "X%"},
                    {"agent_name": "Valuation Analysis", "signal": "bullish|bearish|neutral", "confidence": "X%"},
                    {"agent_name": "Risk Management", "signal": "buy|sell|hold", "confidence": "X%"}
                ],
                "expert_insight": {
                    "headline": "<action> <TICKER> @ current levels",
                    "reasoning": "<2-3 sentence explanation of why, mentioning valuation, fundamentals, OR technicals. Mention portfolio capacity if applicable.>",
                    "price_target": "<target price as specific number e.g. '$185.00', or null if uncertain>",
                    "next_buy_level": "<price level to buy more if it drops as specific number e.g. '$165.00', typically -10% to -15% from current>",
                    "allocation_advice": "<suggested portfolio allocation like '5-10% of portfolio' or 'small position 2-3%'>",
                    "strategy": "<brief strategy like 'Accumulate on weakness'>",
                    "capacity_strategy": "<specific advice on how to use remaining investment capacity, e.g., 'Scale in with 20% of remaining capacity ($X) over next 3 days' or 'Hold remaining capacity for better entry'>"
                },
                "reasoning": "<technical explanation of the decision>"
            }

            IMPORTANT: Output ONLY valid JSON. Start with { and end with }. No markdown. Do not include any text outside the JSON block."""
    }

    # Get ticker from state
    ticker = state["data"]["ticker"]

    # Get market data from state
    market_data = state["data"].get("market_data", {})
    current_price = market_data.get("current_price", 0)

    # Create the user message
    user_message = {
        "role": "user",
        "content": f"""Based on the team's analysis below, make your trading decision for {ticker}.
            
            Current Market Price: ${current_price:,.2f}

            Technical Analysis: {technical_message.content}
            Fundamental Analysis: {fundamentals_message.content}
            Sentiment Analysis: {sentiment_message.content}
            Valuation Analysis: {valuation_message.content}
            Risk Management: {risk_message.content}
            
            Current Portfolio:
            Cash: ${portfolio['cash']:,.2f}
            Current Position: {portfolio['stock']} shares of {ticker}

            Provide your decision as valid JSON only. Include the expert_insight section with actionable advice.
            Remember: action must be buy, sell, or hold. Only buy if cash available. Only sell if shares owned."""
    }

    # Get the completion from OpenRouter
    result = get_chat_completion([system_message, user_message])

    # If the API call fails, return a safe "hold" decision
    if result is None:
        result = '''
        {
            "action": "hold",
            "quantity": 0,
            "confidence": 0.5,
            "agent_signals": [
                {"agent_name": "Technical Analysis", "signal": "neutral", "confidence": "0%"},
                {"agent_name": "Fundamental Analysis", "signal": "neutral", "confidence": "0%"},
                {"agent_name": "Sentiment Analysis", "signal": "neutral", "confidence": "0%"},
                {"agent_name": "Valuation Analysis", "signal": "neutral", "confidence": "0%"},
                {"agent_name": "Risk Management", "signal": "hold", "confidence": "100%"}
            ],
            "expert_insight": {
                "headline": "System Overload: Defaulting to HOLD",
                "reasoning": "The AI advisor is currently experiencing high demand or a temporary service interruption. For your safety, we recommend holding your current position until the system is fully responsive.",
                "price_target": "N/A",
                "next_buy_level": "N/A",
                "allocation_advice": "Maintain current position",
                "strategy": "Wait for system recovery"
            },
            "reasoning": "OpenRouter/Gemini API call failed or timed out. Defaulting to HOLD for capital preservation."
        }
        '''

    # Create the portfolio management message
    message = HumanMessage(
        content=result,
        name="portfolio_management",
    )

    # Print the decision if the flag is set
    if show_reasoning:
        show_agent_reasoning(message.content, "Portfolio Management Agent")

    return {"messages": state["messages"] + [message]}
