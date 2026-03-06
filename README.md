# 🏠 House Flip Deal Analyzer

> AI-powered fix-and-flip deal analysis tool built with Claude AI + Streamlit

## Overview

This tool helps real estate investors quickly evaluate house flip deals by calculating key financial metrics and generating a structured AI-powered analysis using Claude. Enter your deal numbers, hit Analyze Deal, and get an instant go/no-go verdict alongside a full breakdown of profit, ROI, and risk factors. Built as a practical AI engineering project by a real estate investor with 10+ years of experience flipping properties in Las Vegas.

## Features

- Deal input form with 8 financial parameters (purchase price, rehab cost, ARV, holding period, and more)
- Automatic calculation of:
  - Estimated Profit
  - ROI & Cash-on-Cash Return
  - Max Allowable Offer (70% Rule)
  - Total Holding, Selling, and All-In Costs
  - Break-Even ARV
- Color-coded go/no-go verdict banner (green / yellow / red) based on your target profit margin
- AI-powered deal analysis from Claude Sonnet covering:
  - Verdict with confidence level
  - Strengths & Risks
  - Recommended offer range
  - Due diligence checklist

## Tech Stack

| Layer | Technology |
|---|---|
| App framework | Python + Streamlit |
| AI analysis | Anthropic Claude API (`claude-sonnet-4-20250514`) |
| Environment config | python-dotenv |

## Getting Started

### Prerequisites

- Python 3.8+
- Anthropic API key — get one at [console.anthropic.com](https://console.anthropic.com)

### Installation

```bash
# 1. Clone the repo
git clone https://github.com/zparker68/flip-deal-analyzer.git
cd flip-deal-analyzer

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up your environment
cp .env.example .env
# Open .env and replace the placeholder with your real Anthropic API key

# 4. Run the app
streamlit run app.py
```

The app will open at `http://localhost:8501`.

## Usage

1. **Enter property details** — fill in the address, purchase price, estimated rehab cost, ARV, holding period, and cost parameters
2. **Click "Analyze Deal"** — all metrics calculate instantly and the AI analysis begins
3. **Review your results** — check the metric cards, read the color-coded verdict banner, and scroll down to the full Claude AI analysis with strengths, risks, recommended offer range, and due diligence checklist

## Project Structure

```
flip-deal-analyzer/
├── app.py              # Main Streamlit application (form, metrics, AI analysis)
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template (safe to commit)
├── .env                # Your local secrets — never committed
├── .gitignore          # Excludes .env, __pycache__, .DS_Store, *.pyc
└── README.md           # This file
```

## About

Built by **Zac Parker** as part of an AI engineering portfolio. Real estate investor and house flipper transitioning into AI engineering — this tool is used in actual deal evaluation, not just as a demo project.

- GitHub: [github.com/zparker68](https://github.com/zparker68)
