"""
Mon Trading — tableau de bord actions & ETF, avis multi-sources
Sources : Yahoo Finance (prix, fondamentaux, analystes, actualités, VIX/S&P 500),
          Finnhub (avis d'analystes, cours temps réel US) et Alpha Vantage (sentiment des actualités)
          — ces deux dernières sont optionnelles (clés gratuites).
Lancer : pip install -r requirements.txt  puis  streamlit run app_trading.py
Aide à l'analyse uniquement, pas un conseil en investissement.
"""
import os

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
import yfinance as yf
from plotly.subplots import make_subplots

st.set_page_config(page_title="Mon Trading", page_icon="📈", layout="centered")


def secret(name):
    try:
        return st.secrets[name]
    except Exception:
        return os.environ.get(name)


FINNHUB_KEY = secret("FINNHUB_KEY")
ALPHAV_KEY = secret("ALPHAVANTAGE_KEY")

UNIVERS = {
    "Actions US": {"AAPL": "Apple", "MSFT": "Microsoft", "NVDA": "Nvidia", "AMZN": "Amazon", "GOOGL": "Alphabet",
                   "META": "Meta", "TSLA": "Tesla", "JPM": "JPMorgan", "KO": "Coca-Cola", "V": "Visa"},
    "Actions FR": {"MC.PA": "LVMH", "OR.PA": "L’Oréal", "TTE.PA": "TotalEnergies", "SAN.PA": "Sanofi",
                   "AIR.PA": "Airbus", "BNP.PA": "BNP Paribas", "AI.PA": "Air Liquide",
                   "SU.PA": "Schneider Electric", "RMS.PA": "Hermès", "CS.PA": "AXA"},
    "ETF": {"SPY": "S&P 500 (SPDR)", "QQQ": "Nasdaq 100 (Invesco)", "VT": "Monde (Vanguard)",
            "VTI": "US Total Market", "IWDA.AS": "MSCI World (iShares)", "CW8.PA": "MSCI World (Amundi)",
            "GLD": "Or (SPDR)", "EEM": "Marchés émergents"},
}
NOMS = {t: n for cat in UNIVERS.values() for t, n in cat.items()}
POIDS = {"Technique": 0.35, "Fondamentaux": 0.20, "Analystes": 0.20, "Actualités": 0.15, "Marché": 0.10}
st.session_state.setdefault("sel", None)
st.session_state.setdefault("n", 0)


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
    return yf.Ticker(t).history(period="2y", auto_adjust=True)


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
        for it in yf.Ticker(t).news[:5]:
            c = it.get("content", it)
            url = (c.get("canonicalUrl") or {}).get("url") or c.get("link")
            if c.get("title") and url:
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
        raise ValueError("pas de données")  # non mis en cache : on réessaiera
    return {"avg": sum(v * w for v, w in zip(vals, ws)) / max(sum(ws), 1e-9), "n": len(vals)}


def alpha_news(t, key):
    try:
        return _alpha_news(t, key)
    except Exception:
        return None


# ---------- Analyse : piliers ----------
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
    if info.get("quoteType") == "ETF":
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


def signal(s):
    return "🟢 Achat" if s >= 65 else "🔴 Éviter" if s <= 35 else "🟡 Neutre"


def conseils(score, df, is_etf, fiab, pour, contre):
    last = df.iloc[-1]
    c, out = last["Close"], []
    if score >= 65:
        out.append("Les signaux sont plutôt favorables : une entrée est envisageable, idéalement en 2 ou 3 achats étalés plutôt qu’en une fois.")
    elif score <= 35:
        out.append("Les signaux sont défavorables : mieux vaut attendre une amélioration (prix qui repasse au-dessus de la SMA50, MACD positif).")
    else:
        out.append("Signaux mitigés : pas d’urgence, attendre une confirmation de tendance est plus prudent.")
    if pour and contre:
        out.append(f"Les sources ne sont pas d’accord ({pour} favorable(s), {contre} défavorable(s)) : réduisez la taille de la position ou attendez.")
    if fiab == "Faible":
        out.append("Peu de sources disponibles pour ce titre : l’avis est moins fiable. Ajoutez les clés Finnhub et Alpha Vantage pour l’enrichir.")
    if last["RSI"] > 70 or c > last["BBU"]:
        out.append(f"Le prix a beaucoup monté récemment : un repli vers la SMA50 (≈ {last['SMA50']:.2f}) offrirait un meilleur point d’entrée.")
    if pd.notna(last["ATR"]):
        stop = c - 2 * last["ATR"]
        out.append(f"Stop-loss indicatif : {stop:.2f} (2 × ATR, soit {stop / c - 1:+.1%}). Limitez le risque à 1–2 % de votre capital par position.")
    if is_etf:
        out.append("Pour un ETF large, investir régulièrement (par exemple chaque mois) réduit le risque de mal choisir le moment.")
    return out


# ---------- Vues ----------
def vue_detail(t):
    if st.button("← Retour au marché"):
        st.session_state.update(sel=None, n=st.session_state.n + 1)
        st.rerun()
    df = load_one(t)
    if len(df) < 60:
        st.error("Pas assez de données pour ce titre.")
        return
    info, df = load_info(t), indicators(df)
    c = df["Close"].iloc[-1]

    fh = finnhub_reco(t, FINNHUB_KEY) if FINNHUB_KEY else None
    fq = finnhub_quote(t, FINNHUB_KEY) if FINNHUB_KEY else None
    av = alpha_news(t, ALPHAV_KEY) if ALPHAV_KEY else None
    piliers = {
        "Technique": pillar_technique(df),
        "Fondamentaux": pillar_fonda(info),
        "Analystes": pillar_analystes(info, fh, c),
        "Actualités": pillar_news(av),
        "Marché": pillar_marche(load_market()),
    }
    score, fiab, pour, contre, n = synthese(piliers)

    st.subheader(info.get("longName") or NOMS.get(t, t))
    st.caption(f"{t} · dernier cours Yahoo du {df.index[-1]:%d/%m/%Y %H:%M} (différé jusqu’à ~15 min selon la place)")
    if fq:
        ecart = fq["c"] / c - 1
        st.caption(f"Cours temps réel Finnhub : {fq['c']:.2f} (écart avec Yahoo : {ecart:+.2%})"
                   + (" ⚠️ écart notable, vérifiez avant d’agir" if abs(ecart) > 0.01 else ""))
    a, b, d = st.columns(3)
    a.metric("Cours", f"{c:.2f}", f"{c / df['Close'].iloc[-2] - 1:+.2%}")
    b.metric("Avis global", f"{score}/100")
    d.metric("Fiabilité", fiab, f"{n}/5 piliers", delta_color="off")
    box = st.success if score >= 65 else st.error if score <= 35 else st.warning
    box("Moment plutôt favorable pour acheter" if score >= 65 else "Moment plutôt défavorable" if score <= 35
        else "Moment neutre : attendre une confirmation")

    st.markdown("**Conseils**")
    for x in conseils(score, df, info.get("quoteType") == "ETF", fiab, pour, contre):
        st.write("• " + x)

    st.markdown("**Avis par source**")
    rows = [{"Pilier": k, "Poids": f"{POIDS[k]:.0%}", "Score": (None if v[0] is None else round(v[0]))} for k, v in piliers.items()]
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True,
                 column_config={"Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%d")})
    manque = []
    if av is None:
        manque.append("Actualités : clé Alpha Vantage absente, ou pas de données pour ce titre (surtout les actions US)")
    if not fh and not info.get("recommendationMean"):
        manque.append("Analystes : pas d’avis disponible")
    if piliers["Fondamentaux"][0] is None:
        manque.append("Fondamentaux : non applicable (ETF) ou indisponible")
    if manque:
        st.caption("Non disponible : " + " · ".join(manque))
    with st.expander("Détail de chaque pilier"):
        for k, (s, why) in piliers.items():
            if s is not None:
                st.markdown(f"**{k}** — {round(s)}/100")
                for w in why:
                    st.write(w)

    p = df.tail(250)
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, row_heights=[0.55, 0.2, 0.25], vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(x=p.index, open=p["Open"], high=p["High"], low=p["Low"], close=p["Close"]), row=1, col=1)
    for col, color in [("SMA50", "orange"), ("SMA200", "royalblue")]:
        fig.add_trace(go.Scatter(x=p.index, y=p[col], line=dict(color=color, width=1), name=col), row=1, col=1)
    fig.add_trace(go.Scatter(x=p.index, y=p["RSI"], name="RSI"), row=2, col=1)
    fig.add_trace(go.Scatter(x=p.index, y=p["MACD"], name="MACD"), row=3, col=1)
    fig.add_trace(go.Scatter(x=p.index, y=p["SIG"], name="Signal"), row=3, col=1)
    fig.update_layout(height=600, showlegend=False, xaxis_rangeslider_visible=False, margin=dict(t=10, b=10))
    st.plotly_chart(fig, use_container_width=True)
    news = load_news(t)
    if news:
        st.markdown("**Actualités**")
        for title, url in news:
            st.markdown(f"- [{title}]({url})")
    if st.button("🔄 Actualiser les données"):
        st.cache_data.clear()
        st.rerun()


def liste(rows, key):
    df = pd.DataFrame(rows)
    ev = st.dataframe(df, hide_index=True, use_container_width=True, on_select="rerun", selection_mode="single-row",
                      key=f"{key}_{st.session_state.n}",
                      column_config={"Jour": st.column_config.NumberColumn("Jour", format="%+.2f%%"),
                                     "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%d")})
    if ev.selection.rows:
        st.session_state.sel = df.iloc[ev.selection.rows[0]]["Ticker"]
        st.rerun()


# ---------- Application ----------
st.title("📈 Mon Trading")
if st.session_state.sel:
    vue_detail(st.session_state.sel)
    st.stop()

st.caption("Touchez une ligne pour obtenir l’avis complet multi-sources. Le score de la liste est technique seulement. "
           "Aide à l’analyse, pas un conseil en investissement.")
tabs = st.tabs(list(UNIVERS) + ["🔍 Recherche"])
for tab, cat in zip(tabs, UNIVERS):
    with tab:
        tick = tuple(UNIVERS[cat])
        data, rows = load_many(tick), []
        for t in tick:
            d = data.get(t)
            if d is None or len(d) < 60:
                continue
            d = indicators(d)
            s, _ = pillar_technique(d)
            rows.append({"Titre": UNIVERS[cat][t], "Ticker": t, "Cours": round(d["Close"].iloc[-1], 2),
                         "Jour": (d["Close"].iloc[-1] / d["Close"].iloc[-2] - 1) * 100, "Score": round(s), "Signal": signal(s)})
        if rows:
            liste(rows, cat)
        else:
            st.info("Données indisponibles pour le moment (limite Yahoo). Réessayez dans quelques minutes.")
with tabs[-1]:
    q = st.text_input("Nom ou ticker de n’importe quelle action, ETF…", "")
    for sym, name, typ in (search_symbols(q) if q else []):
        if st.button(f"{sym} · {name} ({typ})", key=f"s_{sym}"):
            st.session_state.sel = sym
            st.rerun()
