# Agentic Market Strategy 🚀

A premium AI-powered investment advisor and stock analysis dashboard. This system leverages multiple autonomous agents to provide real-time stock insights, technical and fundamental analysis, and personalized portfolio-based risk management.

## ✨ Core Features

### 🏢 Intelligent Dashboard
- **Modern UI**: A high-performance, dark-themed dashboard built with Dash and Bootstrap.
- **Trending Stocks Grid**: A real-time grid of popular stocks with live price updates and click-to-analyze functionality.
- **Hero Insights**: Instant "Official Signals" (Buy/Sell/Hold) with AI-generated headlines and reasoning.

### 🤖 Multi-Agent Intelligence
Six specialized agents work in parallel to evaluate every stock:
1. **Market Data Agent**: Fetches real-time and historical data from Finnhub & Tiingo.
2. **Technical Analyst**: Evaluates price trends, momentum (RSI), and volume patterns.
3. **Fundamentals Analyst**: Reviews financial health, growth metrics, and valuation ratios.
4. **Sentiment Analyst**: Gauges market mood by analyzing the latest news via Gemini AI.
5. **Risk Manager**: Calculates personalized position sizing based on *your* actual portfolio cash and shares.
6. **Portfolio Manager**: Synthesizes all signals into a final expert strategy and entry/target levels.

### 💼 Portfolio-Aware Analytics
- **Investment Capacity**: Calculates "Remaining Capacity" based on portfolio concentration and risk limits.
- **Custom Strategies**: AI provides specific advice on how to use remaining capital based on current market conditions.
- **Live Performance**: Deep integration with user-provided cash and share counts for accurate position sizing.

### 🔄 Real-time Progress Tracking
- **Multi-step Loading Bar**: Watch the agents "think" in real-time. The dashboard tracks every step from data fetching to final strategy finalization.
- **Asynchronous Engine**: Background processing ensures the UI stays smooth and responsive during complex analysis.

---

## 🏗️ System Architecture

The system utilizes **LangGraph** to orchestrate the agentic workflow:

```mermaid
graph TD
    MD[Market Data Agent] --> TA[Technical Analyst]
    MD --> FA[Fundamentals Analyst]
    MD --> SA[Sentiment Analyst]
    MD --> VA[Valuation Agent]
    TA --> RM[Risk Manager]
    FA --> RM
    SA --> RM
    VA --> RM
    RM --> PM[Portfolio Manager]
    PM --> Dashboard[Interactive UI]
```

---

## 🔧 Installation & Setup

### 1. Prerequisites
- Python 3.9+
- [Poetry](https://python-poetry.org/) (Recommended)

### 2. Environment Variables
Create a `.env` file in the root directory:
```bash
GEMINI_API_KEY=your_gemini_key
FINNHUB_API_KEY=your_finnhub_key
TIINGO_API_KEY=your_tiingo_key
GEMINI_MODEL=gemini-flash-latest
```

### 3. Quick Start
```bash
# Install dependencies
poetry install

# Launch the Dashboard
python src/dashboard.py
```
Visit `http://127.0.0.1:8050` to start analyzing.

---

## 📋 Disclaimer
This project is for **educational and research purposes only**. It is not intended for real trading or financial advice. Always consult with a certified financial advisor before making investment decisions.

---
**Developed by Barath Ravichander**
