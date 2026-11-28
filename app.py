"""
Profitflow Live Trading
Style inspired by Telegram trade history bot
"""

import streamlit as st
import pandas as pd
import numpy as np
import time
import hashlib
from datetime import datetime, timezone, timedelta

st.set_page_config(
    page_title="Profitflow Live Trading",
    page_icon="📊",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# ==================== Style (close to Telegram look) ====================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'JetBrains Mono', 'Courier New', monospace;
    }

    .stApp {
        background-color: #0e0e0e;
        color: #e0e0e0;
    }

    /* Hide Streamlit UI as much as possible */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    [data-testid="stToolbar"] {display: none !important;}
    [data-testid="stDecoration"] {display: none !important;}
    [data-testid="stStatusWidget"] {display: none !important;}
    [data-testid="stHeader"] {display: none !important;}
    .stDeployButton {display: none !important;}
    #root > div:nth-child(1) > div > div > div > div > section > div {padding-top: 0;}
    .block-container {padding-top: 1.2rem; max-width: 680px;}

    .header-box {
        background: #161616;
        border: 1px solid #2a2a2a;
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 16px;
        text-align: center;
    }

    .header-title {
        font-size: 1.15rem;
        font-weight: 600;
        color: #ffffff;
        margin-bottom: 4px;
    }

    .header-sub {
        font-size: 0.8rem;
        color: #888;
    }

    .trade-box {
        background: #161616;
        border: 1px solid #2a2a2a;
        border-radius: 8px;
        padding: 11px 14px;
        margin-bottom: 7px;
        font-size: 0.88rem;
        line-height: 1.55;
        font-family: 'JetBrains Mono', monospace;
    }

    .trade-buy {
        border-left: 3px solid #00c853;
    }
    .trade-sell {
        border-left: 3px solid #ff5252;
    }

    .trade-meta {
        color: #777;
        font-size: 0.8rem;
    }

    .pager {
        display: flex;
        justify-content: center;
        gap: 10px;
        margin-top: 14px;
        margin-bottom: 10px;
    }

    div[data-testid="stMetric"] {
        background: #161616;
        border: 1px solid #2a2a2a;
        border-radius: 8px;
        padding: 8px 12px;
    }
    div[data-testid="stMetricValue"] {
        color: #00e5ff !important;
        font-size: 1.2rem !important;
    }

    .stButton > button {
        background: #1e1e1e;
        color: #ddd;
        border: 1px solid #333;
        border-radius: 6px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.85rem;
    }
    .stButton > button:hover {
        border-color: #00e5ff;
        color: #00e5ff;
    }
</style>
""", unsafe_allow_html=True)

# ==================== Config ====================
SYMBOLS = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT"]
BASE = {
    "BTC/USDT": 95000.0,
    "ETH/USDT": 3500.0,
    "SOL/USDT": 230.0,
    "BNB/USDT": 650.0,
}
PAGE_SIZE = 10
MIN_USD = 10000
MAX_USD = 60000

# ==================== Session ====================
if "trades" not in st.session_state:
    st.session_state.trades = []
    st.session_state.prices = BASE.copy()
    st.session_state.page = 0
    st.session_state.last_gen = datetime.now() - timedelta(seconds=15)
    st.session_state.auto_trade = True
    st.session_state.initialized = False

# ==================== Trade Generator (same spirit as the bot file) ====================
def next_price(sym: str) -> float:
    p = st.session_state.prices.get(sym, BASE[sym])
    p *= 1 + np.random.normal(0, 0.006)
    st.session_state.prices[sym] = p
    return p * (1 + np.random.uniform(-0.005, 0.005))


def make_trade(sym: str, ts: datetime | None = None):
    if ts is None:
        ts = datetime.now(timezone.utc)
    price = next_price(sym)
    cost = np.random.uniform(MIN_USD, MAX_USD)
    amount = cost / price
    side = np.random.choice(["buy", "sell"])
    return {
        "id": f"{sym}:{ts.timestamp()}:{np.random.randint(0,99999)}",
        "ts": ts,
        "symbol": sym,
        "side": side,
        "price": round(price, 4),
        "amount": float(f"{amount:.6g}"),
        "cost": round(cost, 2),
    }


def generate_trades():
    """First run: create 30 past trades. Later: add 0-2 new ones."""
    now = datetime.now(timezone.utc)
    if not st.session_state.initialized:
        for i in range(30, 0, -1):
            ts = now - timedelta(seconds=i * 90)
            st.session_state.trades.append(make_trade(np.random.choice(SYMBOLS), ts))
        st.session_state.initialized = True
        st.session_state.last_gen = now
        return

    # Add new trades periodically
    if (now - st.session_state.last_gen).total_seconds() >= 8:
        n = np.random.choice([0, 1, 1, 2])
        for _ in range(n):
            st.session_state.trades.append(make_trade(np.random.choice(SYMBOLS), now))
        st.session_state.last_gen = now

    # Keep max 200 trades
    if len(st.session_state.trades) > 200:
        st.session_state.trades = st.session_state.trades[-200:]


# ==================== Render ====================
generate_trades()

trades = st.session_state.trades
total = len(trades)
pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
page = min(max(st.session_state.page, 0), pages - 1)
st.session_state.page = page

start = page * PAGE_SIZE
end = start + PAGE_SIZE
page_trades = list(reversed(trades))[start:end]   # newest first

# Header
now_str = datetime.now(timezone.utc).strftime("%H:%M:%S")
st.markdown(f"""
<div class="header-box">
    <div class="header-title">📊 Profitflow Live Trading</div>
    <div class="header-sub">{total} trades · Last update {now_str} UTC · Auto-refresh</div>
</div>
""", unsafe_allow_html=True)

# Controls - only page navigation
c1, c2, c3 = st.columns([1, 1, 1])
with c1:
    if st.button("⬅️ Prev", use_container_width=True) and page > 0:
        st.session_state.page -= 1
        st.rerun()
with c2:
    st.markdown(
        f"<div style='text-align:center;padding:8px;color:#aaa;'>{page+1} / {pages}</div>",
        unsafe_allow_html=True
    )
with c3:
    if st.button("Next ➡️", use_container_width=True) and page < pages - 1:
        st.session_state.page += 1
        st.rerun()

st.markdown("")

# Trade list (exactly like the Telegram style)
if not page_trades:
    st.info("No trades yet")
else:
    for t in page_trades:
        icon = "🟢" if t["side"] == "buy" else "🔴"
        side = t["side"].upper()
        ts_str = t["ts"].strftime("%m-%d %H:%M")
        cls = "trade-buy" if t["side"] == "buy" else "trade-sell"
        st.markdown(f"""
        <div class="trade-box {cls}">
            {icon} <b>{t['symbol']}</b> {side}<br>
            <span class="trade-meta">{ts_str} UTC</span><br>
            {t['amount']:g} @ {t['price']:g} = <b>${t['cost']:,.2f}</b>
        </div>
        """, unsafe_allow_html=True)

# Footer info
st.markdown(f"""
<div style="text-align:center; color:#555; font-size:0.75rem; margin-top:18px;">
    Auto-updating every few seconds
</div>
""", unsafe_allow_html=True)

# Auto refresh
time.sleep(4)
st.rerun()
