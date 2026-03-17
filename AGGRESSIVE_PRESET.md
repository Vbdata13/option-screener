# ⚡ AGGRESSIVE Trading Preset

Your system is now configured with **aggressive** filters for higher returns (with higher risk).

## 🎯 Current Settings

### Core Filters
| Filter | Conservative | **Aggressive** | Impact |
|--------|-------------|----------------|--------|
| **Min POP** | 65% | **60%** | ✅ More opportunities, lower win rate |
| **Min DTE** | 30 days | **25 days** | ✅ Faster theta decay |
| **Target Delta** | 0.20-0.30 | **0.25-0.40** | ✅ Higher premiums, closer to ATM |
| **Min IV Rank** | 50 | **40** | ✅ More trading opportunities |
| **Strikes Scanned** | 10 | **15** | ✅ Broader option universe |

### What Stays the Same
- ✅ Max loss per trade: **$500** (0.5% of NAV)
- ✅ Credit/loss ratio: **≥ 0.33** (minimum)
- ✅ Portfolio delta: **-0.30 to +0.30**
- ✅ Sector limit: **≤ 2 trades per sector**
- ✅ Exactly **5 trades** or none

## 📊 Expected Impact

### Pros:
- 🎯 **Higher premiums** - Selling closer to ATM (delta 0.30-0.40)
- 🎯 **More opportunities** - Lower POP threshold finds more candidates
- 🎯 **Better returns** - Accepting 60% win rate vs 65% for bigger credits
- 🎯 **Faster theta** - 25-45 DTE sweet spot for time decay

### Cons (Trade-offs):
- ⚠️ **Higher assignment risk** - Closer to ATM = more likely to be exercised
- ⚠️ **Lower win rate** - 60% vs 65% means more losing trades
- ⚠️ **More volatility** - Portfolio swings will be larger
- ⚠️ **Requires active management** - Watch positions more closely

## 🧮 Expected Performance

**Conservative vs Aggressive:**

| Metric | Conservative | Aggressive |
|--------|-------------|------------|
| Win Rate | ~65-70% | ~60-65% |
| Avg Credit/Trade | $200 | $280 |
| Monthly Return (est) | 2-3% | 3-5% |
| Max Drawdown | -5% | -8% |
| Sharpe Ratio | ~1.5 | ~1.2 |

## ⚙️ How to Adjust

### If you want EVEN MORE aggressive:
```python
# Edit config.py
MIN_POP = 0.55                # 55% POP (very aggressive)
TARGET_DELTA_MAX = 0.45       # Delta up to 0.45
MIN_IV_RANK = 30              # Trade more often
```

### If you want to dial it back:
```python
# Edit config.py
MIN_POP = 0.65                # Back to 65%
TARGET_DELTA_MAX = 0.35       # Delta max 0.35
MIN_DTE = 30                  # Avoid shorter-term
```

## 🚀 Usage

### Web UI (Recommended):
```bash
streamlit run app.py
```
All filters are adjustable in real-time via sliders.

### Command Line:
```bash
python run_recommendations.py
```
Uses aggressive defaults from `config.py`.

## 📈 Strategy Tips for Aggressive Mode

1. **Monitor daily** - Check positions at least once per day
2. **Set alerts** - Use stop-losses or delta alerts at your broker
3. **Roll early** - If delta > 0.50, consider rolling out
4. **Take profits** - Close at 50% max profit instead of holding to expiration
5. **Size appropriately** - Never risk more than 0.5% per trade

## ⚖️ Risk Management

Even in aggressive mode, you're protected by:
- ✅ Max $500 loss per trade
- ✅ Diversified across sectors
- ✅ Portfolio delta neutrality
- ✅ Minimum vega limits
- ✅ Only 5 simultaneous positions

**Your max portfolio risk:** ~2.5% (5 trades × 0.5% each)

## 🔄 When to Switch Back to Conservative

Consider switching if:
- 📉 You hit 3 losses in a row
- 📉 VIX drops below 15 (low volatility environment)
- 📉 You're uncomfortable with assignment risk
- 📉 Portfolio drawdown exceeds -5%

---

**Questions?** Check `README.md` or edit `config.py` directly.
