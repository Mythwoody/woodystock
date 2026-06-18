import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
import xml.etree.ElementTree as ET
from datetime import datetime
import warnings
warnings.filterwarnings("ignore")

# ─── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="台股量化儀表板",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Session State Init ────────────────────────────────────────────────────────
import json as _json
import os as _os

_WATCHLIST_FILE = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "watchlist.json")
_DEFAULT_WATCHLIST = ["2330", "2303", "3481", "2382", "2344"]

def _load_watchlist() -> list:
    """從磁碟讀取自選股，檔案不存在則用預設清單。"""
    try:
        if _os.path.exists(_WATCHLIST_FILE):
            with open(_WATCHLIST_FILE, "r", encoding="utf-8") as f:
                data = _json.load(f)
            if isinstance(data, list) and data:
                return data
    except Exception:
        pass
    return list(_DEFAULT_WATCHLIST)

def _save_watchlist(wl: list) -> None:
    """將自選股清單寫入磁碟（與 .py 同目錄的 watchlist.json）。"""
    try:
        with open(_WATCHLIST_FILE, "w", encoding="utf-8") as f:
            _json.dump(wl, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

if "watchlist" not in st.session_state:
    st.session_state.watchlist = _load_watchlist()

# Counter trick: increment to force a new widget key, clearing the input box
if "_input_counter" not in st.session_state:
    st.session_state._input_counter = 0


# ─── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Inter:wght@300;400;500;600;700&display=swap');
  :root {
    --bg-primary:#0d1117; --bg-secondary:#161b22; --bg-card:#1c2128;
    --border:#30363d; --text-primary:#e6edf3; --text-muted:#6e7681;
    --accent-blue:#58a6ff; --accent-green:#3fb950; --accent-red:#f85149;
    --accent-yellow:#d29922; --accent-purple:#bc8cff;
    --mono:'JetBrains Mono',monospace; --sans:'Inter',sans-serif;
  }
  html,body,[class*="css"]{font-family:var(--sans);background-color:var(--bg-primary)!important;color:var(--text-primary)!important;}
  .stApp{background-color:var(--bg-primary)!important;}
  [data-testid="stSidebar"]{background-color:var(--bg-secondary)!important;border-right:1px solid var(--border)!important;}
  [data-testid="stSidebar"] *{color:var(--text-primary)!important;}
  .stTextInput input{background-color:var(--bg-card)!important;border:1px solid var(--border)!important;color:var(--text-primary)!important;border-radius:6px!important;font-family:var(--mono)!important;}
  .stTextInput input:focus{border-color:var(--accent-blue)!important;box-shadow:0 0 0 3px rgba(88,166,255,0.1)!important;}
  .stRadio label{color:var(--text-primary)!important;}
  .stDataFrame{border:1px solid var(--border)!important;border-radius:8px!important;overflow:hidden;}
  [data-testid="stMetric"]{background-color:var(--bg-card)!important;border:1px solid var(--border)!important;border-radius:10px!important;padding:16px!important;}
  hr{border-color:var(--border)!important;margin:12px 0!important;}
  ::-webkit-scrollbar{width:6px;height:6px;}
  ::-webkit-scrollbar-track{background:var(--bg-secondary);}
  ::-webkit-scrollbar-thumb{background:var(--border);border-radius:3px;}
  .section-title{font-family:var(--mono);font-size:11px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--text-muted);margin:20px 0 10px 0;padding-bottom:6px;border-bottom:1px solid var(--border);}
  .score-card{background:linear-gradient(135deg,var(--bg-card) 0%,#1a2332 100%);border:1px solid var(--border);border-radius:12px;padding:20px 24px;text-align:center;position:relative;overflow:hidden;}
  .score-card::before{content:'';position:absolute;top:0;left:0;right:0;height:2px;background:linear-gradient(90deg,var(--accent-blue),var(--accent-purple));}
  .score-number{font-family:var(--mono);font-size:42px;font-weight:700;color:var(--accent-blue);line-height:1;margin:8px 0 4px;}
  .score-label{font-size:10px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:var(--text-muted);}
  .metric-card{background-color:var(--bg-card);border:1px solid var(--border);border-radius:10px;padding:16px 20px;height:100%;}
  .metric-label{font-size:10px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:var(--text-muted);margin-bottom:8px;}
  .metric-value{font-family:var(--mono);font-size:24px;font-weight:700;color:var(--text-primary);line-height:1;}
  .metric-value.up{color:var(--accent-red);}
  .metric-value.down{color:var(--accent-green);}
  .stock-row{background-color:var(--bg-card);border:1px solid var(--border);border-radius:8px;padding:10px 14px;margin-bottom:6px;}
  .stock-ticker{font-family:var(--mono);font-size:13px;font-weight:700;color:var(--accent-blue);}
  .stock-name{font-size:11px;color:var(--text-muted);}
  .stock-price{font-family:var(--mono);font-size:14px;font-weight:600;}
  .up-pct{color:var(--accent-red);}
  .down-pct{color:var(--accent-green);}
  .sidebar-logo{font-family:var(--mono);font-size:16px;font-weight:700;color:var(--accent-blue);letter-spacing:.05em;padding:8px 0 16px 0;border-bottom:1px solid var(--border);margin-bottom:16px;}
  .tag{display:inline-block;background-color:rgba(88,166,255,.1);border:1px solid rgba(88,166,255,.3);border-radius:4px;padding:2px 8px;font-size:11px;font-family:var(--mono);color:var(--accent-blue);margin-right:6px;}
  .poc-badge{display:inline-flex;align-items:center;gap:8px;background:rgba(248,81,73,.08);border:1px solid rgba(248,81,73,.4);border-radius:6px;padding:5px 12px;font-family:var(--mono);font-size:12px;font-weight:700;color:#f85149;margin-right:8px;}
  .va-badge{display:inline-flex;align-items:center;gap:8px;background:rgba(88,166,255,.08);border:1px solid rgba(88,166,255,.4);border-radius:6px;padding:5px 12px;font-family:var(--mono);font-size:12px;font-weight:700;color:#58a6ff;}
  .main-title{font-family:var(--mono);font-size:13px;font-weight:700;color:var(--accent-blue);letter-spacing:.08em;text-transform:uppercase;}
  .main-subtitle{font-size:28px;font-weight:700;color:var(--text-primary);margin-top:2px;line-height:1.2;}
  .news-card{background-color:var(--bg-card);border:1px solid var(--border);border-left:3px solid var(--accent-blue);border-radius:0 8px 8px 0;padding:12px 16px;margin-bottom:10px;}
  .news-title a{color:var(--text-primary)!important;text-decoration:none!important;font-size:14px;font-weight:500;line-height:1.4;}
  .news-title a:hover{color:var(--accent-blue)!important;}
  .news-meta{font-size:11px;color:var(--text-muted);margin-top:6px;font-family:var(--mono);}
  .chip-note{font-size:10px;color:var(--text-muted);margin-top:8px;padding:8px 12px;background:rgba(13,17,23,.6);border-left:2px solid var(--border);border-radius:0 4px 4px 0;}
</style>
""", unsafe_allow_html=True)

# ─── Constants ─────────────────────────────────────────────────────────────────
STOCK_NAMES = {
    # 半導體
    "2330":"台積電","2303":"聯電","2454":"聯發科","2379":"瑞昱",
    "2408":"南亞科","3034":"聯詠","2337":"旺宏","2344":"華邦電",
    "3711":"日月光","2376":"技嘉","3008":"大立光","2356":"英業達",
    "2449":"京元電","6770":"力積電","4966":"譜瑞-KY",
    # 電子/零組件
    "2317":"鴻海","2382":"廣達","4938":"和碩","2357":"華碩",
    "2308":"台達電","2301":"光寶科","2353":"宏碁","2327":"國巨",
    "2395":"研華","3045":"台灣大","2376":"技嘉","2365":"昆盈",
    # 面板/光電
    "3481":"群創","2409":"友達",
    # 通訊/電信
    "2412":"中華電","4904":"遠傳","3045":"台灣大",
    # 傳產/石化
    "6505":"台塑化","1301":"台塑","1303":"南亞","1326":"台化",
    "2002":"中鋼","1402":"遠東新","2912":"統一超",
    # 金融
    "2881":"富邦金","2882":"國泰金","2891":"中信金","2886":"兆豐金",
    "2884":"玉山金","2885":"元大金","2892":"第一金","2880":"華南金",
    "2888":"新光金","2890":"永豐金","5876":"上海商銀","5880":"合庫金",
    # 食品/民生
    "1216":"統一","2912":"統一超","1210":"大成","2915":"潤泰全",
    # 汽車/其他
    "2207":"和泰車","2208":"台船","1590":"亞德客-KY",
}
RECOMMEND_POOL = ["2330","2454","2382","3711","2317","2308","3008","2357","2379","4938"]

# ─── Helper Functions ──────────────────────────────────────────────────────────

def resolve_ticker(code: str):
    code = code.strip()
    for suffix in [".TW", ".TWO"]:
        ts = code + suffix
        t  = yf.Ticker(ts)
        try:
            fi = t.fast_info
            if hasattr(fi, "last_price") and fi.last_price and fi.last_price > 0:
                return ts, t
        except Exception:
            pass
    return code + ".TW", yf.Ticker(code + ".TW")


@st.cache_data(ttl=86400)   # name rarely changes; cache for 24 h
def _fetch_name_from_yf(ticker_str: str, code: str) -> str:
    """Fetch shortName from yfinance, cached separately for 24h."""
    try:
        t     = yf.Ticker(ticker_str)
        info  = t.fast_info          # fast_info has no name; fall back to info
        short = ""
        try:
            full_info = t.info
            short = full_info.get("shortName") or full_info.get("longName") or ""
        except Exception:
            pass
        for suffix in [" Corporation", " Corp.", " Co., Ltd.", " Co.,Ltd.",
                       " Ltd.", " Inc.", ", Inc.", " Co.", "Corporation"]:
            short = short.replace(suffix, "")
        return short.strip() or code
    except Exception:
        return code


def _resolve_name(code: str, ticker) -> str:
    """Try STOCK_NAMES dict first (instant), then cached yfinance lookup."""
    name = STOCK_NAMES.get(code)
    if name:
        return name
    ts = getattr(ticker, "ticker", code)
    return _fetch_name_from_yf(ts, code)


@st.cache_data(ttl=120)
def fetch_quote(code: str) -> dict:
    ts, ticker = resolve_ticker(code)
    try:
        # fast_info is a single lightweight call — much faster than history()
        fi    = ticker.fast_info
        price = float(fi.last_price) if fi.last_price else None
        prev  = float(fi.previous_close) if hasattr(fi, "previous_close") and fi.previous_close else price
        pct   = (price - prev) / prev * 100 if (price and prev) else 0
        name  = _resolve_name(code, ticker)
        return {"code": code, "ticker": ts, "price": price, "pct": pct, "name": name}
    except Exception:
        try:
            hist  = ticker.history(period="3d")
            name  = _resolve_name(code, ticker)
            if hist.empty:
                return {"code":code,"ticker":ts,"price":None,"pct":0,"name":name}
            price = float(hist["Close"].iloc[-1])
            prev  = float(hist["Close"].iloc[-2]) if len(hist) > 1 else price
            pct   = (price - prev) / prev * 100 if prev else 0
            return {"code":code,"ticker":ts,"price":price,"pct":pct,"name":name}
        except Exception:
            return {"code":code,"ticker":ts,"price":None,"pct":0,
                    "name":STOCK_NAMES.get(code, code)}


@st.cache_data(ttl=600)   # 10-min cache — daily data changes only at close
def fetch_history(ticker_str: str, period: str = "6mo") -> pd.DataFrame:
    t  = yf.Ticker(ticker_str)
    df = t.history(period=period, auto_adjust=True, prepost=False)
    df.index = pd.to_datetime(df.index).tz_localize(None)
    return df


@st.cache_data(ttl=3600)  # fundamentals change infrequently
def fetch_fundamentals(ticker_str: str) -> dict:
    try:
        info = yf.Ticker(ticker_str).info
        return {
            "pe":  info.get("trailingPE"),
            "pb":  info.get("priceToBook"),
            "52wHigh": info.get("fiftyTwoWeekHigh"),
            "52wLow":  info.get("fiftyTwoWeekLow"),
        }
    except Exception:
        return {}


def compute_vp(df: pd.DataFrame, bins: int = 60):
    """
    Volume Profile — vectorised NumPy implementation (5-10x faster than row loop).
    """
    if df is None or df.empty:
        return pd.DataFrame()
    pmin, pmax = float(df["Low"].min()), float(df["High"].max())
    if pmin >= pmax:
        return pd.DataFrame()

    edges   = np.linspace(pmin, pmax, bins + 1)
    centers = (edges[:-1] + edges[1:]) / 2
    vols    = np.zeros(bins)

    lo_arr  = df["Low"].values.astype(float)
    hi_arr  = df["High"].values.astype(float)
    vol_arr = df["Volume"].values.astype(float)
    span_arr = hi_arr - lo_arr

    for i in range(bins):
        e_lo = edges[i]
        e_hi = edges[i + 1]
        # overlap of [lo_arr, hi_arr] with [e_lo, e_hi]
        ov = np.maximum(0.0, np.minimum(hi_arr, e_hi) - np.maximum(lo_arr, e_lo))
        # avoid div-by-zero for doji candles
        safe_span = np.where(span_arr > 0, span_arr, 1.0)
        contrib   = np.where(span_arr > 0, vol_arr * ov / safe_span, 0.0)
        vols[i]   = contrib.sum()

    return pd.DataFrame({"price": centers, "volume": vols})


def compute_poc_va(vp: pd.DataFrame):
    if vp.empty:
        return None, None, None
    poc_idx = int(vp["volume"].idxmax())
    poc     = float(vp.loc[poc_idx, "price"])
    total   = vp["volume"].sum()
    target  = total * 0.70
    lo_i = hi_i = poc_idx
    acc   = float(vp.loc[poc_idx, "volume"])
    n     = len(vp) - 1
    while acc < target and (lo_i > 0 or hi_i < n):
        lo_v = float(vp.loc[lo_i-1, "volume"]) if lo_i > 0 else 0.0
        hi_v = float(vp.loc[hi_i+1, "volume"]) if hi_i < n else 0.0
        if lo_v >= hi_v and lo_i > 0:
            lo_i -= 1; acc += lo_v
        elif hi_i < n:
            hi_i += 1; acc += hi_v
        else:
            break
    return poc, float(vp.loc[lo_i, "price"]), float(vp.loc[hi_i, "price"])


def compute_score(df: pd.DataFrame, fund: dict) -> int:
    import math as _math
    def _safe(v):
        """Return float, or None if NaN/inf."""
        try:
            f = float(v)
            return f if _math.isfinite(f) else None
        except Exception:
            return None

    score = 50
    if df is None or df.empty or len(df) < 20:
        return score

    # Drop NaN rows in Close to avoid contamination
    close = df["Close"].dropna()
    if len(close) < 20:
        return score

    ma5   = close.rolling(5).mean()
    ma20  = close.rolling(20).mean()
    ma60  = close.rolling(60).mean()

    c_last  = _safe(close.iloc[-1])
    m20_last = _safe(ma20.iloc[-1])
    m60_last = _safe(ma60.iloc[-1])

    if c_last and m20_last and m60_last:
        if c_last > m20_last > m60_last:
            score += 20
        elif c_last > m20_last:
            score += 10
        elif c_last < m20_last < m60_last:
            score -= 15

    # Price position in 20-day range — guard against NaN
    high20 = _safe(close.iloc[-20:].max())
    low20  = _safe(close.iloc[-20:].min())
    if high20 and low20 and c_last:
        rng = high20 - low20
        if rng > 0:
            pos_score = ((c_last - low20) / rng - 0.5) * 20
            if _math.isfinite(pos_score):
                score += int(pos_score)

    # Volume trend — guard against NaN
    if "Volume" in df.columns and len(df) >= 10:
        vol = df["Volume"].dropna()
        if len(vol) >= 20:
            v5  = _safe(vol.iloc[-5:].mean())
            v20 = _safe(vol.iloc[-20:].mean())
            if v5 and v20 and v20 > 0:
                ratio = v5 / v20
                if ratio > 1.2:   score += 10
                elif ratio < 0.8: score -= 5

    # PE valuation
    pe = _safe(fund.get("pe"))
    if pe and pe > 0:
        if pe < 15:   score += 10
        elif pe < 25: score += 5
        elif pe > 40: score -= 10

    return max(0, min(100, score))


# ── NEW: Main buy-volume chip table ───────────────────────────────────────────
# ── True institutional data fetchers ─────────────────────────────────────────
import datetime as _idt


def _clean_sym(sym: str) -> str:
    """Strip .TW / .TWO suffix — TWSE & FinMind only accept bare numeric codes."""
    return sym.split(".")[0].strip()


def _trading_date_range(days_back: int = 20):
    """Return (start_str, end_str) covering enough days to get 5+ trading days."""
    end   = _idt.date.today()
    start = end - _idt.timedelta(days=days_back)
    return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")


@st.cache_data(ttl=1800)
def fetch_institutional_finmind(stock_code: str) -> pd.DataFrame:
    """
    FinMind free API — TaiwanStockInstitutionalInvestorsBuySell.
    Handles BOTH Chinese and English name fields returned by FinMind.
    Uses bare numeric code + 20-day window to survive weekends/holidays.
    """
    sym   = _clean_sym(stock_code)
    start, end = _trading_date_range(20)
    url = (
        "https://api.finmindtrade.com/api/v4/data"
        f"?dataset=TaiwanStockInstitutionalInvestorsBuySell"
        f"&data_id={sym}&start_date={start}&end_date={end}&token="
    )
    try:
        r   = requests.get(url, timeout=12, headers={"User-Agent": "Mozilla/5.0"})
        raw = r.json()
        if raw.get("status") != 200:
            return pd.DataFrame()
        records = raw.get("data", [])
        if not records:
            return pd.DataFrame()

        tmp = pd.DataFrame(records)

        # ── KEY FIX: normalise name field (EN or ZH → standard ZH) ──────────
        name_map = {
            # English keys returned by FinMind
            "Foreign_Investor":         "外資",
            "Foreign_Dealer_Self":      "外資",
            "Investment_Trust":         "投信",
            "Dealer":                   "自營商",
            "Dealer_Self":              "自營商",
            "Dealer_Hedging":           "自營商",
            # Chinese keys (pass-through)
            "外資":                     "外資",
            "外資及陸資":               "外資",
            "投信":                     "投信",
            "自營商":                   "自營商",
            "自營商(自行買賣)":          "自營商",
            "自營商(避險)":             "自營商",
        }
        tmp["name"] = tmp["name"].map(name_map)
        # Drop rows whose name didn't map (unknown categories)
        tmp = tmp[tmp["name"].notna()].copy()
        if tmp.empty:
            return pd.DataFrame()

        tmp["buy"]  = pd.to_numeric(tmp["buy"],  errors="coerce").fillna(0).astype(int)
        tmp["sell"] = pd.to_numeric(tmp["sell"], errors="coerce").fillna(0).astype(int)
        tmp["net"]  = tmp["buy"] - tmp["sell"]

        # Group by date + normalised name, sum net (merges Dealer_Self + Dealer_Hedging)
        grp = tmp.groupby(["date", "name"])["net"].sum().reset_index()

        pivot = grp.pivot_table(
            index="date", columns="name", values="net", aggfunc="sum"
        ).reset_index()

        # Map to display column names
        disp_map = {
            "外資":   "外資買賣超(張)",
            "投信":   "投信買賣超(張)",
            "自營商": "自營商買賣超(張)",
        }
        pivot = pivot.rename(columns=disp_map)
        for c in disp_map.values():
            if c not in pivot.columns:
                pivot[c] = 0

        pivot["法人合計買賣超(張)"] = (
            pivot["外資買賣超(張)"].fillna(0) +
            pivot["投信買賣超(張)"].fillna(0) +
            pivot["自營商買賣超(張)"].fillna(0)
        )
        pivot["_date"] = pivot["date"].astype(str)
        pivot = pivot.sort_values("_date").tail(5).reset_index(drop=True)
        return pivot
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=1800)
def fetch_institutional_twse(stock_code: str) -> pd.DataFrame:
    """
    TWSE T86 ultimate fallback.
    Scans back 15 calendar days and collects up to 5 distinct trading-day rows.
    Uses bare numeric code. Handles both TWSE (listed) stocks.
    """
    sym   = _clean_sym(stock_code)
    rows  = []
    today = _idt.date.today()
    seen  = set()          # avoid duplicate report dates

    def _int(s):
        try:
            return int(str(s).replace(",", "").replace(" ", ""))
        except Exception:
            return 0

    for delta in range(0, 20):             # scan back up to 20 calendar days
        if len(rows) >= 5:
            break
        check    = today - _idt.timedelta(days=delta)
        date_str = check.strftime("%Y%m%d")
        url = (
            "https://www.twse.com.tw/rwd/zh/fund/T86"
            f"?date={date_str}&selectType=ALLBUT0999&response=json"
        )
        try:
            r    = requests.get(url, timeout=10,
                                headers={"User-Agent": "Mozilla/5.0"})
            data = r.json()
            if data.get("stat") != "OK":
                continue
            report_date = data.get("date", date_str)
            if report_date in seen:
                continue
            for rec in data.get("data", []):
                if str(rec[0]).replace(" ", "") == sym:
                    # T86 columns (0-indexed):
                    # 0:代號 1:名稱 2:外資買 3:外資賣 4:外資淨
                    # 5:外資自營買 6:外資自營賣 7:外資自營淨
                    # 8:投信買 9:投信賣 10:投信淨
                    # 11:自營買 12:自營賣 13:自營淨(自行)
                    # 14:自營買(避險) 15:自營賣(避險) 16:自營淨(避險)
                    # 17:三大法人合計  ← use this directly
                    foreign = _int(rec[4])  if len(rec) > 4  else 0
                    trust   = _int(rec[10]) if len(rec) > 10 else 0
                    dealer  = ((_int(rec[13]) if len(rec) > 13 else 0) +
                               (_int(rec[16]) if len(rec) > 16 else 0))
                    total   = _int(rec[17]) if len(rec) > 17 else (foreign + trust + dealer)
                    rows.append({
                        "_date":            report_date,
                        "外資買賣超(張)":    foreign,
                        "投信買賣超(張)":    trust,
                        "自營商買賣超(張)":  dealer,
                        "法人合計買賣超(張)":total,
                    })
                    seen.add(report_date)
                    break
        except Exception:
            continue

    return pd.DataFrame(rows).sort_values("_date").reset_index(drop=True)         if rows else pd.DataFrame()


@st.cache_data(ttl=1800)
def fetch_foreign_shareholding(stock_code: str) -> dict:
    """
    Foreign shareholding from TWSE MI_QMSZ.
    Auto-retries previous days to handle weekends / holidays.
    Uses bare numeric code.
    """
    sym   = _clean_sym(stock_code)          # ← strip .TW / .TWO
    today = _idt.date.today()

    for delta in range(0, 7):              # try up to 7 days back
        check    = today - _idt.timedelta(days=delta)
        date_str = check.strftime("%Y%m%d")
        url = (
            f"https://www.twse.com.tw/fund/MI_QMSZ"
            f"?response=json&queryType=1&stockNo={sym}&date={date_str}"
        )
        try:
            r    = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
            data = r.json()
            if data.get("stat") == "OK" and data.get("data"):
                row   = data["data"][0]
                ratio  = str(row[5]).replace("%", "").strip() if len(row) > 5 else None
                shares = str(row[4]).replace(",", "").strip() if len(row) > 4 else None
                if ratio and ratio not in ("", "N/A", "--"):
                    return {
                        "ratio":  ratio,
                        "shares": shares or "N/A",
                        "date":   check.strftime("%Y/%m/%d"),
                    }
        except Exception:
            continue

    # FinMind fallback for shareholding ratio
    try:
        start, end = _trading_date_range(10)
        url2 = (
            "https://api.finmindtrade.com/api/v4/data"
            f"?dataset=TaiwanStockShareholding"
            f"&data_id={sym}&start_date={start}&end_date={end}&token="
        )
        r2   = requests.get(url2, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        raw2 = r2.json()
        if raw2.get("status") == 200 and raw2.get("data"):
            rec = raw2["data"][-1]          # most recent row
            ratio  = str(rec.get("ForeignInvestmentRemainingShares", "N/A"))
            pct    = str(rec.get("ForeignInvestmentSharesRatio", "N/A"))
            return {"ratio": pct, "shares": ratio, "date": rec.get("date","N/A")}
    except Exception:
        pass

    return {"ratio": "N/A", "shares": "N/A", "date": "N/A"}


def build_institutional_table(stock_code: str, df_price: pd.DataFrame) -> pd.DataFrame:
    """
    Merge price history with institutional buy/sell.
    Priority: FinMind (20-day) → TWSE T86 (fallback).
    Matches on date string; unfound days show "—".
    """
    sym = _clean_sym(stock_code)            # ← strip .TW / .TWO

    inst_df = fetch_institutional_finmind(sym)
    if inst_df.empty:
        inst_df = fetch_institutional_twse(sym)

    if df_price is None or df_price.empty:
        return pd.DataFrame()

    recent = df_price.iloc[-5:].copy()
    rows   = []

    def _fmt(col, matched_row):
        if matched_row is None or col not in matched_row:
            return "—"
        v = matched_row[col]
        try:
            iv = int(float(str(v).replace(",", "")))
            return f"{iv:+,}"
        except Exception:
            return str(v) if str(v) not in ("nan", "") else "—"

    for idx, d in recent.iterrows():
        date_str = idx.strftime("%Y-%m-%d")
        prev     = df_price.loc[df_price.index < idx]
        pct      = (
            f"{(d['Close'] - prev['Close'].iloc[-1]) / prev['Close'].iloc[-1] * 100:+.2f}%"
            if not prev.empty else "—"
        )

        matched_row = None
        if not inst_df.empty:
            mask = inst_df["_date"].astype(str).str[:10] == date_str
            hits = inst_df[mask]
            if not hits.empty:
                matched_row = hits.iloc[0]

        rows.append({
            "日期":             idx.strftime("%Y/%m/%d"),
            "收盤價":           f"{d['Close']:.2f}",
            "漲跌幅":           pct,
            "外資買賣超(張)":    _fmt("外資買賣超(張)",    matched_row),
            "投信買賣超(張)":    _fmt("投信買賣超(張)",    matched_row),
            "自營商買賣超(張)":  _fmt("自營商買賣超(張)",  matched_row),
            "法人合計買賣超(張)":_fmt("法人合計買賣超(張)", matched_row),
        })

    return pd.DataFrame(rows)



# ── 量能濾網 × K線型態偵測引擎 ──────────────────────────────────────────────

def detect_kbar_signals(df: pd.DataFrame,
                         vol_period: int  = 20,
                         vol_shrink: float = 0.70,
                         wick_ratio: float = 2.0,
                         doji_body:  float = 0.30,
                         confirm_vol: float = 1.10) -> pd.DataFrame:
    """
    掃描 DataFrame，回傳所有觸發【量縮 + K線型態】的訊號列表。
    回傳欄位：date, type, low, close, volume, vol_pct
    type: 'hammer' | 'confirm_red' | 'double_wick'
    """
    if df is None or len(df) < vol_period + 2:
        return pd.DataFrame()

    vol_ma   = df["Volume"].rolling(vol_period).mean()
    body     = (df["Close"] - df["Open"]).abs()
    full_rng = df["High"] - df["Low"]

    # 下影線（紅K：open-low；黑K：close-low）
    lo_wick = df.apply(
        lambda r: (r["Open"] - r["Low"]) if r["Close"] >= r["Open"]
                  else (r["Close"] - r["Low"]), axis=1)
    up_wick = df.apply(
        lambda r: (r["High"] - r["Close"]) if r["Close"] >= r["Open"]
                  else (r["High"] - r["Open"]), axis=1)

    rows = []
    for i in range(vol_period, len(df)):
        idx   = df.index[i]
        v     = df["Volume"].iloc[i]
        vm    = vol_ma.iloc[i]
        if vm <= 0 or np.isnan(vm):
            continue

        # 量縮條件
        vol_shrinking = v < vm * vol_shrink
        if not vol_shrinking:
            continue

        vol_pct = round(v / vm * 100, 1)
        fw  = full_rng.iloc[i]
        lw  = lo_wick.iloc[i]
        uw  = up_wick.iloc[i]
        bd  = body.iloc[i]

        # 條件 2a：錘子線
        if fw > 0 and lw >= bd * wick_ratio and bd <= fw * doji_body and uw <= lw * 0.3:
            rows.append({"date": idx, "type": "hammer",
                         "low": df["Low"].iloc[i],
                         "close": df["Close"].iloc[i],
                         "volume": v, "vol_pct": vol_pct})
            continue  # 一根K棒只標一種型態

        # 條件 2b：次日止跌實體紅K
        if i > 0:
            prev_black  = df["Close"].iloc[i-1] < df["Open"].iloc[i-1]
            today_red   = df["Close"].iloc[i]   > df["Open"].iloc[i]
            body_solid  = fw > 0 and bd / fw >= 0.4
            vol_mild_up = v > df["Volume"].iloc[i-1] * confirm_vol
            if prev_black and today_red and body_solid and vol_mild_up:
                rows.append({"date": idx, "type": "confirm_red",
                             "low": df["Low"].iloc[i],
                             "close": df["Close"].iloc[i],
                             "volume": v, "vol_pct": vol_pct})
                continue

        # 條件 2c：連續兩根下影線守住同一支撐
        if i > 0:
            lw1  = lo_wick.iloc[i-1]
            bd1  = body.iloc[i-1]
            low0 = df["Low"].iloc[i]
            low1 = df["Low"].iloc[i-1]
            same_low = (low0 > 0) and (abs(low0 - low1) / low0 * 100 < 0.5)
            has_lw0  = lw  >= bd  * 1.2
            has_lw1  = lw1 >= bd1 * 1.2
            if has_lw0 and has_lw1 and same_low:
                rows.append({"date": idx, "type": "double_wick",
                             "low": df["Low"].iloc[i],
                             "close": df["Close"].iloc[i],
                             "volume": v, "vol_pct": vol_pct})

    return pd.DataFrame(rows) if rows else pd.DataFrame()


@st.cache_data(ttl=600)
def scan_watchlist_signals(watchlist: tuple) -> list:
    """
    掃描整個自選股清單，回傳今日（最新一根K棒）有觸發訊號的個股。
    watchlist 用 tuple 傳入以符合 cache_data 的 hashable 需求。
    """
    triggered = []
    for code in watchlist:
        try:
            q  = fetch_quote(code)
            if not q["price"]:
                continue
            df_ = fetch_history(q["ticker"], "3mo")
            if df_.empty or len(df_) < 22:
                continue
            sig_df = detect_kbar_signals(df_)
            if sig_df.empty:
                continue
            # 只取最新一根K棒的訊號
            latest_date = df_.index[-1]
            today_sigs  = sig_df[sig_df["date"] >= latest_date]
            if today_sigs.empty:
                continue
            type_map = {"hammer": "錘子線", "confirm_red": "止跌紅K", "double_wick": "雙下影"}
            for _, sr in today_sigs.iterrows():
                triggered.append({
                    "code":     code,
                    "name":     q["name"],
                    "price":    q["price"],
                    "pct":      q["pct"],
                    "sig_type": type_map.get(sr["type"], sr["type"]),
                    "vol_pct":  sr["vol_pct"],
                    "close":    sr["close"],
                })
        except Exception:
            continue
    return triggered

# ── NEW: Full-featured daily chart with POC/VA and rangebreaks ────────────────
def build_daily_chart(df: pd.DataFrame, poc, va_lo, va_hi, vp: pd.DataFrame, signal_df=None):
    """
    日線 K 線 + MA5/20/60 + POC 紅虛線 + Value Area 藍透明塊
    + 右側 Volume Profile + 下方成交量柱
    X 軸使用 type='date' + rangebreaks 濾除週末
    """
    if df.empty:
        return go.Figure()

    # ── MA 精準計算：min_periods=1 避免初始 NaN，且用 ewm 加權讓末端更靈敏 ────
    # MA20/MA60 改用 EMA（指數加權移動均線），對近期價格反應更精準
    ma5  = df["Close"].rolling(5,  min_periods=1).mean()
    ma20 = df["Close"].ewm(span=20, adjust=False).mean()   # EMA20（月線）
    ma60 = df["Close"].ewm(span=60, adjust=False).mean()   # EMA60（季線）

    # ── 量能分析：計算均量與量縮/爆量閾值 ────────────────────────────────────
    vol_ma20   = df["Volume"].rolling(20, min_periods=5).mean()
    vol_shrink_mask = df["Volume"] < vol_ma20 * 0.70   # 量縮：低於均量 70%
    vol_surge_mask  = df["Volume"] > vol_ma20 * 2.00   # 爆量：超過均量 200%
    vol_high_mask   = (df["Volume"] >= vol_ma20 * 1.50) & ~vol_surge_mask  # 放量：150%-200%

    vol_colors = [
        "#f85149" if c >= o else "#3fb950"
        for c, o in zip(df["Close"], df["Open"])
    ]
    dates = df.index  # DatetimeIndex

    # ── Subplot grid ──────────────────────────────────────────────────────────
    has_vp = vp is not None and not vp.empty
    if has_vp:
        fig = make_subplots(
            rows=2, cols=2,
            column_widths=[0.78, 0.22],
            row_heights=[0.70, 0.30],
            shared_xaxes=False,
            specs=[
                [{"type":"xy"}, {"type":"xy","rowspan":2}],
                [{"type":"xy"}, None],
            ],
            vertical_spacing=0.04,
            horizontal_spacing=0.02,
        )
    else:
        fig = make_subplots(
            rows=2, cols=1,
            row_heights=[0.72, 0.28],
            shared_xaxes=True,
            vertical_spacing=0.04,
        )

    kline_row, kline_col = 1, 1
    vol_row,   vol_col   = 2, 1
    vp_row,    vp_col    = 1, 2

    # ── Candlestick ───────────────────────────────────────────────────────────
    # 自訂 hovertemplate：顯示日期、開高低收、漲跌幅，手機也好點
    _hover_tpl = (
        "<b>%{x|%Y/%m/%d}</b><br>"
        "開：%{open:.2f}<br>"
        "高：%{high:.2f}<br>"
        "低：%{low:.2f}<br>"
        "收：%{close:.2f}<br>"
        "<extra></extra>"
    )
    fig.add_trace(go.Candlestick(
        x=dates,
        open=df["Open"], high=df["High"],
        low=df["Low"],   close=df["Close"],
        increasing_line_color="#f85149",  increasing_fillcolor="#f85149",
        decreasing_line_color="#3fb950",  decreasing_fillcolor="#3fb950",
        line_width=1.5,       # 線條加粗，更容易點到
        whiskerwidth=0.8,     # 上下影線加粗
        name="K線",
        hovertext=df.apply(
            lambda r: (
                f"漲跌：{(r['Close']-r['Open'])/r['Open']*100:+.2f}%"
            ), axis=1
        ),
        hovertemplate=_hover_tpl,
    ), row=kline_row, col=kline_col)

    # ── Moving Averages ───────────────────────────────────────────────────────
    # MA5 細線，MA20/MA60 較粗以便區分，MA20用EMA顯示更精準
    for ma, color, lbl, lw, dash in [
        (ma5,  "#f0c040", "MA5",       1.2, "solid"),
        (ma20, "#58a6ff", "EMA20(月)", 2.0, "solid"),
        (ma60, "#bc8cff", "EMA60(季)", 2.0, "dot"),
    ]:
        fig.add_trace(go.Scatter(
            x=dates, y=ma, mode="lines",
            line=dict(color=color, width=lw, dash=dash),
            name=lbl, opacity=0.95,
        ), row=kline_row, col=kline_col)

    # ── POC line ─────────────────────────────────────────────────────────────
    if poc is not None:
        fig.add_shape(
            type="line",
            xref="x", yref="y",
            x0=dates[0], x1=dates[-1],
            y0=poc, y1=poc,
            line=dict(color="#ff4444", width=2.2, dash="dash"),
            row=kline_row, col=kline_col,
        )
        fig.add_annotation(
            xref="x", yref="y",
            x=dates[-1], y=poc,
            text=f"  POC: {poc:.2f}",
            showarrow=False,
            xanchor="right",
            font=dict(color="#ff4444", size=11, family="JetBrains Mono"),
            bgcolor="rgba(13,17,23,0.75)",
            borderpad=3,
            row=kline_row, col=kline_col,
        )

    # ── Value Area shaded rect ────────────────────────────────────────────────
    if va_lo is not None and va_hi is not None:
        fig.add_shape(
            type="rect",
            xref="x", yref="y",
            x0=dates[0], x1=dates[-1],
            y0=va_lo, y1=va_hi,
            fillcolor="rgba(88,166,255,0.10)",
            line=dict(color="rgba(88,166,255,0.35)", width=1),
            row=kline_row, col=kline_col,
        )
        # VAH label
        fig.add_annotation(
            xref="x", yref="y",
            x=dates[0], y=va_hi,
            text=f"VAH {va_hi:.2f}",
            showarrow=False, xanchor="left",
            font=dict(color="#58a6ff", size=9, family="JetBrains Mono"),
            bgcolor="rgba(13,17,23,0.6)", borderpad=2,
            row=kline_row, col=kline_col,
        )
        # VAL label
        fig.add_annotation(
            xref="x", yref="y",
            x=dates[0], y=va_lo,
            text=f"VAL {va_lo:.2f}",
            showarrow=False, xanchor="left",
            font=dict(color="#58a6ff", size=9, family="JetBrains Mono"),
            bgcolor="rgba(13,17,23,0.6)", borderpad=2,
            row=kline_row, col=kline_col,
        )

    # ── Volume bars：量縮半透明、爆量亮色突出 ────────────────────────────────
    # 顏色邏輯：爆量→亮紅/亮綠、放量→正常紅綠、量縮→暗化半透明
    final_vol_colors = []
    final_vol_opacity = []
    for i, (c, o) in enumerate(zip(df["Close"], df["Open"])):
        is_red = c >= o
        if vol_surge_mask.iloc[i]:
            # 爆量：最亮
            final_vol_colors.append("#ff2222" if is_red else "#00dd44")
            final_vol_opacity.append(1.0)
        elif vol_high_mask.iloc[i]:
            # 放量：正常亮度
            final_vol_colors.append("#f85149" if is_red else "#3fb950")
            final_vol_opacity.append(0.90)
        elif vol_shrink_mask.iloc[i]:
            # 量縮：暗淡半透明
            final_vol_colors.append("#7a2a28" if is_red else "#1a5c2a")
            final_vol_opacity.append(0.50)
        else:
            # 正常量
            final_vol_colors.append("#f85149" if is_red else "#3fb950")
            final_vol_opacity.append(0.70)

    fig.add_trace(go.Bar(
        x=dates, y=df["Volume"],
        marker=dict(
            color=final_vol_colors,
            opacity=final_vol_opacity,
            line=dict(width=0),
        ),
        name="成交量", showlegend=False,
    ), row=vol_row, col=vol_col)

    # ── 均量線（MA20）畫在成交量副圖 ─────────────────────────────────────────
    fig.add_trace(go.Scatter(
        x=dates, y=vol_ma20, mode="lines",
        line=dict(color="#d29922", width=1.2, dash="dot"),
        name="均量(20)",
        opacity=0.8,
    ), row=vol_row, col=vol_col)

    # ── 爆量標記：成交量圖上方標 ★ ──────────────────────────────────────────
    for i, is_surge in enumerate(vol_surge_mask):
        if not is_surge:
            continue
        surge_val = df["Volume"].iloc[i]
        surge_pct = round(surge_val / vol_ma20.iloc[i], 1) if vol_ma20.iloc[i] > 0 else 0
        is_red    = df["Close"].iloc[i] >= df["Open"].iloc[i]
        fig.add_annotation(
            xref="x3" if has_vp else "x2",
            yref="y3" if has_vp else "y2",
            x=dates[i],
            y=surge_val * 1.05,
            text=f"★{surge_pct}x",
            showarrow=False,
            font=dict(
                color="#ff2222" if is_red else "#00dd44",
                size=9,
                family="JetBrains Mono",
            ),
            bgcolor="rgba(13,17,23,0.85)",
            borderpad=2,
        )

    # ── 量縮標記：成交量圖底部標 ▽ ──────────────────────────────────────────
    for i, is_shrink in enumerate(vol_shrink_mask):
        if not is_shrink:
            continue
        # 避免標記太密集：只標每3根量縮中最縮的那根
        # 簡單做法：每隔2根標一次
        if i % 3 != 0:
            continue
        shrink_val = df["Volume"].iloc[i]
        shrink_pct = round(shrink_val / vol_ma20.iloc[i] * 100, 0) if vol_ma20.iloc[i] > 0 else 0
        fig.add_annotation(
            xref="x3" if has_vp else "x2",
            yref="y3" if has_vp else "y2",
            x=dates[i],
            y=shrink_val * 0.3,
            text=f"▽{int(shrink_pct)}%",
            showarrow=False,
            font=dict(color="#6e7681", size=8, family="JetBrains Mono"),
            bgcolor="rgba(13,17,23,0.7)",
            borderpad=1,
        )

    # ── Volume Profile horizontal ─────────────────────────────────────────────
    if has_vp:
        vp_colors = (
            ["#f85149" if p >= poc else "#3fb950" for p in vp["price"]]
            if poc is not None else ["#58a6ff"] * len(vp)
        )
        fig.add_trace(go.Bar(
            x=vp["volume"], y=vp["price"],
            orientation="h",
            marker_color=vp_colors,
            name="量價分布", showlegend=False, opacity=0.65,
        ), row=vp_row, col=vp_col)

    # ── K-line signal markers (量能濾網 × 型態確認) ─────────────────────────
    if signal_df is not None and not signal_df.empty:
        for _, sig_row in signal_df.iterrows():
            sig_date  = sig_row["date"]
            sig_type  = sig_row["type"]     # "hammer" | "confirm_red" | "double_wick"
            sig_price = sig_row["low"]      # 標示在K棒低點下方

            color_map  = {"hammer": "#f0c040", "confirm_red": "#3fb950", "double_wick": "#58a6ff"}
            symbol_map = {"hammer": "▼錘",     "confirm_red": "▲紅K",   "double_wick": "◆雙影"}
            sig_color  = color_map.get(sig_type, "#ffffff")
            sig_text   = symbol_map.get(sig_type, "●")

            # 文字標示：K棒低點往下偏移 0.3%
            offset_y = sig_price * 0.997
            fig.add_annotation(
                xref="x", yref="y",
                x=sig_date, y=offset_y,
                text=sig_text,
                showarrow=False,
                font=dict(color=sig_color, size=11, family="JetBrains Mono"),
                bgcolor="rgba(13,17,23,0.8)",
                borderpad=2,
                row=kline_row, col=kline_col,
            )

    # ── rangebreaks: filter weekends (Sat–Mon = Sat & Sun) ───────────────────
    rb = [dict(bounds=["sat", "mon"])]

    # ── Layout ───────────────────────────────────────────────────────────────
    ax = dict(
        gridcolor="#21262d", zeroline=False,
        linecolor="#30363d", tickfont=dict(size=9, color="#8b949e"),
    )
    date_ax = dict(
        **ax,
        type="date",
        rangeslider=dict(visible=False),
        rangebreaks=rb,
        tickformat="%m/%d",
        showgrid=False,
    )

    layout_kwargs = dict(
        paper_bgcolor="#0d1117",
        plot_bgcolor="#0d1117",
        font=dict(family="JetBrains Mono, monospace", color="#8b949e", size=10),
        legend=dict(
            bgcolor="#161b22", bordercolor="#30363d", borderwidth=1,
            orientation="h", x=0, y=1.06, font=dict(size=9),
        ),
        margin=dict(l=10, r=10, t=52, b=10),
        height=580,
        bargap=0.1,
        # ── Hover 設定：大觸碰範圍，手機友善 ────────────────────────────────
        hovermode="x unified",        # 同一時間點所有 traces 一起顯示
        hoverdistance=30,             # 觸碰感應距離（px），預設5太小
        spikedistance=30,
        hoverlabel=dict(
            bgcolor="#161b22",
            bordercolor="#58a6ff",
            font=dict(
                family="JetBrains Mono, monospace",
                size=13,              # 字體放大，手機好讀
                color="#e6edf3",
            ),
            namelength=-1,            # 不截斷名稱
        ),
        xaxis=dict(
            **date_ax, tickangle=-30,
            showspikes=True,          # 垂直輔助線
            spikecolor="#58a6ff",
            spikemode="across",
            spikethickness=1,
            spikedash="dot",
        ),
        yaxis=dict(**ax, side="right", showgrid=True,
                   showspikes=True,
                   spikecolor="#30363d",
                   spikethickness=1),
    )

    if has_vp:
        layout_kwargs.update(dict(
            xaxis2=dict(showgrid=False, zeroline=False, showticklabels=False),
            xaxis3=dict(**date_ax, showticklabels=False),
            yaxis2=dict(**ax, showgrid=True),
            yaxis3=dict(**ax, showgrid=False, showticklabels=False),
        ))
    else:
        layout_kwargs.update(dict(
            xaxis2=dict(**date_ax, showticklabels=False),
            yaxis2=dict(**ax, showgrid=False, showticklabels=False),
        ))

    fig.update_layout(**layout_kwargs)
    return fig


from urllib.parse import quote as _urlquote


def _fetch_rss(query: str, limit: int = 4) -> list:
    """Fetch Google News RSS for a given query string. Returns list of article dicts."""
    results = []
    url = (
        "https://news.google.com/rss/search?"
        "q=" + _urlquote(query) +
        "&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"
    )
    try:
        r    = requests.get(url, timeout=7, headers={"User-Agent": "Mozilla/5.0"})
        root = ET.fromstring(r.content)
        for item in root.iter("item"):
            title = item.findtext("title", "")
            link  = item.findtext("link",  "")
            pub   = item.findtext("pubDate", "")
            src   = item.findtext("source", "")
            if title and link:
                results.append({"title": title, "link": link,
                                 "pub": pub, "source": src})
            if len(results) >= limit:
                break
    except Exception:
        pass
    return results


@st.cache_data(ttl=900)   # cache 15 min — news doesn't change every second
def fetch_news_finance(code: str, name: str) -> list:
    """股市財經焦點：硬核財報、法說、除權息新聞。"""
    # Primary: specific financial keywords
    q1 = f"{code} {name} 營收 OR 獲利 OR 除權息 OR 法說會"
    results = _fetch_rss(q1, 4)
    # Fallback if too few results
    if len(results) < 2:
        q2 = f"{code} {name} 台股 財報 OR EPS OR 股價"
        results += _fetch_rss(q2, 4 - len(results))
    return results[:4]


@st.cache_data(ttl=900)
def fetch_news_general(code: str, name: str) -> list:
    """全網大眾與產業趨勢：產品發表、供應鏈、產業八卦，過濾盤後解盤。"""
    q = (
        f"{name} 發表 OR 跨足 OR 供應鏈 OR 產業趨勢 OR 社會焦點"
        f" -盤後 -股市 -解盤 -股價 -開盤"
    )
    results = _fetch_rss(q, 4)
    # Fallback: broader industry search
    if len(results) < 2:
        q2 = f"{name} 新產品 OR 研發 OR 工廠 OR 布局 OR 新技術"
        results += _fetch_rss(q2, 4 - len(results))
    return results[:4]


# Keep old fetch_news for backward-compat (used nowhere else)
@st.cache_data(ttl=900)
def fetch_news(code: str, name: str) -> list:
    return fetch_news_finance(code, name)


@st.cache_data(ttl=1800)  # recommendations don't need real-time refresh
def fetch_recommend_scores() -> list:
    recs = []
    for code in RECOMMEND_POOL:
        q = fetch_quote(code)
        if not q["price"]:
            continue
        try:
            df   = fetch_history(q["ticker"], "3mo")
            fund = fetch_fundamentals(q["ticker"])
            sc   = compute_score(df, fund)
            recs.append({**q, "score": sc})
        except Exception:
            recs.append({**q, "score": 50})
    recs.sort(key=lambda x: x["score"], reverse=True)
    return recs[:5]



# Broader scan pool for below-POC feature
SCAN_POOL = [
    "2330","2303","3481","2317","2454","2308","2382","3711",
    "2412","6505","1301","1303","2881","2882","2891","2886",
    "2884","2885","2002","1216","2207","2327","4938","2379",
    "3008","2357","2395","2408","2344","2337","3034","2376",
    "2301","2356","3045","2353","4904","2912","1590","5876",
]

@st.cache_data(ttl=1800)  # scan result valid for 30 min
def fetch_below_poc_top5() -> list:
    """
    Scan SCAN_POOL, compute POC for each stock,
    return top-5 where price < POC, sorted by gap% descending.
    """
    results = []
    for code in SCAN_POOL:
        try:
            q = fetch_quote(code)
            if not q["price"]:
                continue
            df = fetch_history(q["ticker"], "3mo")
            if df.empty or len(df) < 10:
                continue
            vp_ = compute_vp(df, bins=40)
            if vp_.empty:
                continue
            poc_, _, _ = compute_poc_va(vp_)
            if poc_ is None:
                continue
            price_ = q["price"]
            if price_ < poc_:
                gap_pct = (poc_ - price_) / poc_ * 100
                results.append({**q, "poc": poc_, "gap_pct": gap_pct})
        except Exception:
            continue
    results.sort(key=lambda x: x["gap_pct"], reverse=True)
    return results[:5]


# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="sidebar-logo">📈 台股量化儀表板</div>', unsafe_allow_html=True)

    # ── 自選股新增 ────────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">➕ 新增自選股</div>', unsafe_allow_html=True)

    # Unique key per counter value → Streamlit creates a fresh widget = input cleared
    _input_key = f"new_stock_input_{st.session_state._input_counter}"
    new_stock = st.text_input(
        "輸入代號後按 Enter",
        key=_input_key,
        placeholder="純數字，如 2344",
        label_visibility="collapsed",
    )

    if new_stock:
        clean = new_stock.strip().split(".")[0].upper()
        if clean and clean not in st.session_state.watchlist:
            st.session_state.watchlist.append(clean)
            _save_watchlist(st.session_state.watchlist)   # ← 立即存檔
        # Bump counter → next render uses a new key → widget resets cleanly
        st.session_state._input_counter += 1
        st.rerun()

    # ── 管理自選清單（收合式） ────────────────────────────────────────────────
    with st.expander("🛠️ 管理自選清單", expanded=False):
        st.caption(f"目前共 {len(st.session_state.watchlist)} 檔")
        to_remove = None
        for idx_w, wcode in enumerate(st.session_state.watchlist):
            col_l, col_r = st.columns([3, 1])
            with col_l:
                wq = fetch_quote(wcode)
                _wn = wq["name"] or wcode
                _wn_zh = any('一' <= c <= '鿿' for c in _wn)
                wname = _wn[:6] if _wn_zh else _wn[:12]
                st.markdown(
                    f"<span style='font-family:var(--mono);font-size:12px;"
                    f"color:#58a6ff;font-weight:700;'>{wcode}</span>"
                    f"<span style='font-size:11px;color:#6e7681;margin-left:6px;'>{wname}</span>",
                    unsafe_allow_html=True)
            with col_r:
                if st.button("🗑️", key=f"del_{wcode}_{idx_w}",
                             help=f"從自選清單移除 {wcode}"):
                    to_remove = wcode
        if to_remove and to_remove in st.session_state.watchlist:
            st.session_state.watchlist.remove(to_remove)
            _save_watchlist(st.session_state.watchlist)   # ← 立即存檔
            st.rerun()

    # ── 自選股監控清單 ────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">📊 自選股監控</div>', unsafe_allow_html=True)

    codes  = list(st.session_state.watchlist)
    quotes = []
    with st.spinner("載入報價中…"):
        for code in codes:
            quotes.append(fetch_quote(code))

    radio_labels = []
    for q in quotes:
        p_str = f"{q['price']:.2f}" if q["price"] else "N/A"
        arrow = "▲" if q["pct"] >= 0 else "▼"
        # 中文名稱最多6字，英文名稱截14字
        _disp_name = q['name']
        if _disp_name:
            # 判斷是否為中文（含中文字符則視為中文）
            _is_zh = any('一' <= c <= '鿿' for c in _disp_name)
            _disp_name = _disp_name[:6] if _is_zh else _disp_name[:12]
        radio_labels.append(
            f"{q['code']} {_disp_name}｜{p_str}  {arrow}{abs(q['pct']):.2f}%"
        )

    if not radio_labels:
        st.warning("自選清單為空，請先新增股票代號")
        st.stop()

    # Preserve selection across reruns
    _prev_sel = st.session_state.get("_watchlist_sel", radio_labels[0])
    _sel_idx  = radio_labels.index(_prev_sel) if _prev_sel in radio_labels else 0

    selected_label = st.radio(
        "點選股票", radio_labels,
        index=_sel_idx,
        label_visibility="collapsed",
    )
    st.session_state["_watchlist_sel"] = selected_label
    selected_idx = radio_labels.index(selected_label)
    selected_q   = quotes[selected_idx]

    st.markdown('<div class="section-title">🔥 今日量化推薦 Top 5</div>', unsafe_allow_html=True)
    with st.spinner("計算推薦分數中…"):
        recs = fetch_recommend_scores()

    for i, r in enumerate(recs):
        p_str       = f"{r['price']:.2f}" if r["price"] else "N/A"
        arrow       = "▲" if r["pct"] >= 0 else "▼"
        sc_color    = "#3fb950" if r["score"] >= 70 else ("#f0c040" if r["score"] >= 50 else "#f85149")
        pct_cls     = "up-pct" if r["pct"] >= 0 else "down-pct"
        st.markdown(f"""
        <div class="stock-row">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <div>
              <span class="stock-ticker">#{i+1} {r['code']}</span>
              <span class="stock-name" style="margin-left:6px;">{r['name']}</span>
            </div>
            <span style="font-family:var(--mono);font-size:11px;font-weight:700;color:{sc_color};">{r['score']}分</span>
          </div>
          <div style="display:flex;justify-content:space-between;margin-top:4px;">
            <span class="stock-price">{p_str}</span>
            <span class="{pct_cls}">{arrow}{abs(r['pct']):.2f}%</span>
          </div>
        </div>
        """, unsafe_allow_html=True)

    # ── Below POC Top 5 ───────────────────────────────────────────────────────
    st.markdown('<div class="section-title">📉 低於 POC 潛力股 Top 5</div>', unsafe_allow_html=True)
    with st.spinner("掃描 POC 位階中…"):
        below_poc = fetch_below_poc_top5()

    if below_poc:
        for i, r in enumerate(below_poc):
            p_str    = f"{r['price']:.2f}" if r["price"] else "N/A"
            poc_s    = f"{r['poc']:.2f}"
            gap_s    = f"{r['gap_pct']:.1f}%"
            arrow    = "▲" if r["pct"] >= 0 else "▼"
            pct_cls  = "up-pct" if r["pct"] >= 0 else "down-pct"
            st.markdown(f"""
            <div class="stock-row" style="border-left:3px solid #58a6ff;">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <div>
                  <span class="stock-ticker">#{i+1} {r['code']}</span>
                  <span class="stock-name" style="margin-left:6px;">{r['name']}</span>
                </div>
                <span style="font-family:var(--mono);font-size:10px;color:#58a6ff;">
                  POC {poc_s}
                </span>
              </div>
              <div style="display:flex;justify-content:space-between;margin-top:4px;">
                <span class="stock-price">{p_str}
                  <span style="font-size:10px;color:#6e7681;margin-left:4px;">距POC -{gap_s}</span>
                </span>
                <span class="{pct_cls}">{arrow}{abs(r['pct']):.2f}%</span>
              </div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.caption("資料載入中，請稍候…")

    # ── 量能濾網 × K線型態 自選股掃描 ───────────────────────────────────────
    st.markdown('<div class="section-title">🔔 今日訊號掃描（自選股）</div>',
                unsafe_allow_html=True)
    with st.spinner("掃描訊號中…"):
        _wl_tuple   = tuple(st.session_state.watchlist)
        _scan_sigs  = scan_watchlist_signals(_wl_tuple)

    if _scan_sigs:
        for sg in _scan_sigs:
            _sp   = f"{sg['price']:.2f}" if sg["price"] else "N/A"
            _arr  = "▲" if sg["pct"] >= 0 else "▼"
            _pcls = "up-pct" if sg["pct"] >= 0 else "down-pct"
            _type_color = {
                "錘子線":  "#f0c040",
                "止跌紅K": "#3fb950",
                "雙下影":  "#58a6ff",
            }.get(sg["sig_type"], "#e6edf3")
            st.markdown(
                "<div class='stock-row' style='border-left:3px solid "
                + _type_color + ";'>"
                "<div style='display:flex;justify-content:space-between;"
                "align-items:center;'>"
                "<div>"
                "<span class='stock-ticker'>" + sg["code"] + "</span>"
                "<span class='stock-name' style='margin-left:6px;'>"
                + sg["name"][:5] + "</span>"
                "</div>"
                "<span style='font-family:var(--mono);font-size:10px;"
                "font-weight:700;color:" + _type_color + ";'>"
                + sg["sig_type"] + "</span>"
                "</div>"
                "<div style='display:flex;justify-content:space-between;"
                "margin-top:4px;'>"
                "<span class='stock-price'>" + _sp + "</span>"
                "<span style='font-size:10px;color:#6e7681;font-family:var(--mono);'>"
                "量 " + str(sg["vol_pct"]) + "% 均</span>"
                "</div></div>",
                unsafe_allow_html=True,
            )
    else:
        st.markdown(
            "<div style='font-size:11px;color:#6e7681;padding:8px 4px;'>"
            "自選股今日暫無量縮 + 型態訊號</div>",
            unsafe_allow_html=True)


# ─── Main Panel ───────────────────────────────────────────────────────────────
sq         = selected_q
ticker_str = sq["ticker"]
code       = sq["code"]
name       = sq["name"]

st.markdown(f"""
<div style="padding:4px 0 20px 0;">
  <div class="main-title">個股量化報告 · 日線</div>
  <div class="main-subtitle">{name} <span style="color:#58a6ff;">{code}</span></div>
  <div style="margin-top:8px;">
    <span class="tag">{ticker_str}</span>
    <span class="tag">{datetime.now().strftime('%Y/%m/%d %H:%M')}</span>
    <span class="tag">日線 Daily</span>
  </div>
</div>
""", unsafe_allow_html=True)

with st.spinner("載入日線資料中…"):
    df   = fetch_history(ticker_str, "3mo")
    fund = fetch_fundamentals(ticker_str)

# Use 3-month window for VP/POC (more precise cost basis)
# 近 3 個月資料直接使用 df
vp    = compute_vp(df, bins=60)
poc, va_lo, va_hi = compute_poc_va(vp)
score = compute_score(df, fund)

# ── Block 1: Summary Cards ────────────────────────────────────────────────────
st.markdown('<div class="section-title">▍ 個股摘要與評分</div>', unsafe_allow_html=True)

price     = sq["price"] or 0
pct       = sq["pct"]
arrow     = "▲" if pct >= 0 else "▼"
pct_cls   = "up" if pct >= 0 else "down"
pe_str    = f"{fund.get('pe',0):.1f}" if fund.get("pe") else "N/A"
pb_str    = f"{fund.get('pb',0):.2f}" if fund.get("pb") else "N/A"
sc_color  = "#3fb950" if score >= 70 else ("#f0c040" if score >= 50 else "#f85149")

c0, c1, c2, c3, c4 = st.columns([1.4, 1, 1, 1, 1])
with c0:
    st.markdown(f"""
    <div class="score-card">
      <div class="score-label">量化綜合評分</div>
      <div class="score-number" style="color:{sc_color};">{score}</div>
      <div style="font-size:10px;color:var(--text-muted);margin-top:4px;">/ 100 分</div>
      <div style="margin-top:10px;background:#21262d;border-radius:4px;height:4px;">
        <div style="width:{score}%;background:{sc_color};height:4px;border-radius:4px;"></div>
      </div>
    </div>""", unsafe_allow_html=True)
with c1:
    st.markdown(f"""
    <div class="metric-card">
      <div class="metric-label">最新收盤價</div>
      <div class="metric-value">NT${price:.2f}</div>
    </div>""", unsafe_allow_html=True)
with c2:
    st.markdown(f"""
    <div class="metric-card">
      <div class="metric-label">當日漲跌幅</div>
      <div class="metric-value {pct_cls}">{arrow} {abs(pct):.2f}%</div>
    </div>""", unsafe_allow_html=True)
with c3:
    st.markdown(f"""
    <div class="metric-card">
      <div class="metric-label">本益比 P/E</div>
      <div class="metric-value">{pe_str}</div>
    </div>""", unsafe_allow_html=True)
with c4:
    st.markdown(f"""
    <div class="metric-card">
      <div class="metric-label">淨值比 P/B</div>
      <div class="metric-value">{pb_str}</div>
    </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Block 2: Daily Chart ──────────────────────────────────────────────────────
st.markdown('<div class="section-title">▍ 日線技術圖表 · POC 區間標示</div>', unsafe_allow_html=True)

# POC / VA info badges
poc_txt = f"{poc:.2f}" if poc is not None else "N/A"
vah_txt = f"{va_hi:.2f}" if va_hi is not None else "N/A"
val_txt = f"{va_lo:.2f}" if va_lo is not None else "N/A"

# Determine if price is inside or outside VA
status_html = ""
if poc is not None and va_lo is not None and va_hi is not None and price > 0:
    if price >= va_lo and price <= va_hi:
        status_html = '<span style="display:inline-block;background:rgba(63,185,80,.12);border:1px solid rgba(63,185,80,.5);border-radius:5px;padding:3px 10px;font-size:11px;font-family:var(--mono);color:#3fb950;margin-left:8px;">✅ 股價位於籌碼安全區內</span>'
    elif price > va_hi:
        status_html = '<span style="display:inline-block;background:rgba(248,81,73,.1);border:1px solid rgba(248,81,73,.4);border-radius:5px;padding:3px 10px;font-size:11px;font-family:var(--mono);color:#f85149;margin-left:8px;">⚠️ 股價突破壓力區（VAH 上方）</span>'
    else:
        status_html = '<span style="display:inline-block;background:rgba(210,153,34,.1);border:1px solid rgba(210,153,34,.4);border-radius:5px;padding:3px 10px;font-size:11px;font-family:var(--mono);color:#d29922;margin-left:8px;">📉 股價跌破支撐區（VAL 下方）</span>'

st.markdown(f"""
<div style="margin-bottom:12px;display:flex;align-items:center;flex-wrap:wrap;gap:8px;">
  <span class="poc-badge">🎯 POC: {poc_txt}</span>
  <span class="va-badge">📊 VAH: {vah_txt} &nbsp;｜&nbsp; VAL: {val_txt}</span>
  {status_html}
</div>
""", unsafe_allow_html=True)

if not df.empty:
    # 計算當前股票的訊號並傳入圖表
    _sig_df = detect_kbar_signals(df)
    fig = build_daily_chart(df, poc, va_lo, va_hi, vp, signal_df=_sig_df)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("無法載入歷史價格資料，請確認股票代號是否正確")

st.markdown("<br>", unsafe_allow_html=True)

# ── Block 3: True Institutional Buy/Sell Table ───────────────────────────────
st.markdown('<div class="section-title">▍ 三大法人買賣超與外資持股庫存（近 5 日）</div>',
            unsafe_allow_html=True)

# Fetch foreign shareholding ratio (bare code, auto-retry for weekends)
with st.spinner("載入法人籌碼資料中…"):
    inst_df = build_institutional_table(code, df)
    fshare  = fetch_foreign_shareholding(code)

f_ratio  = fshare.get("ratio",  "N/A")
f_shares = fshare.get("shares", "N/A")
f_date   = fshare.get("date",   "")

# Format shares with comma if numeric
try:
    f_shares_fmt = f"{int(float(f_shares)):,}" if f_shares not in ("N/A","") else "N/A"
except Exception:
    f_shares_fmt = f_shares

date_note = f"（{f_date} 資料）" if f_date and f_date != "N/A" else ""

# Header badges
st.markdown(
    f"<div style='margin-bottom:10px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;'>"
    f"<span style='display:inline-block;background:rgba(88,166,255,.1);"
    f"border:1px solid rgba(88,166,255,.35);border-radius:5px;padding:4px 14px;"
    f"font-family:var(--mono);font-size:12px;font-weight:700;color:#58a6ff;'>"
    f"外資持股比率：{f_ratio}%</span>"
    f"<span style='display:inline-block;background:rgba(63,185,80,.08);"
    f"border:1px solid rgba(63,185,80,.3);border-radius:5px;padding:4px 14px;"
    f"font-family:var(--mono);font-size:12px;color:#3fb950;'>"
    f"外資持股張數：{f_shares_fmt} 張</span>"
    f"<span style='font-size:10px;color:#6e7681;font-family:var(--mono);'>"
    f"{date_note} · 週末/假日自動遞補最近交易日</span>"
    f"</div>",
    unsafe_allow_html=True)

if not inst_df.empty:
    CHIP_COLS = ["外資買賣超(張)", "投信買賣超(張)", "自營商買賣超(張)", "法人合計買賣超(張)"]

    def _chip_color(val: str) -> str:
        s = str(val).replace(",", "").replace("+", "").strip()
        try:
            v = float(s)
            if v > 0:
                return "color:#f85149;font-weight:700;font-family:'JetBrains Mono',monospace;"
            elif v < 0:
                return "color:#3fb950;font-weight:700;font-family:'JetBrains Mono',monospace;"
        except Exception:
            pass
        return "color:#8b949e;font-family:'JetBrains Mono',monospace;"

    def _pct_color(val: str) -> str:
        try:
            v = float(str(val).replace("%",""))
            if v > 0:  return "color:#f85149;"
            if v < 0:  return "color:#3fb950;"
        except Exception:
            pass
        return ""

    display_df = inst_df.astype(str)

    base_props = {
        "background-color": "#1c2128",
        "color": "#e6edf3",
        "border": "1px solid #30363d",
        "font-family": "'JetBrains Mono', monospace",
        "font-size": "13px",
        "padding": "8px 14px",
    }
    th_styles = [{"selector": "th", "props": [
        ("background-color", "#161b22"), ("color", "#8b949e"),
        ("font-size", "10px"), ("letter-spacing", "0.1em"),
        ("text-transform", "uppercase"), ("border", "1px solid #30363d"),
        ("padding", "8px 14px"),
    ]}]

    # Apply colour — handle both pandas >=2.1 (.map) and older (.applymap)
    valid_chip_cols = [c for c in CHIP_COLS if c in display_df.columns]
    try:
        styled = (
            display_df.style
            .map(_chip_color, subset=valid_chip_cols)
            .map(_pct_color,  subset=["漲跌幅"])
            .set_properties(**base_props)
            .set_table_styles(th_styles)
        )
    except AttributeError:
        styled = (
            display_df.style
            .applymap(_chip_color, subset=valid_chip_cols)
            .applymap(_pct_color,  subset=["漲跌幅"])
            .set_properties(**base_props)
            .set_table_styles(th_styles)
        )

    st.dataframe(styled, use_container_width=True, height=240)

    st.markdown(
        '<div class="chip-note">' +
        '<strong>資料來源：</strong>FinMind 公開 API（TaiwanStockInstitutionalInvestorsBuySell）' +
        ' → TWSE T86 備援。單位：張。' +
        '<span style="color:#f85149;">紅色＝買超</span> ／ ' +
        '<span style="color:#3fb950;">綠色＝賣超</span>。' +
        '數據於收盤後更新，盤中顯示前一交易日數據。' +
        '</div>',
        unsafe_allow_html=True)
else:
    st.info("法人籌碼資料暫時無法取得，請稍後重試（API 可能有流量限制）")

st.markdown("<br>", unsafe_allow_html=True)

# ── Block 4: News (Dual-Engine Tabs) ─────────────────────────────────────────
st.markdown('<div class="section-title">▍ 即時焦點新聞</div>', unsafe_allow_html=True)

def _render_news_cards(news_items: list, empty_msg: str = "目前無法取得新聞，請稍後再試"):
    """Render a list of news dicts as styled cards."""
    if not news_items:
        st.info(empty_msg)
        return
    import html as _nh
    for n in news_items:
        pub_raw  = n.get("pub", "")
        pub_clean = pub_raw[:16] if pub_raw else ""
        src_text  = n.get("source") or "Google News"
        safe_title = _nh.escape(n.get("title", ""))
        safe_link  = _nh.escape(n.get("link",  ""))
        st.markdown(
            "<div class='news-card'>"
            "<div class='news-title'>"
            "<a href='" + safe_link + "' target='_blank'>" + safe_title + "</a>"
            "</div>"
            "<div class='news-meta'>" + _nh.escape(src_text) +
            " &nbsp;·&nbsp; " + pub_clean + "</div>"
            "</div>",
            unsafe_allow_html=True,
        )

tab_finance, tab_general = st.tabs(["📊 股市財經焦點", "🌍 全網大眾與產業趨勢"])

with tab_finance:
    with st.spinner("載入財經新聞中…"):
        fin_news = fetch_news_finance(code, name)
    _render_news_cards(
        fin_news,
        empty_msg="目前無法取得財經新聞，請稍後再試"
    )

with tab_general:
    with st.spinner("載入產業趨勢新聞中…"):
        gen_news = fetch_news_general(code, name)
    _render_news_cards(
        gen_news,
        empty_msg="目前無特定大眾社會新聞，建議參考股市財經焦點。"
    )



st.markdown("""
<style>
.ai-panel{background:linear-gradient(135deg,#0d1f0d 0%,#0d1117 40%,#0d1a2d 100%);border:1px solid #30363d;border-radius:14px;padding:28px 32px;position:relative;overflow:hidden;}
.ai-panel::before{content:'';position:absolute;top:0;left:0;right:0;height:3px;background:linear-gradient(90deg,#3fb950,#58a6ff,#bc8cff);}
.ai-header{display:flex;align-items:center;gap:12px;margin-bottom:20px;}
.ai-icon{width:38px;height:38px;background:linear-gradient(135deg,#1a3a2a,#1a2a3a);border:1px solid #3fb950;border-radius:9px;display:flex;align-items:center;justify-content:center;font-size:20px;flex-shrink:0;}
.ai-title{font-family:'JetBrains Mono',monospace;font-size:13px;font-weight:700;color:#e6edf3;letter-spacing:.04em;}
.ai-subtitle{font-size:11px;color:#6e7681;margin-top:2px;}
.ai-section{margin-bottom:20px;padding:16px 18px;background:rgba(255,255,255,.03);border-radius:8px;border-left:3px solid #30363d;}
.ai-section-title{font-family:'JetBrains Mono',monospace;font-size:12px;font-weight:700;letter-spacing:.06em;margin-bottom:10px;display:flex;align-items:center;gap:7px;}
.ai-section-body{font-size:13.5px;line-height:1.9;color:#cdd9e5;}
.ai-section-body em{color:#e6edf3;font-style:normal;font-weight:600;}
.ai-footer-bar{margin-top:18px;padding-top:12px;border-top:1px solid #21262d;display:flex;align-items:center;gap:8px;font-size:10px;color:#6e7681;font-family:'JetBrains Mono',monospace;}
.ai-dot{width:6px;height:6px;border-radius:50%;background:#3fb950;display:inline-block;margin-right:4px;}
.badge-bull{display:inline-block;background:rgba(248,81,73,.12);border:1px solid rgba(248,81,73,.45);border-radius:5px;padding:2px 10px;font-size:11px;font-family:'JetBrains Mono',monospace;color:#f85149;}
.badge-bear{display:inline-block;background:rgba(63,185,80,.12);border:1px solid rgba(63,185,80,.45);border-radius:5px;padding:2px 10px;font-size:11px;font-family:'JetBrains Mono',monospace;color:#3fb950;}
.badge-neu{display:inline-block;background:rgba(210,153,34,.12);border:1px solid rgba(210,153,34,.45);border-radius:5px;padding:2px 10px;font-size:11px;font-family:'JetBrains Mono',monospace;color:#d29922;}
.score-chip{display:inline-block;background:rgba(88,166,255,.1);border:1px solid rgba(88,166,255,.35);border-radius:5px;padding:2px 10px;font-size:11px;font-family:'JetBrains Mono',monospace;color:#58a6ff;margin-left:6px;}
</style>
""", unsafe_allow_html=True)

# ── Block 5: Local Quant Analysis Engine ──────────────────────────────────────
st.markdown('<div class="section-title">▍ 量化觀點與綜合評價</div>', unsafe_allow_html=True)

import html as _html

def _safe(v, fmt=".2f", fallback="N/A"):
    """Format a numeric value safely, return fallback string if None/NaN."""
    try:
        if v is None:
            return fallback
        import math
        if math.isnan(float(v)):
            return fallback
        return format(float(v), fmt)
    except Exception:
        return fallback

def compute_price_zone_volume(df, price, band_pct=0.02):
    """
    Return (zone_lots, zone_pct) for the ±band_pct price band around price.
    zone_lots: total estimated lots in band
    zone_pct : percentage of total volume
    """
    if df is None or df.empty or not price:
        return 0, 0.0
    lo = price * (1 - band_pct)
    hi = price * (1 + band_pct)
    total_vol = 0.0
    zone_vol  = 0.0
    for _, row in df.iterrows():
        rng  = row["High"] - row["Low"]
        vol  = row["Volume"]
        total_vol += vol
        if rng > 0:
            overlap = max(0.0, min(row["High"], hi) - max(row["Low"], lo))
            zone_vol += vol * overlap / rng
        elif lo <= row["Close"] <= hi:
            zone_vol += vol
    zone_lots = zone_vol / 1000  # convert shares → lots (張)
    zone_pct  = (zone_vol / total_vol * 100) if total_vol > 0 else 0.0
    return round(zone_lots), round(zone_pct, 1)

def generate_quant_analysis(name, code, price, pct, score,
                             poc, va_lo, va_hi, pe_str, pb_str, df):
    """Pure-Python local quant analysis engine. Returns dict of section strings."""
    # ── Derived metrics ──────────────────────────────────────────────────────
    ma5_v  = float(df["Close"].rolling(5).mean().iloc[-1])  if len(df) >= 5  else None
    ma20_v = float(df["Close"].rolling(20).mean().iloc[-1]) if len(df) >= 20 else None
    ma60_v = float(df["Close"].rolling(60).mean().iloc[-1]) if len(df) >= 60 else None

    vol5_avg  = float(df["Volume"].iloc[-5:].mean())  if len(df) >= 5  else None
    vol20_avg = float(df["Volume"].iloc[-20:].mean()) if len(df) >= 20 else None
    vol_expanding = (vol5_avg and vol20_avg and vol20_avg > 0
                     and vol5_avg / vol20_avg > 1.10)

    last5     = df.iloc[-5:]
    bull_days = int((last5["Close"] >= last5["Open"]).sum())

    zone_lots, zone_pct = compute_price_zone_volume(df, price)

    # ── Section 1: MA alignment ───────────────────────────────────────────────
    ma5_s  = _safe(ma5_v)
    ma20_s = _safe(ma20_v)
    ma60_s = _safe(ma60_v)

    all_defined = all(v is not None for v in [ma5_v, ma20_v, ma60_v, price])
    if all_defined and price > ma5_v > ma20_v > ma60_v:
        ma_verdict = (
            f"當前股價 <em>NT${_safe(price)}</em> 呈現強勢的多頭排列，成功站穩在5日線（{ma5_s}）、"
            f"月線（{ma20_s}）與季線（{ma60_s}）之上，短期多方動能極為強勁，"
            f"屬於典型的強勢上攻格局。"
            f"{'成交量同步放大，攻勢具說服力，可視為有效突破。' if vol_expanding else '惟近期量能略顯保守，建議持續觀察量能是否有效跟進。'}"
        )
        s1_color = "#f85149"
        s1_label = "多頭排列 🔴"
    elif all_defined and price < ma5_v and price < ma20_v and price < ma60_v:
        ma_verdict = (
            f"當前股價 <em>NT${_safe(price)}</em> 運行於5日線（{ma5_s}）、"
            f"月線（{ma20_s}）及季線（{ma60_s}）三線之下，均線呈空頭壓制格局。"
            f"短線若無法有效收復月線，壓力依舊沉重，操作上宜保守為上，"
            f"避免追空過深但也不宜輕言抄底。"
        )
        s1_color = "#3fb950"
        s1_label = "空頭排列 🟢"
    elif all_defined and price > ma20_v:
        ma_verdict = (
            f"當前股價 <em>NT${_safe(price)}</em> 站穩月線（{ma20_s}）之上，"
            f"但5日線（{ma5_s}）與季線（{ma60_s}）間仍存在糾結，"
            f"整體技術結構偏震盪整理，尚未形成完整的多頭排列。"
            f"短線需觀察能否逐步站穩並拉開均線間距，確認多頭結構成立。"
        )
        s1_color = "#d29922"
        s1_label = "震盪整理 🟡"
    else:
        ma_verdict = (
            f"當前股價 <em>NT${_safe(price)}</em> 受制於多條均線壓力，"
            f"技術面呈多空交戰、方向不明的震盪局面。"
            f"MA5={ma5_s}，MA20={ma20_s}，MA60={ma60_s}，"
            f"均線尚未有效收斂或發散，建議等待方向明確後再行布局。"
        )
        s1_color = "#d29922"
        s1_label = "方向不明 🟡"

    # ── Section 2: POC / VA ───────────────────────────────────────────────────
    poc_s = _safe(poc)
    vah_s = _safe(va_hi)
    val_s = _safe(va_lo)

    if poc and price:
        poc_gap_pct = (price - poc) / poc * 100
        if price > poc:
            if va_hi and price > va_hi:
                poc_text = (
                    f"股價目前已突破近3個月籌碼核心壓力（POC：<em>{poc_s}</em>）"
                    f"及價值區上緣（VAH：<em>{vah_s}</em>），進入相對低籌碼的輕鬆區間。"
                    f"此區間賣壓較輕，若量能持續支撐，後續上漲空間可期；"
                    f"但需留意一旦無量回落，VAH 可能轉為重要支撐。"
                    f"VAL 下緣（<em>{val_s}</em>）為核心多方防線。"
                )
            else:
                poc_text = (
                    f"股價目前運行於近3個月籌碼成本重心（POC：<em>{poc_s}</em>）之上，"
                    f"仍處於核心價值區（VAL：<em>{val_s}</em> ～ VAH：<em>{vah_s}</em>）內。"
                    f"此處為大戶與市場集體成本的關鍵防守帶，只要不跌破 VAL，"
                    f"籌碼結構整體保持良性，短線回檔可視為布局機會。"
                )
        else:
            poc_text = (
                f"股價目前運行於近3個月籌碼痛苦壁壘線（POC：<em>{poc_s}</em>）之下，"
                f"核心價值區（VAL：<em>{val_s}</em>）尚未有效收復。"
                f"此代表現價持有者多數處於套牢狀態，反彈至 POC 附近將面臨解套賣壓。"
                f"建議以 POC 為短線反彈壓力參考，謹慎追多。"
            )
    else:
        poc_text = "POC 數據計算中，請確認已有足夠的歷史成交量資料。"

    # ── Section 3: Price zone volume ─────────────────────────────────────────
    zone_lots_fmt = f"{zone_lots:,}"
    if zone_pct >= 15:
        zone_text = (
            f"值得特別注意的是，當前價格附近（±2%）的籌碼累積張數高達 "
            f"<em>{zone_lots_fmt} 張</em>，總量佔比高達 <em>{zone_pct}%</em>。"
            f"這顯示現階段股價正處於密集的重倉換手對決區，多空在此交火猛烈，"
            f"此價格帶具備極高的支撐或壓力動能，突破或跌破將伴隨較大的方向性行情。"
        )
        zone_intensity = "密集換手區 ⚡"
        zone_color = "#f85149"
    elif zone_pct >= 8:
        zone_text = (
            f"當前價格附近（±2%）累積約 <em>{zone_lots_fmt} 張</em> 籌碼，"
            f"佔近三個月總量的 <em>{zone_pct}%</em>，屬於中等換手密度。"
            f"此區間具備一定的支撐或壓力效果，但尚未達到關鍵轉折的臨界強度，"
            f"建議結合當日成交量變化進一步研判方向。"
        )
        zone_intensity = "中等換手 📊"
        zone_color = "#d29922"
    else:
        zone_text = (
            f"當前價格附近（±2%）累積約 <em>{zone_lots_fmt} 張</em> 籌碼，"
            f"佔近三個月總量僅 <em>{zone_pct}%</em>，顯示此價格帶歷史換手稀疏，"
            f"現價位處於相對輕量區間。輕量區的特性是支撐壓力較不明確，"
            f"行情容易在此快速穿越，追價或逢低的操作節奏需相對靈活。"
        )
        zone_intensity = "輕量稀疏區 💨"
        zone_color = "#58a6ff"

    # ── Section 4: Fundamentals + final score ────────────────────────────────
    pe_val = None
    try:
        pe_val = float(pe_str) if pe_str not in ("N/A", "", None) else None
    except Exception:
        pass

    if pe_val:
        if pe_val < 12:
            pe_comment = f"本益比 <em>{pe_str}</em> 倍，估值明顯偏低，具備相當的安全邊際"
        elif pe_val < 20:
            pe_comment = f"本益比 <em>{pe_str}</em> 倍，估值合理偏低，仍具吸引力"
        elif pe_val < 30:
            pe_comment = f"本益比 <em>{pe_str}</em> 倍，估值中性，與市場主流水準相近"
        elif pe_val < 50:
            pe_comment = f"本益比 <em>{pe_str}</em> 倍，估值偏高，需有較強的成長動能支撐"
        else:
            pe_comment = f"本益比 <em>{pe_str}</em> 倍，估值顯著偏高，市場已充分反映高度預期"
    else:
        pe_comment = f"本益比資料暫缺（{pe_str}），無法進行估值比較"

    if score >= 80:
        score_verdict = "強烈看多"
        score_badge   = "badge-bull"
        score_action  = (
            f"量化投資指數最終評定為 <em>{score} 分</em>（極具投資價值）。"
            f"短線波段操作者可密切留意拉回測試 POC 線時的量縮止跌機會，分批佈局；"
            f"中線投資者若季線持續走揚，可於月線附近加碼。"
            f"若跌破月線則建議先行轉為觀望。"
        )
    elif score >= 65:
        score_verdict = "中性偏多"
        score_badge   = "badge-neu"
        score_action  = (
            f"量化投資指數評定為 <em>{score} 分</em>（中性偏多）。"
            f"建議以區間操作為主，在 POC 附近尋找低接機會，"
            f"並以月線為多空分水嶺。短線操作需設立停損，中線等待均線收斂向上後再加碼。"
        )
    elif score >= 50:
        score_verdict = "中性觀望"
        score_badge   = "badge-neu"
        score_action  = (
            f"量化投資指數評定為 <em>{score} 分</em>（中性）。"
            f"目前多空訊號混雜，不宜重倉操作。"
            f"建議等待更明確的技術或籌碼訊號出現後再行介入，"
            f"若站穩 MA20 並帶量突破前高，可視為轉強訊號。"
        )
    else:
        score_verdict = "偏空謹慎"
        score_badge   = "badge-bear"
        score_action  = (
            f"量化投資指數評定為 <em>{score} 分</em>（偏弱），"
            f"多項技術與籌碼指標顯示風險偏高。"
            f"現有持股宜設立保護性停損，避免深套；"
            f"尚未介入者建議暫時觀望，等待止跌訊號（如帶量長紅或縮量守穩支撐）確認後再評估。"
        )

    final_text = (
        f"結合市場財務估值（{pe_comment}，淨值比 P/B：<em>{pb_str}</em>），"
        f"綜合精算，{score_action}"
        f"近5日出現 <em>{bull_days} 根</em>陽線，"
        f"{'量能配合放大，買盤積極度提升。' if vol_expanding else '量能尚未有效擴張，需持續追蹤。'}"
    )

    # ── Overall sentiment badge ───────────────────────────────────────────────
    if score >= 70 and (all_defined and price > ma20_v):
        overall_label = "偏多 🔴"
        overall_badge = "badge-bull"
    elif score < 50 or (all_defined and price < ma60_v):
        overall_label = "偏空 🟢"
        overall_badge = "badge-bear"
    else:
        overall_label = "中性 🟡"
        overall_badge = "badge-neu"

    return {
        "s1_text":      ma_verdict,
        "s1_label":     s1_label,
        "s1_color":     s1_color,
        "s2_text":      poc_text,
        "s3_text":      zone_text,
        "s3_label":     zone_intensity,
        "s3_color":     zone_color,
        "s4_text":      final_text,
        "score_verdict":score_verdict,
        "score_badge":  score_badge,
        "overall_label":overall_label,
        "overall_badge":overall_badge,
    }


# ── Render ────────────────────────────────────────────────────────────────────
ana = generate_quant_analysis(
    name, code, price, pct, score,
    poc, va_lo, va_hi, pe_str, pb_str, df
)
ts_now = datetime.now().strftime("%Y/%m/%d %H:%M")

st.markdown(f"""
<div class="ai-panel">
  <div class="ai-header">
    <div class="ai-icon">🧠</div>
    <div style="flex:1;">
      <div class="ai-title">量化觀點與綜合評價 · {_html.escape(name)}（{_html.escape(code)}）</div>
      <div class="ai-subtitle">分析時間：{ts_now} &nbsp;·&nbsp; 評析架構：Gemini 核心量化模型</div>
    </div>
    <span class="{ana['overall_badge']}" style="margin-left:auto;white-space:nowrap;">{ana['overall_label']}</span>
  </div>

  <div class="ai-section" style="border-left-color:{ana['s1_color']};">
    <div class="ai-section-title" style="color:{ana['s1_color']};">
      📊 技術均線位階評價
      <span style="font-size:10px;background:rgba(255,255,255,.05);border-radius:4px;padding:1px 7px;margin-left:4px;">{ana['s1_label']}</span>
    </div>
    <div class="ai-section-body">【技術面評析】 {ana['s1_text']}</div>
  </div>

  <div class="ai-section" style="border-left-color:#58a6ff;">
    <div class="ai-section-title" style="color:#58a6ff;">
      📦 POC 籌碼成本與價值區防守看法
    </div>
    <div class="ai-section-body">【籌碼壁壘分析】 {ana['s2_text']}</div>
  </div>

  <div class="ai-section" style="border-left-color:{ana['s3_color']};">
    <div class="ai-section-title" style="color:{ana['s3_color']};">
      ⚡ 當下價格區間交易量換手評價
      <span style="font-size:10px;background:rgba(255,255,255,.05);border-radius:4px;padding:1px 7px;margin-left:4px;">{ana['s3_label']}</span>
    </div>
    <div class="ai-section-body">【即時量能換手】 {ana['s3_text']}</div>
  </div>

  <div class="ai-section" style="border-left-color:#bc8cff;">
    <div class="ai-section-title" style="color:#bc8cff;">
      🎯 基本面估值與量化綜合投資建議
      <span class="score-chip">{score} 分 · {ana['score_verdict']}</span>
    </div>
    <div class="ai-section-body">【綜合量化導航】 {ana['s4_text']}</div>
  </div>

  <div class="ai-footer-bar">
    <span class="ai-dot"></span>
    分析基於公開 OHLCV 與財務數據 · 僅供參考，不構成投資建議 · 投資人請自行判斷
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)



# ── Block 6: Fibonacci Confluence Analysis (Auto-triggered) ───────────────────
st.markdown("""
<style>
.fib-panel{background:linear-gradient(135deg,#0d1a2d 0%,#0d1117 50%,#1a0d2d 100%);
  border:1px solid #30363d;border-radius:14px;padding:26px 30px;
  position:relative;overflow:hidden;}
.fib-panel::before{content:'';position:absolute;top:0;left:0;right:0;height:3px;
  background:linear-gradient(90deg,#d29922,#f85149,#bc8cff);}
.fib-hd{font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:700;
  letter-spacing:.12em;text-transform:uppercase;color:#6e7681;
  margin:16px 0 8px 0;padding-bottom:5px;border-bottom:1px solid #21262d;}
.fib-table{width:100%;border-collapse:collapse;margin:10px 0;}
.fib-table th{background:#161b22;color:#8b949e;font-family:'JetBrains Mono',monospace;
  font-size:10px;letter-spacing:.08em;text-transform:uppercase;
  padding:7px 12px;border:1px solid #21262d;}
.fib-table td{padding:8px 12px;border:1px solid #21262d;
  font-family:'JetBrains Mono',monospace;font-size:13px;color:#e6edf3;}
.fib-table tr:hover td{background:rgba(255,255,255,.025);}
.fib382{color:#3fb950;font-weight:700;}
.fib500{color:#d29922;font-weight:700;}
.fib618{color:#f85149;font-weight:700;}
.fib786{color:#bc8cff;font-weight:700;}
.fib-seg{background:rgba(255,255,255,.025);border-radius:9px;
  padding:15px 18px;margin:12px 0;border-left:3px solid #30363d;}
.fib-seg-title{font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:700;
  letter-spacing:.07em;margin-bottom:9px;}
.fib-seg-body{font-size:13.5px;color:#cdd9e5;line-height:1.85;}
.fib-seg-body em{color:#e6edf3;font-style:normal;font-weight:600;}
.fib-resonance{border-left-color:#f85149 !important;
  background:rgba(248,81,73,.05) !important;}
.fib-neutral{border-left-color:#58a6ff !important;}
.fib-strategy-bull{border-left-color:#3fb950 !important;
  background:rgba(63,185,80,.04) !important;}
.fib-strategy-mid{border-left-color:#d29922 !important;
  background:rgba(210,153,34,.04) !important;}
.fib-strategy-bear{border-left-color:#bc8cff !important;
  background:rgba(188,140,255,.04) !important;}
.stop-chip{display:inline-block;background:rgba(248,81,73,.1);
  border:1px solid rgba(248,81,73,.4);border-radius:5px;
  padding:2px 10px;font-family:'JetBrains Mono',monospace;
  font-size:12px;font-weight:700;color:#f85149;}
.badge-bull{display:inline-block;background:rgba(248,81,73,.1);
  border:1px solid rgba(248,81,73,.4);border-radius:5px;padding:2px 9px;
  font-family:'JetBrains Mono',monospace;font-size:11px;color:#f85149;font-weight:700;}
.badge-mid{display:inline-block;background:rgba(210,153,34,.1);
  border:1px solid rgba(210,153,34,.4);border-radius:5px;padding:2px 9px;
  font-family:'JetBrains Mono',monospace;font-size:11px;color:#d29922;font-weight:700;}
.badge-bear{display:inline-block;background:rgba(63,185,80,.1);
  border:1px solid rgba(63,185,80,.4);border-radius:5px;padding:2px 9px;
  font-family:'JetBrains Mono',monospace;font-size:11px;color:#3fb950;font-weight:700;}
</style>
""", unsafe_allow_html=True)

import html as _fh

st.markdown('<div class="section-title">▍ 指標共振布局分析（斐波那契 × 均線）</div>',
            unsafe_allow_html=True)

# ── Auto-fill from current stock (3-month daily) ─────────────────────────────
_f_lo  = round(float(df["Low"].min()),  2) if not df.empty else 0.0
_f_hi  = round(float(df["High"].max()), 2) if not df.empty else 0.0
_f_cur = round(price, 2) if price else 0.0
_f_m10 = round(float(df["Close"].rolling(10).mean().iloc[-1]), 2) if len(df) >= 10 else 0.0
_f_m20 = round(float(df["Close"].rolling(20).mean().iloc[-1]), 2) if len(df) >= 20 else 0.0
_f_m60 = round(float(df["Close"].rolling(60).mean().iloc[-1]), 2) if len(df) >= 60 else 0.0

# Session-state: auto-update when stock changes
_FIB_SS = "fib2_stock"
_FIB_KEYS = {
    "fib2_lo": _f_lo, "fib2_hi": _f_hi, "fib2_cur": _f_cur,
    "fib2_m10": _f_m10, "fib2_m20": _f_m20, "fib2_m60": _f_m60,
}
if st.session_state.get(_FIB_SS) != ticker_str:
    for k, v in _FIB_KEYS.items():
        st.session_state[k] = v
    st.session_state[_FIB_SS] = ticker_str

st.markdown(
    "<div style='font-size:11px;color:#6e7681;margin-bottom:10px;'>"
    "&#x2139;&#xFE0F; 數值自動帶入近3個月波段（可手動微調，報告即時重算）</div>",
    unsafe_allow_html=True)

# ── Input widgets (session-state bound, no value= arg) ───────────────────────
_fi_c1, _fi_c2, _fi_c3 = st.columns(3)
with _fi_c1:
    fi_lo  = st.number_input("📍 波段起漲點（最低價）", step=0.5, format="%.2f", key="fib2_lo")
    fi_hi  = st.number_input("📍 波段最高點（最高價）", step=0.5, format="%.2f", key="fib2_hi")
    fi_cur = st.number_input("💰 現價",                step=0.5, format="%.2f", key="fib2_cur")
with _fi_c2:
    fi_m10 = st.number_input("MA10（攻擊線）", step=0.5, format="%.2f", key="fib2_m10")
    fi_m20 = st.number_input("MA20（月線）",   step=0.5, format="%.2f", key="fib2_m20")
    fi_m60 = st.number_input("MA60（季線）",   step=0.5, format="%.2f", key="fib2_m60")
with _fi_c3:
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        "<div style='background:#161b22;border:1px solid #30363d;border-radius:8px;"
        "padding:14px 16px;font-size:12px;color:#8b949e;line-height:1.7;'>"
        "&#x26A1; <strong style='color:#d29922;'>自動觸發</strong><br>"
        "切換股票即時重算<br>手動修改數值亦即時更新<br>"
        "<span style='color:#6e7681;font-size:10px;'>基準：近3個月日線</span>"
        "</div>",
        unsafe_allow_html=True)

# ── Core Fibonacci engine (runs automatically every render) ───────────────────
_fib_valid = fi_hi > fi_lo > 0 and fi_cur > 0

def _fib_price(hi, lo, r):
    return round(hi - (hi - lo) * r, 2)

def _near(a, b, pct=1.5):
    return abs(a - b) / b * 100 <= pct if b > 0 else False

def _vs_cur(fp, cur):
    if fp <= 0 or cur <= 0:
        return "—", "#6e7681"
    d = cur - fp
    p = d / fp * 100
    if abs(p) < 0.5:
        return "⬛ 現價附近", "#d29922"
    if d > 0:
        return f"&#x25B2; 現價高 +{p:.1f}%", "#8b949e"
    return f"&#x25BC; 現價低 {p:.1f}%", "#3fb950"

if _fib_valid:
    diff  = fi_hi - fi_lo
    f236  = _fib_price(fi_hi, fi_lo, 0.236)
    f382  = _fib_price(fi_hi, fi_lo, 0.382)
    f500  = _fib_price(fi_hi, fi_lo, 0.500)
    f618  = _fib_price(fi_hi, fi_lo, 0.618)
    f786  = _fib_price(fi_hi, fi_lo, 0.786)
    stop  = f786
    retrace_pct = round((fi_hi - fi_cur) / diff * 100, 1) if diff > 0 else 0

    # ── MA proximity ──────────────────────────────────────────────────────────
    mas = {"MA10": fi_m10, "MA20（月線）": fi_m20, "MA60（季線）": fi_m60}
    fibs = {"0.382": f382, "0.500": f500, "0.618": f618}

    resonance_hits = []
    for ma_name, ma_val in mas.items():
        if ma_val <= 0:
            continue
        for ratio, fp in fibs.items():
            if _near(ma_val, fp, pct=1.5):
                overlap_lo = round(min(ma_val, fp) * 0.985, 2)
                overlap_hi = round(max(ma_val, fp) * 1.015, 2)
                resonance_hits.append((ma_name, ma_val, ratio, fp, overlap_lo, overlap_hi))

    # Also check current price vs fibs
    cur_hits = []
    for ratio, fp in fibs.items():
        if _near(fi_cur, fp, pct=1.5):
            cur_hits.append((ratio, fp))

    # ── Strategy determination ─────────────────────────────────────────────────
    if fi_cur >= f382:
        strategy_cls = "fib-strategy-bull"
        strategy_badge = "<span class='badge-bull'>強勢多頭區</span>"
        strategy_text = (
            "現價（<em>" + str(fi_cur) + "</em>）位於 Fib 0.382 防線（<em>" + str(f382) + "</em>）之上，"
            "屬於<em>強勢股沿均線控盤格局</em>。"
            "建議策略：強勢控盤期間以均線為支撐，拉回不破 0.382 位階（" + str(f382) + "）可<em>分批加碼</em>。"
            "0.382 附近若出現量縮止跌長下影線K棒，為最高勝率的右側進場點。"
            "持股者以 MA20（" + str(fi_m20) + "）為保護性停損參考。"
        )
    elif fi_cur >= f500:
        strategy_cls = "fib-strategy-mid"
        strategy_badge = "<span class='badge-mid'>中性洗盤區</span>"
        strategy_text = (
            "現價（<em>" + str(fi_cur) + "</em>）跌破 0.382（" + str(f382) + "）"
            "但仍守在多空分水嶺 0.5（<em>" + str(f500) + "</em>）之上，"
            "進入<em>震盪洗盤整理</em>階段。"
            "建議策略：轉為中性觀望，耐心等待 0.382 收復確認多頭恢復，"
            "或等待股價拉回至 0.618 黃金買點（" + str(f618) + "）附近量縮止跌後分批承接。"
            "0.500 若出現收腳K棒可嘗試輕倉試單，停損設跌破 0.618。"
        )
    elif fi_cur >= f618:
        strategy_cls = "fib-strategy-mid"
        strategy_badge = "<span class='badge-mid'>關鍵支撐測試</span>"
        strategy_text = (
            "現價（<em>" + str(fi_cur) + "</em>）已跌入 0.500 ～ 0.618 之間，"
            "正在測試黃金買點（0.618 = <em>" + str(f618) + "</em>）的籌碼強度。"
            "建議策略：以 0.618 為<em>長線核心布局區</em>，"
            "等待量縮（萎縮30%以上）搭配長下影線K棒確認止跌後分批進場。"
            "第一批 40% 在 0.618 附近，第二批 40% 等隔日實體紅K確認，剩餘 20% 留作追漲。"
            "若 0.618 無量守穩，波段反彈空間可期待回測 0.382。"
        )
    else:
        strategy_cls = "fib-strategy-bear"
        strategy_badge = "<span class='badge-bear'>深度回測警戒</span>"
        strategy_text = (
            "現價（<em>" + str(fi_cur) + "</em>）已跌破黃金買點 0.618（" + str(f618) + "），"
            "進入<em>深度回測警戒區</em>。"
            "建議策略：此階段不宜輕易抄底，需等 0.786 位階（<em>" + str(f786) + "</em>）出現明顯量縮止跌型態。"
            "若跌破 0.786 則代表此波段起漲結構瓦解，應<em>果斷停損</em>，等待下一個起漲點重新評估。"
        )

    # ── Table rows ───────────────────────────────────────────────────────────
    def _trow(ratio, fp, cls, ma_hits):
        vs, vc   = _vs_cur(fp, fi_cur)
        ma_str   = " · ".join(
            f"{mn}={mv:.2f}" for mn, mv in mas.items()
            if mv > 0 and _near(fp, mv, 1.5)
        ) or "—"
        res_icon = "🔴" if ma_str != "—" else ""
        return (
            "<tr>"
            "<td class='" + cls + "'>" + ratio + "</td>"
            "<td class='" + cls + "'>" + str(fp) + "</td>"
            "<td>" + ma_str + " " + res_icon + "</td>"
            "<td style='color:" + vc + ";'>" + vs + "</td>"
            "</tr>"
        )

    ma_rows_html = ""
    for mn, mv in mas.items():
        if mv <= 0:
            continue
        d  = fi_cur - mv
        p  = d / mv * 100 if mv > 0 else 0
        vc = "#3fb950" if d < 0 else "#8b949e"
        arr = "&#x25B2; +" if d > 0 else "&#x25BC; "
        ma_rows_html += (
            "<tr style='background:rgba(88,166,255,.03);'>"
            "<td colspan='2' style='color:#58a6ff;font-weight:700;font-family:var(--mono);'>"
            + mn + " = " + str(mv) + "</td>"
            "<td colspan='2' style='color:" + vc + ";'>"
            "現價 " + arr + str(round(p, 1)) + "%</td></tr>"
        )

    table_html = (
        "<table class='fib-table'>"
        "<thead><tr><th>Fib 比率</th><th>黃金支撐價</th><th>均線共振</th><th>vs 現價</th></tr></thead>"
        "<tbody>"
        + _trow("0.236", f236, "fib382", mas)
        + _trow("0.382", f382, "fib382", mas)
        + _trow("0.500", f500, "fib500", mas)
        + _trow("0.618", f618, "fib618", mas)
        + _trow("0.786", f786, "fib786", mas)
        + "<tr><th colspan='4' style='background:#0d1117;color:#58a6ff;"
          "font-size:10px;padding:5px 12px;'>— 均線現況 —</th></tr>"
        + ma_rows_html
        + "</tbody></table>"
    )

    # ── Seg 1: Fibonacci support description ─────────────────────────────────
    if fi_cur > f382:
        cur_zone = "0.382 強勢支撐（<em>" + str(f382) + "</em>）之上，多頭格局完整"
    elif fi_cur > f500:
        cur_zone = "0.382（" + str(f382) + "）與 0.500（<em>" + str(f500) + "</em>）之間，進入洗盤整理"
    elif fi_cur > f618:
        cur_zone = "0.500（" + str(f500) + "）與 0.618（<em>" + str(f618) + "</em>）之間，測試黃金買點"
    else:
        cur_zone = "0.618（" + str(f618) + "）之下，深度回測警戒中"

    seg1_body = (
        "當前個股從波段高點 <em>" + str(fi_hi) + "</em> 回檔，"
        "關鍵黃金分割防線分別為："
        "<em>強勢支撐 0.382 位階（" + str(f382) + "）</em>、"
        "<em>多空分水嶺 0.500 位階（" + str(f500) + "）</em>、"
        "及<em>深度黃金買點 0.618 位階（" + str(f618) + "）</em>。"
        "<br>目前回撤幅度 <em>" + str(retrace_pct) + "%</em>，"
        "現價（" + str(fi_cur) + "）位於 " + cur_zone + "。"
    )

    # ── Seg 2: Resonance detection ────────────────────────────────────────────
    if resonance_hits or cur_hits:
        resonance_cls  = "fib-resonance"
        resonance_title = "<span style='color:#f85149;'>⚡ 指標共振警戒</span>"
        res_lines = []
        for ma_name, ma_val, ratio, fp, ov_lo, ov_hi in resonance_hits:
            res_lines.append(
                "偵測到 <em>" + ma_name + "（" + str(ma_val) + "）</em>"
                " 與 Fib <em>" + ratio + "（" + str(fp) + "）</em>"
                " 在 <em>" + str(ov_lo) + " ～ " + str(ov_hi) + "</em> 發生強烈共振！"
                "此處同時為均線防守點與波段籌碼成本核心，"
                "具備<em>極強止跌回升或破位殺多動能</em>。"
            )
        for ratio, fp in cur_hits:
            res_lines.append(
                "⚠️ 現價（" + str(fi_cur) + "）正位於 Fib <em>" + ratio
                + "（" + str(fp) + "）</em> 黃金位附近（±1.5%），"
                "為當前<em>最關鍵的多空攻防點</em>，需密切觀察K棒收盤方向。"
            )
        seg2_body = "<br>".join(res_lines)
    else:
        resonance_cls  = "fib-neutral"
        resonance_title = "<span style='color:#58a6ff;'>📊 區間震盪檢視</span>"
        seg2_body = (
            "目前主要均線（MA10=" + str(fi_m10) + "、MA20=" + str(fi_m20)
            + "、MA60=" + str(fi_m60) + "）"
            "與斐波那契各位階尚未發生直接價格共振（±1.5% 內無重疊），"
            "股價正處於各防線間的<em>區間換手洗盤</em>階段。"
            "建議耐心等待股價觸及主要 Fib 位階並出現均線靠攏後，"
            "再尋找具共振加持的高確定性進場點。"
        )

    # ── Render full panel ────────────────────────────────────────────────────
    stop_pct = round((fi_hi - stop) / fi_hi * 100, 1) if fi_hi > 0 else 0

    _header_html = (
        "<div style='display:flex;align-items:center;gap:12px;margin-bottom:16px;'>"
        "<div style='width:38px;height:38px;background:linear-gradient(135deg,#2a1a0d,#1a0d2a);"
        "border:1px solid #d29922;border-radius:9px;font-size:20px;"
        "display:flex;align-items:center;justify-content:center;flex-shrink:0;'>&#x1F4D0;</div>"
        "<div style='flex:1;'>"
        "<div style='font-family:var(--mono);font-size:13px;font-weight:700;color:#e6edf3;'>"
        "指標共振布局分析 · " + _fh.escape(name) + "（" + _fh.escape(code) + "）</div>"
        "<div style='font-size:11px;color:#6e7681;margin-top:2px;'>"
        "波段 " + str(fi_lo) + " &#x2192; " + str(fi_hi)
        + " ｜ 現價 " + str(fi_cur)
        + " ｜ 已回撤 " + str(retrace_pct) + "% ｜ 自動計算模式"
        "</div></div>"
        + strategy_badge
        + "</div>"
    )
    _seg1_html = (
        "<div class='fib-seg' style='border-left-color:#d29922;margin-top:14px;'>"
        "<div class='fib-seg-title' style='color:#d29922;'>&#x1F4D0; 斐波那契黃金支撐防線</div>"
        "<div class='fib-seg-body'>" + seg1_body + "</div>"
        "</div>"
    )
    _seg2_html = (
        "<div class='fib-seg " + resonance_cls + "'>"
        "<div class='fib-seg-title'>" + resonance_title + "</div>"
        "<div class='fib-seg-body'>" + seg2_body + "</div>"
        "</div>"
    )
    _seg3_html = (
        "<div class='fib-seg " + strategy_cls + "'>"
        "<div class='fib-seg-title' style='color:#e6edf3;'>&#x1F3AF; 法人級波段布局策略</div>"
        "<div class='fib-seg-body'>" + strategy_text + "</div>"
        "</div>"
    )
    _stop_html = (
        "<div style='background:rgba(248,81,73,.05);border:1px solid rgba(248,81,73,.28);"
        "border-radius:9px;padding:12px 16px;margin-top:12px;'>"
        "<div style='font-family:var(--mono);font-size:10px;font-weight:700;"
        "color:#f85149;letter-spacing:.08em;margin-bottom:6px;'>&#x26D4; 風控停損防線</div>"
        "<div style='font-size:13px;color:#cdd9e5;line-height:1.8;'>"
        "若收盤跌破 <span class='stop-chip'>0.786 位 = " + str(stop) + "</span>"
        " 並確認站穩以下，代表本波段起漲結構<strong>完全瓦解</strong>，"
        "應<strong>果斷停損出場，不可抱單凹單</strong>。"
        "由高點計最大容忍回撤：<span style='color:#f85149;font-weight:700;'>"
        + str(stop_pct) + "%</span>"
        "</div></div>"
    )
    _footer_html = (
        "<div style='margin-top:14px;padding-top:11px;border-top:1px solid #21262d;"
        "font-size:10px;color:#6e7681;font-family:var(--mono);'>"
        "<span style='display:inline-block;width:6px;height:6px;border-radius:50%;"
        "background:#d29922;margin-right:6px;vertical-align:middle;'></span>"
        "斐波那契回撤 × 移動平均共振 · 自動計算 · 僅供研究參考 · 投資人請自行判斷"
        "</div>"
    )
    _panel_html = (
        "<div class='fib-panel'>"
        + _header_html
        + "<div class='fib-hd'>【數據對照表】黃金分割支撐 × 均線位置</div>"
        + table_html
        + _seg1_html
        + _seg2_html
        + _seg3_html
        + _stop_html
        + _footer_html
        + "</div>"
    )
    st.markdown(_panel_html, unsafe_allow_html=True)

else:
    st.markdown(
        "<div class='fib-panel' style='opacity:.6;'>"
        "<div style='text-align:center;padding:24px;color:#6e7681;'>"
        "&#x26A0;&#xFE0F; 請確認波段最高點 &gt; 起漲點 &gt; 0，且已填入現價"
        "</div></div>",
        unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)



# ── Block 7: Volume Profile Confluence & Momentum Classification ──────────────
st.markdown("""
<style>
.vp-panel{background:linear-gradient(135deg,#0d1117 0%,#111820 50%,#150d1a 100%);
  border:1px solid #30363d;border-radius:14px;padding:26px 30px;
  position:relative;overflow:hidden;}
.vp-panel::before{content:'';position:absolute;top:0;left:0;right:0;height:3px;
  background:linear-gradient(90deg,#58a6ff,#3fb950,#d29922);}
.vp-section-hd{font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:700;
  letter-spacing:.12em;text-transform:uppercase;color:#6e7681;
  margin:16px 0 8px 0;padding-bottom:5px;border-bottom:1px solid #21262d;}
.state-a{background:rgba(63,185,80,.09);border:1px solid rgba(63,185,80,.4);
  border-radius:10px;padding:14px 18px;margin:10px 0;}
.state-b{background:rgba(248,81,73,.09);border:1px solid rgba(248,81,73,.4);
  border-radius:10px;padding:14px 18px;margin:10px 0;}
.state-label-a{font-family:'JetBrains Mono',monospace;font-size:12px;font-weight:700;
  color:#3fb950;letter-spacing:.06em;}
.state-label-b{font-family:'JetBrains Mono',monospace;font-size:12px;font-weight:700;
  color:#f85149;letter-spacing:.06em;}
.vp-table{width:100%;border-collapse:collapse;margin:10px 0;font-size:13px;}
.vp-table th{background:#161b22;color:#8b949e;font-family:'JetBrains Mono',monospace;
  font-size:10px;letter-spacing:.08em;text-transform:uppercase;
  padding:7px 11px;border:1px solid #21262d;}
.vp-table td{padding:8px 11px;border:1px solid #21262d;
  font-family:'JetBrains Mono',monospace;color:#e6edf3;}
.vp-table tr:hover td{background:rgba(255,255,255,.025);}
.vp-key{color:#d29922;font-weight:700;}
.vp-green{color:#3fb950;font-weight:700;}
.vp-red{color:#f85149;font-weight:700;}
.vp-blue{color:#58a6ff;font-weight:700;}
.vp-purple{color:#bc8cff;font-weight:700;}
.vp-res-box{background:rgba(88,166,255,.06);border:1px solid rgba(88,166,255,.3);
  border-radius:10px;padding:15px 18px;margin:12px 0;}
.vp-res-title{font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:700;
  color:#58a6ff;letter-spacing:.08em;text-transform:uppercase;margin-bottom:10px;}
.vp-signal-row{display:flex;align-items:flex-start;gap:10px;
  padding:9px 0;border-bottom:1px solid #21262d;}
.vp-signal-row:last-child{border-bottom:none;}
.vp-signal-body{font-size:13px;color:#cdd9e5;line-height:1.75;}
.vp-signal-body strong{color:#e6edf3;}
.vp-stop-box{background:rgba(248,81,73,.06);border:1px solid rgba(248,81,73,.3);
  border-radius:10px;padding:13px 17px;margin-top:12px;}
.vp-stop-title{font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:700;
  color:#f85149;letter-spacing:.08em;margin-bottom:7px;}
.vp-idle{text-align:center;padding:30px 20px;color:#6e7681;font-size:13px;line-height:1.8;}
.chip-tag{display:inline-block;border-radius:5px;padding:2px 9px;margin:2px 3px;
  font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:700;}
.chip-a{background:rgba(63,185,80,.12);border:1px solid rgba(63,185,80,.4);color:#3fb950;}
.chip-b{background:rgba(248,81,73,.12);border:1px solid rgba(248,81,73,.4);color:#f85149;}
.chip-n{background:rgba(88,166,255,.12);border:1px solid rgba(88,166,255,.4);color:#58a6ff;}
.chip-w{background:rgba(210,153,34,.12);border:1px solid rgba(210,153,34,.4);color:#d29922;}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="section-title">▍ 量價共振與動態型態策略（飆股雙軌濾網）</div>',
    unsafe_allow_html=True)

import html as _h2
import math as _m2


# ── Helper: classify stock state ─────────────────────────────────────────────
def classify_state(cur_p, poc_val, vah_val, val_val):
    """
    State A: price within or near value area  (cur <= VAH * 1.08)
    State B: strong breakout far above VAH    (cur >  VAH * 1.08)
    """
    if vah_val <= 0:
        return "A"
    threshold = vah_val * 1.08
    return "B" if cur_p > threshold else "A"


# ── Helper: find explosion candle (highest single-day volume in last 20 days) ─
def find_explosion_candle(df_local):
    if df_local is None or len(df_local) < 2:
        return None, None, None
    recent = df_local.iloc[-20:]
    idx    = recent["Volume"].idxmax()
    row    = recent.loc[idx]
    return idx.strftime("%m/%d"), float(row["Low"]), float(row["High"])


# ── Core analysis engine ──────────────────────────────────────────────────────
def run_vp_analysis(cur_p, poc_v, vah_v, val_v, ma10_v, ma20_v,
                    swing_lo, swing_hi, df_local):

    state = classify_state(cur_p, poc_v, vah_v, val_v)

    # Fibonacci from swing lo/hi
    def fib(r):
        return round(swing_hi - (swing_hi - swing_lo) * r, 2)

    f382, f500, f618 = fib(0.382), fib(0.500), fib(0.618)

    # Proximity check
    def near(a, b, pct=2.0):
        return abs(a - b) / b * 100 <= pct if b > 0 else False

    # POC vs MA20 resonance
    poc_ma20_res = near(poc_v, ma20_v) if poc_v > 0 and ma20_v > 0 else False

    # Explosion candle
    exp_date, exp_low, exp_high = find_explosion_candle(df_local)

    # Distance metrics
    def pct_from(base, target):
        return round((target - base) / base * 100, 1) if base > 0 else 0

    poc_gap   = pct_from(poc_v, cur_p)   if poc_v  > 0 else None
    vah_gap   = pct_from(vah_v, cur_p)   if vah_v  > 0 else None
    ma10_gap  = pct_from(ma10_v, cur_p)  if ma10_v > 0 else None
    ma20_gap  = pct_from(ma20_v, cur_p)  if ma20_v > 0 else None

    # State A: best confluence zone = POC / VAL / Fib overlap with MA20
    # State B: key support = explosion candle low + MA10
    results = dict(
        state=state,
        f382=f382, f500=f500, f618=f618,
        poc_ma20_res=poc_ma20_res,
        exp_date=exp_date, exp_low=exp_low, exp_high=exp_high,
        poc_gap=poc_gap, vah_gap=vah_gap,
        ma10_gap=ma10_gap, ma20_gap=ma20_gap,
    )
    return results


# ── Session-state driven inputs (fixes stale values on stock switch) ─────────
_VP_KEYS = ["vp_lo","vp_hi","vp_cur","vp_poc","vp_vah","vp_val","vp_m10","vp_m20"]

# Auto-fill defaults from current stock data
_auto = {
    "vp_lo":  round(float(df["Low"].min()),  2) if not df.empty else 0.0,
    "vp_hi":  round(float(df["High"].max()), 2) if not df.empty else 0.0,
    "vp_cur": round(price, 2) if price else 0.0,
    "vp_poc": round(poc,   2) if poc   else 0.0,
    "vp_vah": round(va_hi, 2) if va_hi else 0.0,
    "vp_val": round(va_lo, 2) if va_lo else 0.0,
    "vp_m10": round(float(df["Close"].rolling(10).mean().iloc[-1]), 2) if len(df) >= 10 else 0.0,
    "vp_m20": round(float(df["Close"].rolling(20).mean().iloc[-1]), 2) if len(df) >= 20 else 0.0,
}

# Track which stock the panel was last loaded for
_panel_stock_key = "vp_panel_stock"
if st.session_state.get(_panel_stock_key) != ticker_str:
    # New stock selected → push auto values into session state
    for k, v in _auto.items():
        st.session_state[k] = v
    st.session_state[_panel_stock_key] = ticker_str

# ── Top bar: stock label + clear button ──────────────────────────────────────
top_l, top_r = st.columns([3, 1])
with top_l:
    st.markdown(
        f"<div style='background:#161b22;border:1px solid #30363d;border-radius:8px;"
        f"padding:10px 16px;display:flex;align-items:center;gap:10px;'>"
        f"<span style='font-size:18px;'>📌</span>"
        f"<div>"
        f"<div style='font-family:var(--mono);font-size:12px;font-weight:700;"
        f"color:#58a6ff;letter-spacing:.05em;'>目前分析股票</div>"
        f"<div style='font-size:16px;font-weight:700;color:#e6edf3;margin-top:2px;'>"
        f"{name} &nbsp;<span style='color:#58a6ff;'>{code}</span>"
        f"&nbsp;<span style='font-family:var(--mono);font-size:11px;color:#6e7681;'>"
        f"({ticker_str})</span></div>"
        f"</div></div>",
        unsafe_allow_html=True)
with top_r:
    if st.button("🔄 切換新股票 / 清空數據",
                 use_container_width=True, key="vp_clear"):
        for k in _VP_KEYS:
            st.session_state[k] = 0.0
        st.session_state[_panel_stock_key] = None
        st.rerun()

st.markdown(
    "<div style='font-size:11px;color:#6e7681;margin:10px 0 10px 0;'>"
    "&#x2139;&#xFE0F; 數值已自動帶入當前股票 · 點擊「切換新股票」可清空後手動填入精確數據</div>",
    unsafe_allow_html=True)

# ── Input widgets bound to session state ─────────────────────────────────────
vp_col1, vp_col2, vp_col3 = st.columns(3)
with vp_col1:
    vp_lo  = st.number_input("波段起漲點", step=0.5, format="%.2f", key="vp_lo")
    vp_hi  = st.number_input("波段最高點", step=0.5, format="%.2f", key="vp_hi")
    vp_cur = st.number_input("現價",       step=0.5, format="%.2f", key="vp_cur")
with vp_col2:
    vp_poc = st.number_input("POC（量控點）",      step=0.5, format="%.2f", key="vp_poc")
    vp_vah = st.number_input("VAH（價值區上緣）",  step=0.5, format="%.2f", key="vp_vah")
    vp_val = st.number_input("VAL（價值區下緣）",  step=0.5, format="%.2f", key="vp_val")
with vp_col3:
    vp_m10 = st.number_input("MA10（攻擊線）", step=0.5, format="%.2f", key="vp_m10")
    vp_m20 = st.number_input("MA20（月線）",   step=0.5, format="%.2f", key="vp_m20")
    st.markdown("<br>", unsafe_allow_html=True)
    vp_run = st.button("⚡ 執行量價共振分析",
                        type="primary", use_container_width=True, key="vp_run")

vp_out = st.empty()

_vp_valid = vp_hi > vp_lo > 0 and vp_cur > 0

if vp_run:
    if not _vp_valid:
        vp_out.warning("⚠️ 請確認：波段最高點 > 起漲點 > 0，且填入現價。")
    else:
        res = run_vp_analysis(
            vp_cur, vp_poc, vp_vah, vp_val,
            vp_m10, vp_m20, vp_lo, vp_hi, df)

        state     = res["state"]
        f382      = res["f382"]
        f500      = res["f500"]
        f618      = res["f618"]
        exp_date  = res["exp_date"] or "N/A"
        exp_low   = res["exp_low"]
        exp_high  = res["exp_high"]

        def _vs(base, cur):
            if base <= 0:
                return "—"
            d = cur - base
            p = d / base * 100
            col = "#3fb950" if d < 0 else "#8b949e"
            arr = "&#x25B2; +" if d > 0 else "&#x25BC; "
            return "<span style='color:" + col + ";'>" + arr + str(round(p, 1)) + "%</span>"

        # ── State banner ─────────────────────────────────────────────────────
        if state == "A":
            state_html = (
                "<div class='state-a'>"
                "<div class='state-label-a'>&#x2705; 狀態 A：箱型整理 / 溫和墊高</div>"
                "<div style='font-size:13px;color:#cdd9e5;margin-top:8px;line-height:1.75;'>"
                "現價（" + str(vp_cur) + "）尚未遠離 VAH（" + str(vp_vah) + "），"
                "屬於<strong>籌碼安全區內的正常回測</strong>。"
                "分析核心切換為「Volume Profile + 月線共振」，"
                "以 POC / VAL 為長線大戶重兵基地定位，搭配 Fib 分批布局。"
                "</div></div>"
            )
        else:
            above_vah = round((vp_cur - vp_vah) / vp_vah * 100, 1) if vp_vah > 0 else 0
            above_poc = round((vp_cur - vp_poc) / vp_poc * 100, 1) if vp_poc > 0 else 0
            state_html = (
                "<div class='state-b'>"
                "<div class='state-label-b'>&#x26A1; 狀態 B：題材飆股 / 強勢垂直噴出</div>"
                "<div style='font-size:13px;color:#cdd9e5;margin-top:8px;line-height:1.75;'>"
                "現價（" + str(vp_cur) + "）已高於 VAH 達 <strong style='color:#f85149;'>"
                + str(above_vah) + "%</strong>，"
                "超越 POC 達 <strong style='color:#f85149;'>" + str(above_poc) + "%</strong>。<br>"
                "<strong style='color:#f85149;'>&#x26A0;&#xFE0F; 舊 POC 已具備嚴重落後性</strong>，"
                "切換為「強勢股操作邏輯」：放棄底部 POC 尋求，"
                "改以<strong>爆量K棒低點 + MA10 攻擊線</strong>為即時支撐核心。"
                "</div></div>"
            )

        # ── Data table ───────────────────────────────────────────────────────
        def row(label, val, cls, vs_base=None):
            val_s = str(val) if val else "N/A"
            vs_s  = _vs(vs_base, vp_cur) if vs_base and vs_base > 0 else "—"
            return (
                "<tr><td>" + label + "</td>"
                "<td class='" + cls + "'>" + val_s + "</td>"
                "<td>" + vs_s + "</td></tr>"
            )

        if state == "A":
            poc_res_badge = (
                "<span class='chip-a'>&#x1F9F2; POC × MA20 共振</span>"
                if res["poc_ma20_res"] else
                "<span class='chip-n'>POC 無均線共振</span>"
            )
            table_rows = (
                row("Fib 0.382 支撐", f382, "vp-green", f382) +
                row("Fib 0.500 支撐", f500, "vp-key",   f500) +
                row("Fib 0.618 支撐", f618, "vp-red",   f618) +
                row("POC（量控點）",  vp_poc, "vp-key", vp_poc) +
                row("VAH（價值區上緣）", vp_vah, "vp-blue", vp_vah) +
                row("VAL（價值區下緣）", vp_val, "vp-green", vp_val) +
                row("MA20（月線）",   vp_m20, "vp-blue", vp_m20)
            )
            res_section = (
                "<div class='vp-res-box'>"
                "<div class='vp-res-title'>&#x1F3AF; 長線大戶重兵基地（狀態 A 共振核心）</div>"
                + poc_res_badge +
                "<div style='font-size:13px;color:#cdd9e5;margin-top:10px;line-height:1.8;'>"
                "主要布局帶：<strong style='color:#d29922;'>" + str(f382) + " ～ " + str(f618) + "</strong>"
                "（Fib 0.382 至 0.618 × POC " + str(vp_poc) + " 防守）<br>"
                "VAL（" + str(vp_val) + "）為<strong>多方最終防線</strong>，"
                "跌破代表籌碼結構惡化；"
                "若 Fib 0.618 與 MA20 同時出現量縮 K 棒，為最高勝率進場點。<br>"
                "分批策略：<strong style='color:#e6edf3;'>40%</strong>（Fib 0.382 量縮止跌）、"
                "<strong style='color:#e6edf3;'>40%</strong>（0.5 / POC 確認紅K）、"
                "<strong style='color:#e6edf3;'>20%</strong>（0.618 守穩加碼）"
                "</div></div>"
            )
            stop_price = vp_val if vp_val > 0 else f618
            stop_label = "VAL（" + str(stop_price) + "）"
        else:
            exp_low_s  = str(round(exp_low, 2))  if exp_low  else "N/A"
            exp_high_s = str(round(exp_high, 2)) if exp_high else "N/A"
            ma10_near_exp = (
                abs(vp_m10 - exp_low) / exp_low * 100 <= 3.0
                if vp_m10 > 0 and exp_low and exp_low > 0 else False
            )
            resonance_badge = (
                "<span class='chip-b'>&#x1F525; 爆量低點 × MA10 共振</span>"
                if ma10_near_exp else
                "<span class='chip-w'>爆量低點 與 MA10 尚有距離</span>"
            )
            table_rows = (
                row("MA10（攻擊線）", vp_m10, "vp-red",  vp_m10) +
                row("MA20（月線）",   vp_m20, "vp-blue", vp_m20) +
                row("爆量K低點（" + exp_date + "）", exp_low_s, "vp-red",
                    float(exp_low_s) if exp_low_s != "N/A" else None) +
                row("爆量K高點（" + exp_date + "）", exp_high_s, "vp-purple", None) +
                row("Fib 0.382 支撐", f382, "vp-green", f382) +
                row("Fib 0.618 支撐", f618, "vp-key",   f618) +
                row("VAH（價值區上緣）", vp_vah, "vp-blue", vp_vah)
            )
            res_section = (
                "<div class='vp-res-box'>"
                "<div class='vp-res-title'>&#x26A1; 強勢股中途換手站（狀態 B 即時支撐）</div>"
                + resonance_badge +
                "<div style='font-size:13px;color:#cdd9e5;margin-top:10px;line-height:1.8;'>"
                "核心即時支撐：<strong style='color:#f85149;'>爆量K低點 " + exp_low_s + "</strong>"
                "（" + exp_date + " 觸發）<br>"
                "第二道防線：<strong style='color:#58a6ff;'>MA10 攻擊線 " + str(vp_m10) + "</strong>"
                "（飆股強勢格局，MA10 即為多空分水嶺）<br>"
                "前波橫盤平台頂部若與 MA10 重疊，為<strong>最具說服力的中途換手站</strong>，"
                "也是第一批進場的黃金位。<br>"
                "分批策略：<strong style='color:#e6edf3;'>50%</strong>（爆量K低點附近量縮止跌）、"
                "<strong style='color:#e6edf3;'>50%</strong>（MA10 確認實體紅K向上）"
                "</div></div>"
            )
            stop_price = exp_low if exp_low else f618
            stop_label = "爆量K低點（" + str(round(stop_price, 2)) + "）"

        # ── Signal filters ────────────────────────────────────────────────────
        signals_html = (
            "<div style='background:rgba(255,255,255,.02);border-radius:8px;padding:4px 14px;'>"
            "<div class='vp-signal-row'>"
            "<span style='font-size:16px;flex-shrink:0;margin-top:2px;'>&#x1F4C9;</span>"
            "<div class='vp-signal-body'>"
            "<strong>【量能濾網】</strong> "
            "拉回測試支撐過程中，成交量必須<strong>顯著萎縮</strong>"
            "（萎縮 30～50% 為佳），代表浮額洗清、賣壓竭盡。"
            "若拉回仍維持大量或出現<strong>跌停大量</strong>，"
            "代表籌碼出現異常賣壓，需縮小部位觀察或直接出場。"
            "</div></div>"
            "<div class='vp-signal-row'>"
            "<span style='font-size:16px;flex-shrink:0;margin-top:2px;'>&#x1F56F;&#xFE0F;</span>"
            "<div class='vp-signal-body'>"
            "<strong>【K線型態確認】</strong> 在支撐位出現以下任一訊號方視為有效止跌：<br>"
            "① <strong>長下影線K棒</strong>（錘子線／蜻蜓十字）：下方買盤強力撐接<br>"
            "② <strong>次日止跌實體紅K</strong>：量能同步溫和放大確認守穩<br>"
            "③ <strong>強勢股專屬</strong>：跳空缺口不回補，直接往上噴出（Gap &amp; Go）"
            "</div></div>"
            "</div>"
        )

        # ── Stop loss ─────────────────────────────────────────────────────────
        if stop_price and stop_price > 0:
            stop_pct = round((vp_cur - stop_price) / vp_cur * 100, 1)
        else:
            stop_pct = 0
        stop_desc = (
            "若收盤跌破 <strong>" + stop_label + "</strong>，"
            "代表本波支撐結構<strong>完全失效</strong>，"
            "應<strong>果斷停損，不可抱單凹單</strong>。"
            "容忍虧損約 <span style='color:#f85149;font-weight:700;'>" + str(stop_pct) + "%</span>（由現價計）。"
        )

        stock_esc = _h2.escape(name)
        code_esc  = _h2.escape(code)

        retrace = round((vp_hi - vp_cur) / (vp_hi - vp_lo) * 100, 1) if (vp_hi - vp_lo) > 0 else 0

        vp_out.markdown(
            "<div class='vp-panel'>"
            "<div style='display:flex;align-items:center;gap:12px;margin-bottom:16px;'>"
            "<div style='width:38px;height:38px;background:linear-gradient(135deg,#0d2a1a,#0d1a2a);"
            "border:1px solid #3fb950;border-radius:9px;font-size:20px;"
            "display:flex;align-items:center;justify-content:center;flex-shrink:0;'>&#x1F4CA;</div>"
            "<div><div style='font-family:var(--mono);font-size:13px;font-weight:700;color:#e6edf3;'>"
            "量價共振與動態型態策略 · " + stock_esc + "（" + code_esc + "）"
            "</div>"
            "<div style='font-size:11px;color:#6e7681;margin-top:2px;'>"
            "波段：" + str(vp_lo) + " &#x2192; " + str(vp_hi) +
            " ｜ 現價：" + str(vp_cur) +
            " ｜ 已回撤：" + str(retrace) + "%"
            "</div></div></div>"

            "<div class='vp-section-hd'>【第一步】股票狀態歸類與警示</div>"
            + state_html +

            "<div class='vp-section-hd'>【第二步】精確數據與共振區對照表</div>"
            "<table class='vp-table'>"
            "<thead><tr>"
            "<th>指標 / 價位</th><th>數值</th><th>vs 現價</th>"
            "</tr></thead>"
            "<tbody>" + table_rows + "</tbody></table>"
            + res_section +

            "<div class='vp-section-hd'>【第三步】進場確認濾網（右側交易信號）</div>"
            + signals_html +

            "<div class='vp-stop-box'>"
            "<div class='vp-stop-title'>&#x26D4; 風控與停損防線</div>"
            "<div style='font-size:13px;color:#cdd9e5;line-height:1.8;'>" + stop_desc + "</div>"
            "</div>"

            "<div style='margin-top:14px;padding-top:12px;border-top:1px solid #21262d;"
            "font-size:10px;color:#6e7681;font-family:var(--mono);'>"
            "<span style='display:inline-block;width:6px;height:6px;border-radius:50%;"
            "background:#58a6ff;margin-right:6px;vertical-align:middle;'></span>"
            "本分析基於 Volume Profile × 均線共振 × 動態飆股濾網 · 僅供研究參考 · 投資人請自行判斷"
            "</div></div>",
            unsafe_allow_html=True,
        )

else:
    vp_out.markdown(
        "<div class='vp-panel'>"
        "<div class='vp-idle'>"
        "<div style='font-size:32px;margin-bottom:12px;'>&#x1F4CA;</div>"
        "<div style='font-size:15px;font-weight:600;color:#e6edf3;'>"
        "主力的護城河與飆股濾網已就位</div>"
        "<div style='margin-top:6px;color:#8b949e;'>"
        "數據已自動帶入：近3個月波段、POC / VAH / VAL、MA10 / MA20</div>"
        "<div style='margin-top:4px;color:#8b949e;'>"
        "確認數值後點擊「&#x26A1; 執行量價共振分析」，"
        "引擎將自動辨識飆股或溫和股並切換分析核心</div>"
        "<div style='display:inline-block;margin-top:10px;"
        "font-family:var(--mono);font-size:12px;color:#58a6ff;"
        "background:#161b22;border:1px solid #30363d;border-radius:6px;padding:5px 14px;'>"
        "飆股 → 爆量K低點 × MA10 ｜ 溫和股 → POC × Fib × MA20"
        "</div></div></div>",
        unsafe_allow_html=True,
    )

st.markdown("<br>", unsafe_allow_html=True)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("""
<div style="margin-top:40px;padding-top:16px;border-top:1px solid #30363d;
            text-align:center;font-size:10px;color:#6e7681;font-family:'JetBrains Mono',monospace;">
  台股量化儀表板 · 資料來源 yfinance · 僅供研究參考，不構成投資建議
</div>
""", unsafe_allow_html=True)