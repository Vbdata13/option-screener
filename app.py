#!/usr/bin/env python3
"""
Streamlit UI for Option Trading System
Run with: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import os
from datetime import datetime
from data_collector import RobinhoodDataCollector
from option_screener import OptionScreener
from scoring_engine import ScoringEngine
from trade_recommender import TradeRecommender
from sector_mapper import get_sector_mapper


# Page config
st.set_page_config(
    page_title="Option Trade Recommender",
    page_icon="📊",
    layout="wide"
)

# Session state
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'recommendations' not in st.session_state:
    st.session_state.recommendations = None
if 'last_run' not in st.session_state:
    st.session_state.last_run = None


def main():
    st.title("📊 Option Trade Recommender")
    st.markdown("---")

    # Sidebar - Configuration
    with st.sidebar:
        st.header("⚙️ Settings")

        # Login
        st.subheader("Robinhood Login")
        username = st.text_input("Username", value=os.getenv("RH_USERNAME", ""))
        password = st.text_input("Password", type="password", value=os.getenv("RH_PASSWORD", ""))
        mfa = st.text_input("MFA Code (optional)", value=os.getenv("RH_MFA", ""))

        # Set env vars
        if username:
            os.environ["RH_USERNAME"] = username
        if password:
            os.environ["RH_PASSWORD"] = password
        if mfa:
            os.environ["RH_MFA"] = mfa

        st.markdown("---")

        # Portfolio settings
        st.subheader("Portfolio")
        nav = st.number_input("NAV ($)", value=100000, step=1000)

        st.markdown("---")

        # Filters - AGGRESSIVE PRESET
        st.subheader("Filters (Aggressive)")
        min_pop = st.slider("Min POP (%)", 50, 80, 60) / 100
        min_credit_ratio = st.slider("Min Credit/Loss", 0.2, 0.5, 0.33, 0.01)
        max_loss = st.number_input("Max Loss/Trade ($)", 100, 1000, 500, 50)
        max_quote_age = st.number_input("Max Quote Age (min)", 5, 30, 10)

        # Advanced filters
        st.subheader("Advanced Filters")
        min_dte = st.slider("Min DTE", 7, 60, 25)
        max_dte = st.slider("Max DTE", 15, 90, 45)
        target_delta_min = st.slider("Target Delta Min", 0.15, 0.35, 0.25, 0.05)
        target_delta_max = st.slider("Target Delta Max", 0.30, 0.50, 0.40, 0.05)
        min_iv_rank = st.slider("Min IV Rank", 0, 100, 40)
        max_spread_pct = st.slider("Max Spread %", 0.01, 0.10, 0.05, 0.01)

        st.markdown("---")

        # Portfolio constraints
        st.subheader("Portfolio Constraints")
        max_delta = st.slider("Max Portfolio Delta", 0.1, 1.0, 0.30, 0.05)
        min_vega = st.slider("Min Portfolio Vega", -0.5, 0.0, -0.05, 0.01)
        max_per_sector = st.number_input("Max Trades/Sector", 1, 5, 2)

        st.markdown("---")

        # Data collection
        st.subheader("Data Collection")
        days_out = st.slider("Data: Max DTE", 15, 60, 45)
        strikes_around = st.slider("Strikes Around ATM", 5, 20, 15)

    # Main content
    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("🎯 Ticker Selection")

        # Default tickers
        default_tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA",
                          "TSLA", "SPY", "QQQ", "JPM"]

        tickers_input = st.text_area(
            "Tickers to scan (comma-separated)",
            value=", ".join(default_tickers),
            height=100
        )

        tickers = [t.strip().upper() for t in tickers_input.split(",") if t.strip()]

        st.info(f"📌 Scanning {len(tickers)} tickers")

    with col2:
        st.subheader("📋 Status")
        if st.session_state.last_run:
            st.success(f"Last run: {st.session_state.last_run}")
        else:
            st.warning("No recommendations yet")

    # Run button
    st.markdown("---")

    if st.button("🚀 Generate Recommendations", type="primary", use_container_width=True):
        run_analysis(
            tickers=tickers,
            nav=nav,
            min_pop=min_pop,
            min_credit_ratio=min_credit_ratio,
            max_loss=max_loss,
            max_quote_age=max_quote_age,
            min_dte=min_dte,
            max_dte=max_dte,
            target_delta_min=target_delta_min,
            target_delta_max=target_delta_max,
            min_iv_rank=min_iv_rank,
            max_spread_pct=max_spread_pct,
            max_delta=max_delta,
            min_vega=min_vega,
            max_per_sector=max_per_sector,
            days_out=days_out,
            strikes_around=strikes_around
        )

    # Display results
    if st.session_state.recommendations is not None:
        display_recommendations(st.session_state.recommendations)


def run_analysis(tickers, nav, min_pop, min_credit_ratio, max_loss,
                max_quote_age, min_dte, max_dte, target_delta_min,
                target_delta_max, min_iv_rank, max_spread_pct,
                max_delta, min_vega, max_per_sector,
                days_out, strikes_around):
    """Run the complete analysis pipeline."""

    progress_bar = st.progress(0)
    status_text = st.empty()

    try:
        # Step 1: Collect data
        status_text.text("📥 Collecting data from Robinhood...")
        progress_bar.progress(10)

        collector = RobinhoodDataCollector(
            days_out=days_out,
            strikes_around_atm=strikes_around
        )

        collector.login()
        data = collector.collect_all_data(tickers)
        collector.logout()

        if not data['chains']:
            st.error("❌ No option chain data collected")
            return

        progress_bar.progress(30)

        # Step 2: Screen
        status_text.text("🔍 Screening candidates...")
        screener = OptionScreener(
            min_pop=min_pop,
            min_credit_ratio=min_credit_ratio,
            max_quote_age_minutes=max_quote_age,
            max_loss_per_trade=max_loss,
            min_dte=min_dte,
            max_dte=max_dte,
            target_delta_min=target_delta_min,
            target_delta_max=target_delta_max,
            min_iv_rank=min_iv_rank,
            max_spread_pct=max_spread_pct
        )

        candidates = screener.filter_chains(data['chains'])
        progress_bar.progress(50)

        if candidates.empty:
            st.warning("⚠️ No candidates passed screening")
            return

        st.info(f"✓ {len(candidates)} candidates passed filters")

        # Step 3: Score
        status_text.text("📊 Scoring candidates...")
        scorer = ScoringEngine()
        scored = scorer.score_candidates(candidates, data['historical'])
        progress_bar.progress(70)

        # Step 4: Select
        status_text.text("🎯 Selecting optimal trades...")
        recommender = TradeRecommender(
            nav=nav,
            max_delta=max_delta,
            min_vega=min_vega,
            max_per_sector=max_per_sector,
            num_trades=5
        )

        recommendations = recommender.select_trades(scored)
        progress_bar.progress(90)

        # Done
        st.session_state.recommendations = recommendations
        st.session_state.last_run = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        progress_bar.progress(100)
        status_text.text("✅ Analysis complete!")

        st.success(f"🎉 Found {len(recommendations)} recommendations")

    except Exception as e:
        st.error(f"❌ Error: {str(e)}")
        import traceback
        st.code(traceback.format_exc())


def display_recommendations(recs):
    """Display recommendations in a nice format."""

    st.markdown("---")
    st.header("📈 Trade Recommendations")

    if recs.empty:
        st.warning("⚠️ Fewer than 5 trades meet criteria, do not execute")
        return

    if len(recs) < 5:
        st.warning(f"⚠️ Only {len(recs)} trades found, do not execute")
        return

    # Portfolio metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Portfolio Delta", f"{recs.iloc[0]['portfolio_delta']:.3f}")
    with col2:
        st.metric("Portfolio Vega", f"{recs.iloc[0]['portfolio_vega']:.3f}")
    with col3:
        st.metric("Total Trades", len(recs))

    st.markdown("---")

    # Sector mapper
    sector_mapper = get_sector_mapper()

    # Display each trade
    for i, row in recs.iterrows():
        with st.expander(f"#{i+1} - {row['underlying']} - {row['option_type'].upper()} ${row['strike_price']}", expanded=True):
            col1, col2 = st.columns([2, 1])

            with col1:
                st.markdown(f"**Ticker:** {row['underlying']}")
                st.markdown(f"**Sector:** {sector_mapper.get_sector(row['underlying'])}")
                st.markdown(f"**Strategy:** Short {row['option_type'].upper()}")
                st.markdown(f"**Strike:** ${row['strike_price']:.2f}")

                exp_date = row['expiration_date']
                if hasattr(exp_date, 'date'):
                    exp_date = exp_date.date()
                st.markdown(f"**Expiration:** {exp_date}")
                st.markdown(f"**DTE:** {row['dte']} days")

            with col2:
                st.metric("POP", f"{row['pop']:.1%}")
                st.metric("Credit", f"${row['credit']:.0f}")
                st.metric("Max Loss", f"${row['max_loss']:.0f}")
                st.metric("Score", f"{row['model_score']:.3f}")

            # Greeks and scores
            col3, col4, col5 = st.columns(3)
            with col3:
                st.markdown(f"**Delta:** {row.get('delta', 0):.3f}")
                st.markdown(f"**Vega:** {row.get('vega', 0):.3f}")
            with col4:
                st.markdown(f"**Momentum Z:** {row['momentum_z']:.2f}")
                st.markdown(f"**Flow Z:** {row['flow_z']:.2f}")
            with col5:
                st.markdown(f"**Volume:** {int(row.get('volume', 0))}")
                st.markdown(f"**OI:** {int(row.get('open_interest', 0))}")

    # Download options
    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        csv = recs.to_csv(index=False)
        st.download_button(
            label="📥 Download CSV",
            data=csv,
            file_name=f"recommendations_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

    with col2:
        # Format as text
        text_output = format_text_output(recs, sector_mapper)
        st.download_button(
            label="📄 Download Text Report",
            data=text_output,
            file_name=f"recommendations_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            mime="text/plain"
        )


def format_text_output(recs, sector_mapper):
    """Format recommendations as text."""
    output = "="*80 + "\n"
    output += "OPTION TRADE RECOMMENDATIONS\n"
    output += "="*80 + "\n\n"

    for i, row in recs.iterrows():
        ticker = row['underlying']
        sector = sector_mapper.get_sector(ticker)
        strategy = f"Short {row['option_type'].upper()}"
        strike = row['strike_price']
        exp = row['expiration_date']
        if hasattr(exp, 'date'):
            exp = exp.date()
        pop = row['pop']
        credit = row['credit']
        max_loss = row['max_loss']

        output += f"{i+1}. {ticker} ({sector})\n"
        output += f"   Strategy: {strategy} ${strike}\n"
        output += f"   Expiration: {exp}\n"
        output += f"   POP: {pop:.1%} | Credit: ${credit:.0f} | Max Loss: ${max_loss:.0f}\n"
        output += f"   Score: {row['model_score']:.3f} | Momentum: {row['momentum_z']:.2f} | Flow: {row['flow_z']:.2f}\n"
        output += "\n"

    output += "-"*80 + "\n"
    output += f"Portfolio Delta: {recs.iloc[0]['portfolio_delta']:.3f}\n"
    output += f"Portfolio Vega: {recs.iloc[0]['portfolio_vega']:.3f}\n"
    output += "="*80 + "\n"

    return output


if __name__ == "__main__":
    main()
