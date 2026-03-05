"""
app.py - House Flip Deal Analyzer
Main Streamlit application entry point.
"""

import re

import anthropic
import streamlit as st
from dotenv import load_dotenv
import os

# Load environment variables from .env
load_dotenv()

N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

SECTION_HEADERS = [
    "VERDICT",
    "STRENGTHS",
    "RISKS",
    "RECOMMENDED OFFER RANGE",
    "DUE DILIGENCE CHECKLIST",
]

def _format_ai_response(text: str) -> str:
    """Clean raw Claude output for reliable st.markdown() rendering.

    Steps:
    1. Escape $ so Streamlit doesn't treat amounts as LaTeX.
    2. Normalise line endings and collapse runs of blank lines.
    3. Ensure each known section header sits on its own line with a
       blank line before it and is bolded.
    4. Ensure every bullet marker (•, -, *) starts on its own line
       so markdown renders a proper list instead of a wall of text.
    """
    # 1. Escape dollar signs
    text = text.replace("$", r"\$")

    # 2. Normalise CRLF → LF, then collapse 3+ blank lines to 2
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 3. Section headers → bold, preceded by a blank line
    for header in SECTION_HEADERS:
        # Match the header whether or not it already has surrounding whitespace
        text = re.sub(
            rf"(?m)^[ \t]*{re.escape(header)}[ \t]*:?[ \t]*$",
            f"\n\n**{header}**\n",
            text,
        )

    # 4. Pull bullet markers onto their own lines.
    #    Handles: "• item", "* item", "- item" that may be jammed
    #    against the previous sentence with no preceding newline.
    text = re.sub(r"[ \t]*([•\-\*])[ \t]+", r"\n- ", text)

    # 5. Final tidy: collapse excess blank lines again, strip edges
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

# ---------------------------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------------------------
# Set Streamlit page title, icon, and layout

st.set_page_config(
    page_title="House Flip Deal Analyzer",
    page_icon="🏠",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Header / Branding
# ---------------------------------------------------------------------------
# Display app title, subtitle, and any introductory copy

st.title("House Flip Deal Analyzer")
st.caption("Analyze potential fix-and-flip deals using AI-powered insights.")

# ---------------------------------------------------------------------------
# Deal Input Form
# ---------------------------------------------------------------------------

st.divider()

with st.form("deal_form"):
    st.subheader("Property Details")

    # --- Property Address (full width) ---
    address = st.text_input(
        "Property Address",
        value="123 Main St, Austin, TX 78701",
        placeholder="123 Main St, City, State ZIP",
    )

    st.subheader("Deal Financials")
    left, right = st.columns(2)

    with left:
        purchase_price = st.number_input(
            "Purchase Price ($)",
            min_value=0,
            value=180_000,
            step=1_000,
            format="%d",
            help="The price you intend to pay for the property.",
        )

        rehab_cost = st.number_input(
            "Estimated Rehab Cost ($)",
            min_value=0,
            value=45_000,
            step=1_000,
            format="%d",
            help="Total budget for repairs, materials, and contractor labor.",
        )

        arv = st.number_input(
            "After Repair Value / ARV ($)",
            min_value=0,
            value=310_000,
            step=1_000,
            format="%d",
            help="Estimated market value of the property after all renovations.",
        )

        holding_period = st.number_input(
            "Holding Period (months)",
            min_value=1,
            max_value=60,
            value=6,
            step=1,
            help="How many months you expect to own the property before selling.",
        )

    with right:
        monthly_holding_costs = st.number_input(
            "Monthly Holding Costs ($)",
            min_value=0,
            value=2_200,
            step=100,
            format="%d",
            help="Combined monthly costs: mortgage payment, property taxes, insurance, and utilities.",
        )

        financing_costs = st.number_input(
            "Financing Costs ($)",
            min_value=0,
            value=5_400,
            step=100,
            format="%d",
            help="Upfront loan costs: origination fees, points, and any broker fees.",
        )

        selling_costs_pct = st.number_input(
            "Selling Costs (% of ARV)",
            min_value=0.0,
            max_value=20.0,
            value=6.0,
            step=0.5,
            format="%.1f",
            help="Agent commissions, closing costs, and transfer taxes as a percentage of the sale price. Typically 6–8%.",
        )

        target_profit_margin = st.number_input(
            "Target Profit Margin (%)",
            min_value=0.0,
            max_value=100.0,
            value=15.0,
            step=1.0,
            format="%.1f",
            help="Minimum acceptable profit as a percentage of ARV. Used to evaluate whether this deal meets your investment criteria.",
        )

    st.divider()
    submitted = st.form_submit_button(
        "Analyze Deal",
        type="primary",
        use_container_width=True,
    )

# Bundle submitted values into a dict for downstream sections
deal_inputs = {
    "address": address,
    "purchase_price": purchase_price,
    "rehab_cost": rehab_cost,
    "arv": arv,
    "holding_period": holding_period,
    "monthly_holding_costs": monthly_holding_costs,
    "financing_costs": financing_costs,
    "selling_costs_pct": selling_costs_pct,
    "target_profit_margin": target_profit_margin,
}

# ---------------------------------------------------------------------------
# Deal Metrics Calculation
# ---------------------------------------------------------------------------

if submitted:
    # --- Core calculations ---
    total_holding_costs   = deal_inputs["monthly_holding_costs"] * deal_inputs["holding_period"]
    total_selling_costs   = (deal_inputs["selling_costs_pct"] / 100) * deal_inputs["arv"]
    total_costs           = (
        deal_inputs["purchase_price"]
        + deal_inputs["rehab_cost"]
        + total_holding_costs
        + deal_inputs["financing_costs"]
        + total_selling_costs
    )
    estimated_profit      = deal_inputs["arv"] - total_costs
    roi_pct               = (estimated_profit / total_costs * 100) if total_costs else 0
    cash_on_cash          = (
        estimated_profit
        / (deal_inputs["purchase_price"] + deal_inputs["rehab_cost"] + deal_inputs["financing_costs"])
        * 100
    ) if (deal_inputs["purchase_price"] + deal_inputs["rehab_cost"] + deal_inputs["financing_costs"]) else 0
    mao                   = deal_inputs["arv"] * 0.70 - deal_inputs["rehab_cost"]
    break_even_arv        = total_costs   # the minimum sale price to avoid a loss

    # --- Helper: format a dollar amount ---
    def fmt_dollar(val: float) -> str:
        return f"${val:,.2f}"

    def fmt_pct(val: float) -> str:
        return f"{val:.2f}%"

    # --- Metric cards (4-column layout, two rows) ---
    st.divider()
    st.subheader("Deal Metrics")

    r1c1, r1c2, r1c3, r1c4 = st.columns(4)

    r1c1.metric(
        "Estimated Profit",
        fmt_dollar(estimated_profit),
        help="ARV minus all costs (purchase + rehab + holding + financing + selling).",
    )
    r1c2.metric(
        "ROI",
        fmt_pct(roi_pct),
        help="Estimated profit as a percentage of total costs.",
    )
    r1c3.metric(
        "Cash-on-Cash Return",
        fmt_pct(cash_on_cash),
        help="Estimated profit as a percentage of out-of-pocket cash (purchase + rehab + financing costs).",
    )
    r1c4.metric(
        "Max Allowable Offer (70% Rule)",
        fmt_dollar(mao),
        help="ARV × 70% − rehab cost. The highest purchase price that keeps you within the traditional flip rule of thumb.",
    )

    r2c1, r2c2, r2c3, r2c4 = st.columns(4)

    r2c1.metric(
        "Total Holding Costs",
        fmt_dollar(total_holding_costs),
        help=f"Monthly holding costs × {deal_inputs['holding_period']} months.",
    )
    r2c2.metric(
        "Total Selling Costs",
        fmt_dollar(total_selling_costs),
        help=f"{deal_inputs['selling_costs_pct']}% of ARV.",
    )
    r2c3.metric(
        "Total All-In Costs",
        fmt_dollar(total_costs),
        help="Purchase + rehab + holding + financing + selling costs.",
    )
    r2c4.metric(
        "Break-Even ARV",
        fmt_dollar(break_even_arv),
        help="Minimum sale price needed to avoid a loss.",
    )

    # --- Color-coded deal verdict banner ---
    target_profit_dollar = (deal_inputs["target_profit_margin"] / 100) * deal_inputs["arv"]
    shortfall_pct        = ((target_profit_dollar - estimated_profit) / target_profit_dollar * 100) if target_profit_dollar else 0

    def esc(val: float) -> str:
        """Return a dollar-formatted string safe for st.success/warning/error markdown."""
        return fmt_dollar(val).replace("$", r"\$")

    if estimated_profit >= target_profit_dollar:
        st.success(
            f"**Deal meets your target.** "
            f"Estimated profit of {esc(estimated_profit)} "
            f"exceeds your {deal_inputs['target_profit_margin']:.1f}% target "
            f"({esc(target_profit_dollar)}) "
            f"by {esc(estimated_profit - target_profit_dollar)}."
        )
    elif shortfall_pct <= 5:
        st.warning(
            f"**Deal is close to your target.** "
            f"Estimated profit of {esc(estimated_profit)} "
            f"is {esc(target_profit_dollar - estimated_profit)} ({shortfall_pct:.1f}%) "
            f"below your {deal_inputs['target_profit_margin']:.1f}% target "
            f"({esc(target_profit_dollar)})."
        )
    else:
        st.error(
            f"**Deal misses your target.** "
            f"Estimated profit of {esc(estimated_profit)} "
            f"falls {esc(target_profit_dollar - estimated_profit)} ({shortfall_pct:.1f}%) "
            f"short of your {deal_inputs['target_profit_margin']:.1f}% target "
            f"({esc(target_profit_dollar)})."
        )

# ---------------------------------------------------------------------------
# N8N Webhook Integration
# ---------------------------------------------------------------------------
# On form submission, POST the deal data to the N8N_WEBHOOK_URL.
# The webhook will trigger downstream automations (e.g., CRM logging,
# comparable sales lookup, notification workflows).

# ---------------------------------------------------------------------------
# AI Analysis (Anthropic / Claude)
# ---------------------------------------------------------------------------

if submitted:
    SYSTEM_PROMPT = (
        "You are an expert real estate investment analyst specializing in house flipping. "
        "You have 20 years of experience evaluating fix-and-flip deals. "
        "Given the deal inputs and calculated metrics, provide a structured analysis. "
        "Be direct, specific, and opinionated — give a clear recommendation. "
        "Format your response in these exact sections: "
        "VERDICT (one sentence go/no-go with confidence level), "
        "STRENGTHS (2-3 bullet points), "
        "RISKS (2-3 bullet points), "
        "RECOMMENDED OFFER RANGE (specific dollar range with reasoning), "
        "and DUE DILIGENCE CHECKLIST (3-4 specific items to verify before closing)."
    )

    user_message = f"""Please analyze this fix-and-flip deal:

PROPERTY
Address: {deal_inputs['address']}

DEAL INPUTS
Purchase Price:          {fmt_dollar(deal_inputs['purchase_price'])}
Estimated Rehab Cost:    {fmt_dollar(deal_inputs['rehab_cost'])}
After Repair Value (ARV):{fmt_dollar(deal_inputs['arv'])}
Holding Period:          {deal_inputs['holding_period']} months
Monthly Holding Costs:   {fmt_dollar(deal_inputs['monthly_holding_costs'])}
Financing Costs:         {fmt_dollar(deal_inputs['financing_costs'])}
Selling Costs:           {deal_inputs['selling_costs_pct']:.1f}% of ARV ({fmt_dollar(total_selling_costs)})
Target Profit Margin:    {deal_inputs['target_profit_margin']:.1f}% ({fmt_dollar(target_profit_dollar)})

CALCULATED METRICS
Total Holding Costs:     {fmt_dollar(total_holding_costs)}
Total Selling Costs:     {fmt_dollar(total_selling_costs)}
Total All-In Costs:      {fmt_dollar(total_costs)}
Estimated Profit:        {fmt_dollar(estimated_profit)}
ROI:                     {fmt_pct(roi_pct)}
Cash-on-Cash Return:     {fmt_pct(cash_on_cash)}
Max Allowable Offer (70% Rule): {fmt_dollar(mao)}
Break-Even ARV:          {fmt_dollar(break_even_arv)}
Meets Target Margin:     {'Yes' if estimated_profit >= target_profit_dollar else 'No'}
"""

    st.divider()
    with st.container():
        st.subheader("AI Analysis")
        st.caption(
            "Powered by Claude AI. The following analysis is generated based on the deal inputs "
            "and calculated metrics above. Always verify with your own due diligence."
        )

        if not ANTHROPIC_API_KEY:
            st.error(
                "ANTHROPIC_API_KEY is not set. Add it to your .env file and restart the app."
            )
        else:
            try:
                with st.spinner("Analyzing deal with Claude..."):
                    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
                    message = client.messages.create(
                        model="claude-sonnet-4-20250514",
                        max_tokens=1024,
                        system=SYSTEM_PROMPT,
                        messages=[{"role": "user", "content": user_message}],
                    )
                    ai_response = _format_ai_response(message.content[0].text)

                st.markdown(ai_response)

            except anthropic.AuthenticationError:
                st.error(
                    "Invalid API key. Check that ANTHROPIC_API_KEY in your .env file is correct."
                )
            except anthropic.RateLimitError:
                st.error(
                    "Anthropic rate limit reached. Wait a moment and try again."
                )
            except anthropic.APIConnectionError:
                st.error(
                    "Could not connect to the Anthropic API. Check your internet connection and try again."
                )
            except anthropic.APIError as e:
                st.error(f"Anthropic API error: {e}")

# ---------------------------------------------------------------------------
# Results Display
# ---------------------------------------------------------------------------
# Render the calculated metrics and AI analysis in a clean, readable layout:
#   - Metric cards / KPI tiles
#   - Profit/loss breakdown table
#   - AI narrative analysis section
#   - Option to export results as PDF or CSV

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------

st.divider()
st.caption("Built with Claude AI + Streamlit | House Flip Deal Analyzer")
