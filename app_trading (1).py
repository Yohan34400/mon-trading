"""
Mon Trading — actions, ETF et cryptos avec un avis multi-sources
Sources : Yahoo Finance (cours, fondamentaux, analystes, actualités, VIX et S&P 500),
          Finnhub (avis d'analystes, cours temps réel US) et Alpha Vantage (sentiment des actualités),
          ces deux dernières sont optionnelles (clés gratuites à mettre dans les Secrets).
Lancer en local : pip install -r requirements.txt  puis  streamlit run app_trading.py
Aide à l'analyse uniquement, pas un conseil en investissement.
"""
import html
import math
import os

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
import yfinance as yf
from plotly.subplots import make_subplots

st.set_page_config(page_title="Mon Trading", page_icon="📈", layout="centered")

st.markdown(
    "<style>"
    ".block-container{padding-top:2.2rem;max-width:780px}"
    "footer{visibility:hidden}"
    ".card{border:1px solid rgba(128,128,128,.25);border-radius:16px;padding:14px 18px;background:rgba(128,128,128,.06);margin-bottom:12px}"
    ".hdr-name{font-size:1.4rem;font-weight:700;line-height:1.25}"
    ".hdr-sub{opacity:.65;font-size:.85rem;margin-top:2px}"
    ".hdr-price{font-size:2rem;font-weight:700;margin-top:8px}"
    ".hdr-var{font-size:1.05rem;font-weight:600;margin-left:8px}"
    ".up{color:#16a34a}.down{color:#dc2626}"
    ".badge{display:inline-block;padding:3px 12px;border-radius:999px;font-weight:700;font-size:.95rem}"
    ".b-buy{background:rgba(22,163,74,.16);color:#16a34a}"
    ".b-neu{background:rgba(217,119,6,.16);color:#d97706}"
    ".b-sell{background:rgba(220,38,38,.16);color:#dc2626}"
    ".verdict{font-size:1.05rem;font-weight:600;margin:10px 0 4px}"
    ".muted{opacity:.65;font-size:.85rem}"
    ".resume{font-size:.95rem;margin:4px 0 10px}"
    ".pil{margin:12px 0}.pil-h{display:flex;justify-content:space-between;font-size:.95rem}"
    ".pil small{opacity:.6;margin-left:4px}.pil.off{opacity:.5}"
    ".pil-bar{height:9px;border-radius:6px;background:rgba(128,128,128,.2);overflow:hidden;margin-top:5px}"
    ".pil-bar i{display:block;height:100%;border-radius:6px}"
    ".stButton button{width:100%;justify-content:flex-start;text-align:left;border-radius:12px;padding:.65rem 1rem}"
    ".stButton button p{text-align:left}"
    "</style>",
    unsafe_allow_html=True,
)


def secret(name):
    try:
        return st.secrets[name]
    except Exception:
        return os.environ.get(name)


FINNHUB_KEY = secret("FINNHUB_KEY")
ALPHAV_KEY = secret("ALPHAVANTAGE_KEY")

UNIVERS = {
    "Actions US": {
        "AAPL": "Apple", "MSFT": "Microsoft", "NVDA": "Nvidia", "AMZN": "Amazon", "GOOGL": "Alphabet (Google)",
        "META": "Meta", "TSLA": "Tesla", "AVGO": "Broadcom", "BRK-B": "Berkshire Hathaway", "JPM": "JPMorgan",
        "V": "Visa", "MA": "Mastercard", "UNH": "UnitedHealth", "JNJ": "Johnson & Johnson", "PG": "Procter & Gamble",
        "XOM": "ExxonMobil", "WMT": "Walmart", "COST": "Costco", "HD": "Home Depot", "KO": "Coca-Cola",
        "PEP": "PepsiCo", "MCD": "McDonald’s", "NFLX": "Netflix", "AMD": "AMD", "ORCL": "Oracle",
        "DIS": "Disney", "NKE": "Nike",
    },
    "Actions France": {
        "MC.PA": "LVMH", "OR.PA": "L’Oréal", "RMS.PA": "Hermès", "TTE.PA": "TotalEnergies", "SAN.PA": "Sanofi",
        "AIR.PA": "Airbus", "SU.PA": "Schneider Electric", "AI.PA": "Air Liquide", "SAF.PA": "Safran",
        "EL.PA": "EssilorLuxottica", "BNP.PA": "BNP Paribas", "CS.PA": "AXA", "DG.PA": "Vinci", "KER.PA": "Kering",
        "RI.PA": "Pernod Ricard", "BN.PA": "Danone", "SGO.PA": "Saint-Gobain", "ACA.PA": "Crédit Agricole",
        "GLE.PA": "Société Générale", "ENGI.PA": "Engie", "ORA.PA": "Orange", "CAP.PA": "Capgemini",
        "DSY.PA": "Dassault Systèmes", "HO.PA": "Thales", "LR.PA": "Legrand", "ML.PA": "Michelin",
        "PUB.PA": "Publicis", "RNO.PA": "Renault", "STLAP.PA": "Stellantis", "STMPA.PA": "STMicroelectronics",
        "VIE.PA": "Veolia", "CA.PA": "Carrefour", "AC.PA": "Accor", "EN.PA": "Bouygues", "BVI.PA": "Bureau Veritas",
        "URW.PA": "Unibail-Rodamco-Westfield", "ERF.PA": "Eurofins", "MT.AS": "ArcelorMittal",
    },
    "Actions Europe": {
        "ASML.AS": "ASML", "SAP.DE": "SAP", "NOVO-B.CO": "Novo Nordisk", "NESN.SW": "Nestlé", "ROG.SW": "Roche",
        "NOVN.SW": "Novartis", "SIE.DE": "Siemens", "ALV.DE": "Allianz", "DTE.DE": "Deutsche Telekom",
        "ADS.DE": "Adidas", "BMW.DE": "BMW", "SHEL.L": "Shell", "AZN.L": "AstraZeneca", "HSBA.L": "HSBC",
        "ULVR.L": "Unilever", "ITX.MC": "Inditex (Zara)", "SAN.MC": "Banco Santander", "IBE.MC": "Iberdrola",
        "ENEL.MI": "Enel", "RACE.MI": "Ferrari", "UCG.MI": "UniCredit", "INGA.AS": "ING", "ABI.BR": "AB InBev",
    },
    "ETF Monde & US": {
        "SPY": "S&P 500 (SPDR)", "VOO": "S&P 500 (Vanguard)", "QQQ": "Nasdaq 100 (Invesco)",
        "VTI": "Marché US total (Vanguard)", "VT": "Monde (Vanguard)", "IWDA.AS": "MSCI World (iShares)",
        "VWCE.DE": "FTSE All-World (Vanguard)", "EEM": "Marchés émergents (iShares)", "SCHD": "Dividendes US (Schwab)",
        "GLD": "Or (SPDR)", "TLT": "Obligations US 20 ans+", "VNQ": "Immobilier US (Vanguard)",
    },
    "ETF Paris": {
        "CW8.PA": "Amundi MSCI World", "EWLD.PA": "Amundi PEA MSCI World", "PE500.PA": "Amundi PEA S&P 500",
        "ESE.PA": "BNP Easy S&P 500", "PUST.PA": "Amundi PEA Nasdaq-100", "PAEEM.PA": "Amundi PEA Émergents",
        "C40.PA": "Amundi CAC 40", "C50.PA": "Amundi Euro Stoxx 50",
    },
    "Cryptos": {
        "BTC-USD": "Bitcoin", "ETH-USD": "Ethereum", "SOL-USD": "Solana", "XRP-USD": "XRP",
        "BNB-USD": "BNB", "ADA-USD": "Cardano", "DOGE-USD": "Dogecoin",
    },
}
NOMS = {t: n for cat in UNIVERS.values() for t, n in cat.items()}
POIDS = {"Technique": 0.35, "Fondamentaux": 0.20, "Analystes": 0.20, "Actualités": 0.15, "Marché": 0.10}
TYPES = {"EQUITY": "Action", "ETF": "ETF", "CRYPTOCURRENCY": "Crypto", "INDEX": "Indice", "MUTUALFUND": "Fonds"}
DEVISES = {"PA": "€", "AS": "€", "DE": "€", "MC": "€", "MI": "€", "BR": "€", "L": "GBp", "SW": "CHF", "CO": "DKK"}
PERIODES = {"1 mois": 30, "6 mois": 182, "1 an": 365, "2 ans": 730}

st.session_state.setdefault("sel", None)
st.session_state.setdefault("cmp", [])
st.session_state.setdefault("cmp_v", 0)


# ---------- Mise en forme ----------
def esc(x):
    return html.escape(str(x))


def md_safe(x):
    return str(x).replace("$", "\\$").replace("[", "(").replace("]", ")")


def devise(t, info=None):
    if info and info.get("currency"):
        c = info["currency"]
        return {"EUR": "€", "USD": "$"}.get(c, c)
    if t.endswith("-USD"):
        return "$"
    return DEVISES.get(t.rsplit(".", 1)[1], "") if "." in t else "$"


def fnum(x, d=2):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def fprix(x, t, info=None):
    return f"{fnum(x, 4 if abs(x) < 1 else 2)} {devise(t, info)}".strip()


def fpct(x, d=2):
    return "—" if x is None else f"{x * 100:+.{d}f} %".replace(".", ",").replace("-", "−")


def niveau(s):
    return "buy" if s >= 65 else "sell" if s <= 35 else "neu"


SIG = {"buy": ("🟢", "Achat", "b-buy"), "neu": ("🟡", "Neutre", "b-neu"), "sell": ("🔴", "Éviter", "b-sell")}


def signal(s):
    e, l, _ = SIG[niveau(s)]
    return f"{e} {l}"


def badge(s):
    _, l, c = SIG[niveau(s)]
    return f"<span class='badge {c}'>{l}</span>"


def plein(fn, *a, **k):
    """Affiche en pleine largeur, quelle que soit la version de Streamlit."""
    try:
        return fn(*a, width="stretch", **k)
    except Exception:
        return fn(*a, use_container_width=True, **k)


def choix(label, options, key, default):
    """Sélecteur en boutons, qui garde son choix quand on change de page."""
    mem = "_" + key
    st.session_state.setdefault(mem, default)
    cur = st.session_state[mem] if st.session_state[mem] in options else default
    if hasattr(st, "segmented_control"):
        v = st.segmented_control(label, options, default=cur, key=key, label_visibility="collapsed")
    else:
        v = st.radio(label, options, index=options.index(cur), key=key, horizontal=True, label_visibility="collapsed")
    v = v or cur
    st.session_state[mem] = v
    return v


def liste_choix(label, options, key):
    mem = "_" + key
    st.session_state.setdefault(mem, options[0])
    idx = options.index(st.session_state[mem]) if st.session_state[mem] in options else 0
    v = st.selectbox(label, options, index=idx, key=key)
    st.session_state[mem] = v
    return v


def ouvrir(t):
    st.session_state.sel = t
    st.rerun()


# ---------- Données : Yahoo Finance ----------
@st.cache_data(ttl=300)
def load_many(tickers):
    try:
        raw = yf.download(list(tickers), period="2y", auto_adjust=True, group_by="ticker", progress=False)
        return {t: raw[t].dropna(subset=["Close"]) for t in tickers if t in raw.columns.get_level_values(0)}
    except Exception:
        return {}


@st.cache_data(ttl=60)
def load_one(t):
    try:
        return yf.Ticker(t).history(period="2y", auto_adjust=True)
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=3600)
def load_info(t):
    try:
        return yf.Ticker(t).info or {}
    except Exception:
        return {}


@st.cache_data(ttl=600)
def load_news(t):
    try:
        out = []
        for it in yf.Ticker(t).news[:6]:
            c = it.get("content", it)
            url = (c.get("canonicalUrl") or {}).get("url") or c.get("link")
            if c.get("title") and url and str(url).startswith("http"):
                out.append((c["title"], url))
        return out
    except Exception:
        return []


@st.cache_data(ttl=3600)
def search_symbols(q):
    try:
        return [(r["symbol"], r.get("shortname") or r.get("longname") or "", r.get("quoteType", ""))
                for r in yf.Search(q, max_results=8).quotes if r.get("symbol")]
    except Exception:
        return []


@st.cache_data(ttl=600)
def load_market():
    """Contexte général : VIX et tendance du S&P 500."""
    try:
        raw = yf.download(["^VIX", "^GSPC"], period="2y", auto_adjust=True, group_by="ticker", progress=False)
        vix = float(raw["^VIX"]["Close"].dropna().iloc[-1])
        sp = raw["^GSPC"]["Close"].dropna()
        return {"vix": vix, "sp_above": bool(sp.iloc[-1] > sp.rolling(200).mean().iloc[-1])}
    except Exception:
        return None


# ---------- Données : Finnhub et Alpha Vantage (optionnelles) ----------
@st.cache_data(ttl=600)
def finnhub_reco(t, key):
    try:
        d = requests.get("https://finnhub.io/api/v1/stock/recommendation",
                         params={"symbol": t, "token": key}, timeout=8).json()
        return d[0] if isinstance(d, list) and d else None
    except Exception:
        return None


@st.cache_data(ttl=30)
def finnhub_quote(t, key):
    try:
        d = requests.get("https://finnhub.io/api/v1/quote", params={"symbol": t, "token": key}, timeout=8).json()
        return d if d.get("c") else None
    except Exception:
        return None


@st.cache_data(ttl=3600)
def _alpha_news(t, key):
    d = requests.get("https://www.alphavantage.co/query",
                     params={"function": "NEWS_SENTIMENT", "tickers": t, "limit": 50, "apikey": key}, timeout=12).json()
    vals, ws = [], []
    for art in d.get("feed", []):
        for ts in art.get("ticker_sentiment", []):
            if ts.get("ticker") == t:
                vals.append(float(ts["ticker_sentiment_score"]))
                ws.append(float(ts.get("relevance_score", 1)))
    if not vals:
        raise ValueError("pas de données")  # non mis en cache : on réessaiera plus tard
    return {"avg": sum(v * w for v, w in zip(vals, ws)) / max(sum(ws), 1e-9), "n": len(vals)}


def alpha_news(t, key):
    try:
        return _alpha_news(t, key)
    except Exception:
        return None


# ---------- Analyse ----------
def _clamp(x):
    return max(0, min(100, x))


def _e(s):
    return "🟢" if s >= 60 else "🔴" if s <= 40 else "⚪"


def _fin(items):
    score = _clamp(50 + sum(p for p, _ in items))
    return score, [f"{'🟢' if p > 0 else '🔴' if p < 0 else '⚪'} {t}" for p, t in items]


def indicators(df):
    df = df.copy()
    c = df["Close"]
    df["SMA50"], df["SMA200"] = c.rolling(50).mean(), c.rolling(200).mean()
    d = c.diff()
    g = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    l = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    df["RSI"] = 100 - 100 / (1 + g / l)
    df["MACD"] = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    df["SIG"] = df["MACD"].ewm(span=9, adjust=False).mean()
    m, s = c.rolling(20).mean(), c.rolling(20).std()
    df["BBU"], df["BBL"] = m + 2 * s, m - 2 * s
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - c.shift()).abs(), (df["Low"] - c.shift()).abs()], axis=1).max(axis=1)
    df["ATR"] = tr.rolling(14).mean()
    return df


def pillar_technique(df):
    last, items = df.iloc[-1], []
    if pd.notna(last["SMA200"]):
        if last["Close"] > last["SMA50"] > last["SMA200"]:
            items.append((15, "Tendance haussière (prix > SMA50 > SMA200)"))
        elif last["Close"] < last["SMA50"] < last["SMA200"]:
            items.append((-15, "Tendance baissière (prix < SMA50 < SMA200)"))
        else:
            items.append((0, "Tendance mixte"))
    r = last["RSI"]
    items.append((10 if r < 30 else -10 if r > 70 else 0, f"RSI {r:.0f} : " + ("survente" if r < 30 else "surachat" if r > 70 else "neutre")))
    items.append((10 if last["MACD"] > last["SIG"] else -10, "MACD " + ("positif" if last["MACD"] > last["SIG"] else "négatif")))
    if last["Close"] < last["BBL"]:
        items.append((5, "Prix sous la bande de Bollinger basse"))
    elif last["Close"] > last["BBU"]:
        items.append((-5, "Prix au-dessus de la bande de Bollinger haute"))
    return _fin(items)


def pillar_fonda(info):
    if info.get("quoteType") in ("ETF", "CRYPTOCURRENCY"):
        return None, []
    items = []
    pe, gr, mg = info.get("trailingPE"), info.get("revenueGrowth"), info.get("profitMargins")
    roe, debt = info.get("returnOnEquity"), info.get("debtToEquity")
    if pe:
        items.append((10 if pe < 25 else -10 if pe > 40 else 0, f"PER : {pe:.1f}"))
    if gr is not None:
        items.append((10 if gr > 0.05 else -10 if gr < 0 else 0, f"Croissance du CA : {gr:.1%}"))
    if mg is not None:
        items.append((10 if mg > 0.10 else -10 if mg < 0 else 0, f"Marge nette : {mg:.1%}"))
    if roe is not None:
        items.append((10 if roe > 0.15 else -10 if roe < 0 else 0, f"ROE : {roe:.1%}"))
    if debt is not None:
        items.append((-10 if debt > 150 else 0, f"Dette / capitaux propres : {debt:.0f} %"))
    return _fin(items) if items else (None, [])


def pillar_analystes(info, fh, price):
    subs, why = [], []
    m = info.get("recommendationMean")
    if m:
        s = (5 - m) / 4 * 100
        subs.append(s)
        why.append(f"{_e(s)} Yahoo : note moyenne des analystes {m:.1f}/5 (1 = achat fort)")
    tg = info.get("targetMeanPrice")
    if tg and price:
        up = tg / price - 1
        s = _clamp(50 + up * 250)
        subs.append(s)
        why.append(f"{_e(s)} Yahoo : objectif moyen {tg:.2f} ({up:+.1%})")
    if fh:
        sb, b, h, s_, ss = (fh.get(k, 0) for k in ("strongBuy", "buy", "hold", "sell", "strongSell"))
        tot = sb + b + h + s_ + ss
        if tot:
            s = (sb * 100 + b * 75 + h * 50 + s_ * 25) / tot
            subs.append(s)
            why.append(f"{_e(s)} Finnhub : {sb + b} avis d’achat, {h} neutres, {s_ + ss} de vente")
    return (sum(subs) / len(subs), why) if subs else (None, [])


def pillar_news(av):
    if not av:
        return None, []
    s = _clamp(50 + av["avg"] * 140)
    return s, [f"{_e(s)} Alpha Vantage : sentiment moyen de {av['n']} mentions récentes {av['avg']:+.2f} (échelle −1 à +1)"]


def pillar_marche(m):
    if not m:
        return None, []
    v = m["vix"]
    return _fin([
        (10 if v < 16 else -10 if v > 25 else 0, f"VIX {v:.1f} : " + ("marché calme" if v < 16 else "forte nervosité" if v > 25 else "volatilité normale")),
        (10 if m["sp_above"] else -10, "S&P 500 " + ("au-dessus de" if m["sp_above"] else "sous") + " sa moyenne à 200 jours"),
    ])


def synthese(piliers):
    dispo = {k: v[0] for k, v in piliers.items() if v[0] is not None}
    tot = sum(POIDS[k] for k in dispo)
    score = round(sum(POIDS[k] * s for k, s in dispo.items()) / tot)
    vals = list(dispo.values())
    spread = max(vals) - min(vals) if len(vals) > 1 else 0
    pour, contre = sum(v >= 60 for v in vals), sum(v <= 40 for v in vals)
    fiab = "Élevée" if len(vals) >= 4 and spread <= 30 else "Moyenne" if len(vals) >= 3 and spread <= 45 else "Faible"
    return score, fiab, pour, contre, len(vals)


def analyse(t, news=True):
    df = load_one(t)
    if df is None or len(df) < 60:
        return None
    info, df = load_info(t), indicators(df)
    c = float(df["Close"].iloc[-1])
    fh = finnhub_reco(t, FINNHUB_KEY) if FINNHUB_KEY else None
    av = alpha_news(t, ALPHAV_KEY) if (news and ALPHAV_KEY) else None
    piliers = {
        "Technique": pillar_technique(df),
        "Fondamentaux": pillar_fonda(info),
        "Analystes": pillar_analystes(info, fh, c),
        "Actualités": pillar_news(av),
        "Marché": pillar_marche(load_market()),
    }
    score, fiab, pour, contre, n = synthese(piliers)
    return {"df": df, "info": info, "c": c, "fh": fh, "av": av, "piliers": piliers,
            "score": score, "fiab": fiab, "pour": pour, "contre": contre, "n": n}


def conseils(score, df, qtype, fiab, pour, contre):
    last = df.iloc[-1]
    c, out = last["Close"], []
    if score >= 65:
        out.append("Les signaux sont plutôt favorables : une entrée est envisageable, idéalement en 2 ou 3 achats étalés plutôt qu’en une fois.")
    elif score <= 35:
        out.append("Les signaux sont défavorables : mieux vaut attendre une amélioration (prix qui repasse au-dessus de la moyenne 50 jours, MACD positif).")
    else:
        out.append("Signaux mitigés : pas d’urgence, attendre une confirmation de tendance est plus prudent.")
    if pour and contre:
        out.append(f"Les sources ne sont pas d’accord ({pour} favorable(s), {contre} défavorable(s)) : réduisez la taille de la position ou attendez.")
    if fiab == "Faible":
        out.append("Peu de sources disponibles pour ce titre : l’avis est moins fiable.")
    if last["RSI"] > 70 or c > last["BBU"]:
        out.append(f"Le prix a beaucoup monté récemment : un repli vers la moyenne 50 jours (≈ {fnum(last['SMA50'])}) offrirait un meilleur point d’entrée.")
    if pd.notna(last["ATR"]):
        stop = c - 2 * last["ATR"]
        out.append(f"Stop-loss indicatif : {fnum(stop)} (2 × ATR, soit {fpct(stop / c - 1, 1)}). Limitez le risque à 1 ou 2 % de votre capital par position.")
    if qtype == "ETF":
        out.append("Pour un ETF large, investir régulièrement (par exemple chaque mois) réduit le risque de mal choisir le moment.")
    if qtype == "CRYPTOCURRENCY":
        out.append("Les cryptomonnaies sont très volatiles : n’y placez qu’une petite part de votre épargne.")
    return out


@st.cache_data(ttl=300)
def resume(cat):
    """Lignes de la liste du marché (score technique uniquement, pour rester rapide)."""
    tick = tuple(UNIVERS[cat])
    data, rows, manquants = load_many(tick), [], []
    for t in tick:
        d = data.get(t)
        if d is None or len(d) < 60:
            manquants.append(NOMS[t])
            continue
        d = indicators(d)
        s, _ = pillar_technique(d)
        rows.append({"nom": NOMS[t], "t": t, "cours": float(d["Close"].iloc[-1]),
                     "jour": float(d["Close"].iloc[-1] / d["Close"].iloc[-2] - 1), "score": round(s)})
    return rows, manquants


def perf(s, days):
    ref = s[s.index >= s.index[-1] - pd.Timedelta(days=days)]
    return float(s.iloc[-1] / ref.iloc[0] - 1) if len(ref) > 1 else None


def volatilite(s, crypto):
    r = s.pct_change().dropna().tail(365 if crypto else 252)
    return float(r.std() * math.sqrt(365 if crypto else 252)) if len(r) > 20 else None


def baisse_max(s):
    s1 = s[s.index >= s.index[-1] - pd.Timedelta(days=365)]
    return float((s1 / s1.cummax() - 1).min()) if len(s1) > 1 else None


# ---------- Éléments visuels ----------
def jauge(score):
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=score, number={"suffix": "/100", "font": {"size": 30}},
        gauge={"axis": {"range": [0, 100], "tickvals": [0, 35, 65, 100]},
               "bar": {"color": "#2563eb", "thickness": 0.3},
               "steps": [{"range": [0, 35], "color": "rgba(220,38,38,0.35)"},
                         {"range": [35, 65], "color": "rgba(217,119,6,0.30)"},
                         {"range": [65, 100], "color": "rgba(22,163,74,0.35)"}]}))
    fig.update_layout(height=190, margin=dict(t=25, b=5, l=30, r=30))
    return fig


def barre(nom, poids, s):
    poids = f"{poids * 100:.0f} %"
    if s is None:
        return (f"<div class='pil off'><div class='pil-h'><span>{nom}<small>poids {poids}</small></span>"
                f"<span>non disponible</span></div><div class='pil-bar'></div></div>")
    col = "#16a34a" if s >= 60 else "#dc2626" if s <= 40 else "#d97706"
    return (f"<div class='pil'><div class='pil-h'><span>{nom}<small>poids {poids}</small></span><b>{round(s)}</b></div>"
            f"<div class='pil-bar'><i style='width:{round(s)}%;background:{col}'></i></div></div>")


def etiquette(r):
    var = fpct(r["jour"])
    col = "green" if r["jour"] > 0 else "red" if r["jour"] < 0 else "gray"
    e, _, _ = SIG[niveau(r["score"])]
    return f"**{md_safe(r['nom'])}** · {r['t']} — {md_safe(fprix(r['cours'], r['t']))} · :{col}[{var}] · {e} {r['score']}"


# ---------- Pages ----------
def vue_marche():
    cat = choix("Catégorie", list(UNIVERS), "cat", list(UNIVERS)[0])
    c1, c2 = st.columns(2)
    with c1:
        tri = liste_choix("Trier par", ["Meilleur score", "Plus forte hausse du jour", "Plus forte baisse du jour", "Nom"], "tri")
    with c2:
        filtre = liste_choix("Afficher", ["Tous", "🟢 Achat", "🟡 Neutre", "🔴 Éviter"], "filtre")
    with st.spinner("Chargement des cours…"):
        rows, manquants = resume(cat)
    if not rows:
        st.info("Données indisponibles pour le moment (limite de Yahoo). Réessayez dans quelques minutes.")
        return
    nb = {k: sum(niveau(r["score"]) == k for r in rows) for k in SIG}
    st.markdown(f"<div class='resume'>🟢 {nb['buy']} Achat · 🟡 {nb['neu']} Neutre · 🔴 {nb['sell']} Éviter</div>",
                unsafe_allow_html=True)
    cle = {"Meilleur score": (lambda r: -r["score"]), "Plus forte hausse du jour": (lambda r: -r["jour"]),
           "Plus forte baisse du jour": (lambda r: r["jour"]), "Nom": (lambda r: r["nom"].lower())}[tri]
    rows = sorted(rows, key=cle)
    if filtre != "Tous":
        rows = [r for r in rows if signal(r["score"]) == filtre]
    if not rows:
        st.info("Aucun titre avec ce signal en ce moment.")
    for r in rows:
        if st.button(etiquette(r), key=f"b_{r['t']}"):
            ouvrir(r["t"])
    st.caption("Le score de la liste est technique seulement. Touchez un titre pour l’avis complet multi-sources.")
    if cat == "ETF Paris":
        st.caption("Vérifiez l’éligibilité au PEA de chaque ETF auprès de votre courtier.")
    if manquants:
        st.caption("Indisponibles pour le moment : " + ", ".join(manquants))


def vue_detail(t):
    if st.button("← Retour", key="retour"):
        st.session_state.sel = None
        st.rerun()
    with st.spinner("Analyse en cours : récupération des données de toutes les sources…"):
        a = analyse(t)
    if a is None:
        st.error("Pas assez de données pour ce titre. Vérifiez le ticker ou réessayez plus tard.")
        return
    df, info, c, score = a["df"], a["info"], a["c"], a["score"]
    nom = info.get("longName") or info.get("shortName") or NOMS.get(t, t)
    var = float(c / df["Close"].iloc[-2] - 1)
    qtype = info.get("quoteType", "")
    sous_titre = " · ".join(x for x in [t, TYPES.get(qtype, qtype), f"dernier cours du {df.index[-1]:%d/%m/%Y}"] if x)
    st.markdown(
        f"<div class='card'><div class='hdr-name'>{esc(nom)}</div><div class='hdr-sub'>{esc(sous_titre)}</div>"
        f"<div class='hdr-price'>{esc(fprix(c, t, info))}<span class='hdr-var {'up' if var >= 0 else 'down'}'>{fpct(var)}</span></div></div>",
        unsafe_allow_html=True)

    fq = finnhub_quote(t, FINNHUB_KEY) if FINNHUB_KEY else None
    if fq:
        ecart = fq["c"] / c - 1
        st.caption(f"Cours temps réel Finnhub : {fnum(fq['c'])} (écart avec Yahoo : {fpct(ecart)})"
                   + (" ⚠️ écart notable, vérifiez avant d’agir" if abs(ecart) > 0.01 else ""))

    verdict = ("Moment plutôt favorable pour acheter" if score >= 65 else "Moment plutôt défavorable" if score <= 35
               else "Moment neutre : attendre une confirmation")
    g1, g2 = st.columns([1, 1])
    with g1:
        plein(st.plotly_chart, jauge(score), config={"displayModeBar": False})
    with g2:
        st.markdown(
            f"<div class='card'><div class='muted'>Avis global</div>{badge(score)}<div class='verdict'>{verdict}</div>"
            f"<div class='muted'>Fiabilité : {a['fiab']} ({a['n']}/5 sources)</div></div>",
            unsafe_allow_html=True)
        if st.button("⚖️ Ajouter à la comparaison", key="add_cmp"):
            if t not in st.session_state.cmp:
                st.session_state.cmp = (st.session_state.cmp + [t])[-4:]
                st.session_state.cmp_v += 1
            st.toast(f"{NOMS.get(t, t)} ajouté à la comparaison")

    tab_avis, tab_graph, tab_chiffres, tab_news = st.tabs(["💡 Avis", "📈 Graphique", "🔢 Chiffres clés", "📰 Actualités"])

    with tab_avis:
        st.markdown("##### Conseils")
        for x in conseils(score, df, qtype, a["fiab"], a["pour"], a["contre"]):
            st.markdown("- " + md_safe(x))
        st.markdown("##### Avis par source")
        st.markdown("".join(barre(k, POIDS[k], v[0]) for k, v in a["piliers"].items()), unsafe_allow_html=True)
        manque = []
        if a["av"] is None:
            manque.append("Actualités : clé Alpha Vantage absente ou pas de données pour ce titre")
        if not a["fh"] and not info.get("recommendationMean"):
            manque.append("Analystes : pas d’avis disponible")
        if a["piliers"]["Fondamentaux"][0] is None:
            manque.append("Fondamentaux : non applicable (ETF, crypto) ou indisponible")
        if manque:
            st.caption("Non disponible : " + " · ".join(manque))
        with st.expander("Voir le détail de chaque source"):
            for k, (s, why) in a["piliers"].items():
                if s is not None:
                    st.markdown(f"**{k}** : {round(s)}/100")
                    for w in why:
                        st.write(w)

    with tab_graph:
        per = choix("Période", list(PERIODES), "per", "1 an")
        p = df[df.index >= df.index[-1] - pd.Timedelta(days=PERIODES[per])]
        fig = make_subplots(rows=3, cols=1, shared_xaxes=True, row_heights=[0.6, 0.18, 0.22], vertical_spacing=0.03)
        fig.add_trace(go.Candlestick(x=p.index, open=p["Open"], high=p["High"], low=p["Low"], close=p["Close"], name="Cours"), row=1, col=1)
        for col, color, lab in [("SMA50", "#f59e0b", "Moyenne 50 j"), ("SMA200", "#2563eb", "Moyenne 200 j")]:
            fig.add_trace(go.Scatter(x=p.index, y=p[col], line=dict(color=color, width=1.4), name=lab), row=1, col=1)
        fig.add_trace(go.Scatter(x=p.index, y=p["RSI"], line=dict(color="#7c3aed", width=1.2), name="RSI"), row=2, col=1)
        for lv in (30, 70):
            fig.add_hline(y=lv, line_dash="dot", line_width=1, opacity=0.5, row=2, col=1)
        fig.add_trace(go.Scatter(x=p.index, y=p["MACD"], line=dict(width=1.2), name="MACD"), row=3, col=1)
        fig.add_trace(go.Scatter(x=p.index, y=p["SIG"], line=dict(width=1.2), name="Signal MACD"), row=3, col=1)
        fig.update_layout(height=560, showlegend=False, xaxis_rangeslider_visible=False, margin=dict(t=10, b=10, l=10, r=10))
        plein(st.plotly_chart, fig, config={"displayModeBar": False})
        st.caption("Orange : moyenne 50 jours · Bleu : moyenne 200 jours · RSI (milieu) au-dessus de 70 = surachat, "
                   "sous 30 = survente · MACD (bas) au-dessus de son signal = élan positif.")

    with tab_chiffres:
        an = df["Close"][df.index >= df.index[-1] - pd.Timedelta(days=365)]

        def _n(v, d=2):
            return None if v is None else fnum(v, d)

        def _p(v, d=1):
            return None if v is None else f"{v * 100:.{d}f} %".replace(".", ",")

        div_rate, exp = info.get("dividendRate"), info.get("annualReportExpenseRatio")
        data = [
            ("Secteur", info.get("sector")), ("Devise", info.get("currency")),
            ("Plus haut 1 an", _n(an.max())), ("Plus bas 1 an", _n(an.min())),
            ("Performance 1 an", fpct(perf(df["Close"], 365), 1)),
            ("Volatilité annuelle", _p(volatilite(df["Close"], qtype == "CRYPTOCURRENCY"))),
            ("PER", _n(info.get("trailingPE"), 1)), ("PER prévisionnel", _n(info.get("forwardPE"), 1)),
            ("Croissance du CA", _p(info.get("revenueGrowth"))), ("Marge nette", _p(info.get("profitMargins"))),
            ("ROE", _p(info.get("returnOnEquity"))), ("Dette / capitaux propres (%)", _n(info.get("debtToEquity"), 0)),
            ("Rendement du dividende", _p(div_rate / c) if div_rate else None),
            ("Bêta (volatilité vs marché)", _n(info.get("beta"))),
            ("Objectif moyen des analystes", _n(info.get("targetMeanPrice"))),
            ("Frais annuels (ETF)", _p(exp, 2) if exp else None),
        ]
        data = [(k, str(v)) for k, v in data if v not in (None, "", "—")]
        plein(st.dataframe, pd.DataFrame(data, columns=["Indicateur", "Valeur"]), hide_index=True)

    with tab_news:
        news = load_news(t)
        if news:
            for title, url in news:
                st.markdown(f"- [{md_safe(title)}]({url})")
        else:
            st.info("Pas d’actualité disponible pour ce titre.")

    if st.button("🔄 Actualiser les données", key="refresh"):
        st.cache_data.clear()
        st.rerun()


def vue_comparer():
    options = list(NOMS) + [t for t in st.session_state.cmp if t not in NOMS]
    sel = st.multiselect(
        "Titres à comparer (2 à 4)", options, default=[t for t in st.session_state.cmp if t in options],
        max_selections=4, format_func=lambda t: f"{NOMS.get(t, t)} ({t})",
        key=f"cmp_ms_{st.session_state.cmp_v}", placeholder="Touchez pour choisir des titres")
    st.session_state.cmp = sel
    with st.expander("Ajouter un titre absent de la liste"):
        q = st.text_input("Nom ou ticker", key="cmp_q", placeholder="ex : Air France, MSCI World, Solana")
        for sym, name, typ in (search_symbols(q) if q else [])[:6]:
            if st.button(f"➕ **{sym}** · {md_safe(name)}", key=f"cadd_{sym}"):
                if sym not in st.session_state.cmp and len(st.session_state.cmp) < 4:
                    st.session_state.cmp = st.session_state.cmp + [sym]
                    st.session_state.cmp_v += 1
                st.rerun()
    if len(sel) < 2:
        st.info("Choisissez au moins 2 titres pour les comparer. Astuce : depuis la fiche d’un titre, touchez « Ajouter à la comparaison ».")
        return

    per = choix("Période", list(PERIODES), "cper", "1 an")
    with st.spinner("Comparaison en cours…"):
        res = {t: analyse(t, news=False) for t in sel}
    res = {t: a for t, a in res.items() if a is not None}
    if len(res) < 2:
        st.error("Données insuffisantes pour comparer ces titres. Réessayez plus tard.")
        return

    fig = go.Figure()
    for t, a in res.items():
        s = a["df"]["Close"]
        s = s[s.index >= s.index[-1] - pd.Timedelta(days=PERIODES[per])]
        fig.add_trace(go.Scatter(x=s.index, y=s / s.iloc[0] * 100, name=NOMS.get(t, t), mode="lines"))
    fig.update_layout(height=380, hovermode="x unified", yaxis_title="Base 100",
                      legend=dict(orientation="h", y=-0.15), margin=dict(t=10, b=10, l=10, r=10))
    plein(st.plotly_chart, fig, config={"displayModeBar": False})
    st.caption("Base 100 : chaque titre part de 100 au début de la période, pour comparer leur évolution "
               "(sans conversion de devise).")

    lignes = {}
    for t, a in res.items():
        s, info, crypto = a["df"]["Close"], a["info"], a["info"].get("quoteType") == "CRYPTOCURRENCY"
        vol, dd, div = volatilite(s, crypto), baisse_max(s), info.get("dividendRate")
        lignes[NOMS.get(t, t)] = {
            "Avis global*": f"{a['score']}/100",
            "Signal": signal(a["score"]),
            "Cours": fprix(a["c"], t, info),
            "Perf. 1 mois": fpct(perf(s, 30), 1),
            "Perf. 6 mois": fpct(perf(s, 182), 1),
            "Perf. 1 an": fpct(perf(s, 365), 1),
            "Volatilité annuelle": "—" if vol is None else f"{vol * 100:.0f} %",
            "Baisse max sur 1 an": fpct(dd, 0),
            "RSI": f"{a['df']['RSI'].iloc[-1]:.0f}",
            "PER": fnum(info["trailingPE"], 1) if info.get("trailingPE") else "—",
            "Dividende": f"{div / a['c'] * 100:.1f} %".replace(".", ",") if div else "—",
        }
    plein(st.dataframe, pd.DataFrame(lignes))

    best = max(res, key=lambda t: res[t]["score"])
    vols = {t: volatilite(a["df"]["Close"], a["info"].get("quoteType") == "CRYPTOCURRENCY") for t, a in res.items()}
    vols = {t: v for t, v in vols.items() if v is not None}
    msg = f"Meilleur avis global : **{md_safe(NOMS.get(best, best))}** ({res[best]['score']}/100)."
    if vols:
        calme = min(vols, key=vols.get)
        msg += f" Le plus stable : **{md_safe(NOMS.get(calme, calme))}**."
    st.success(msg)
    st.caption("* Avis global sans le pilier Actualités, pour économiser le quota gratuit d’Alpha Vantage. "
               "Comparaison indicative, pas un conseil en investissement.")


def vue_recherche():
    q = st.text_input("Nom ou ticker de n’importe quelle action, ETF ou crypto", key="q",
                      placeholder="ex : Apple, LVMH, MSCI World, Bitcoin")
    res = search_symbols(q) if q else []
    for sym, name, typ in res:
        if st.button(f"**{sym}** · {md_safe(name)} · {TYPES.get(typ, typ)}", key=f"s_{sym}"):
            ouvrir(sym)
    if q and not res:
        st.info("Aucun résultat. Essayez un autre nom ou le ticker exact.")
    st.caption("Astuce : à la Bourse de Paris, les tickers finissent par .PA (ex : MC.PA pour LVMH).")


# ---------- Application ----------
st.title("📈 Mon Trading")
if st.session_state.sel:
    vue_detail(st.session_state.sel)
else:
    page = choix("Menu", ["📊 Marché", "⚖️ Comparer", "🔍 Recherche"], "page", "📊 Marché")
    if page == "📊 Marché":
        vue_marche()
    elif page == "⚖️ Comparer":
        vue_comparer()
    else:
        vue_recherche()
st.caption("Données Yahoo Finance, Finnhub et Alpha Vantage, parfois différées. Aide à l’analyse, pas un conseil en investissement.")
