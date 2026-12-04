"""
Mon Trading — actions, ETF, PEA, cryptos et matières premières, avis multi-sources (thème sombre)
Signal technique adapté à chaque titre (suivi de tendance ou achat sur repli), vérifié hors échantillon.
Favoris gardés dans un cookie du navigateur.
Sources : Yahoo Finance (cours, fondamentaux, analystes, actualités, indices),
          Finnhub (avis d'analystes, cours temps réel US) et Alpha Vantage (sentiment des actualités),
          ces deux dernières sont optionnelles (clés gratuites à mettre dans les Secrets).
Thème sombre : fichier .streamlit/config.toml à placer dans le dépôt.
Lancer en local : pip install -r requirements.txt  puis  streamlit run app_trading.py
Aide à l'analyse uniquement, pas un conseil en investissement.
"""
import base64
import html
import json
import math
import os
from datetime import datetime, timezone
from urllib.parse import quote, unquote
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf
from plotly.subplots import make_subplots

st.set_page_config(page_title="Mon Trading", page_icon="📈", layout="centered")

VERT, ROUGE, AMBRE, VIOLET, CYAN = "#22c55e", "#ef4444", "#f59e0b", "#8b5cf6", "#22d3ee"
PALETTE = ["#22d3ee", "#a78bfa", "#f472b6", "#facc15"]

st.markdown(
    "<style>"
    "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;700&family=Orbitron:wght@700;900&display=swap');"
    ".stApp{background:radial-gradient(1100px 520px at 0% -8%,rgba(139,92,246,.20),transparent 60%),"
    "radial-gradient(900px 480px at 105% 4%,rgba(34,211,238,.13),transparent 60%),#0b0f17;color:#e5e7eb}"
    "[data-testid='stHeader'],[data-testid='stToolbar'],[data-testid='stDecoration'],#MainMenu,.stAppDeployButton{display:none!important}"
    "[class*='viewerBadge'],[class*='profileContainer']{display:none!important}"
    ".stApp p,.stApp li,.stApp label,.stApp input,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp h5,.card,.banner,.bn-sub,.tb{font-family:'Inter',sans-serif}"
    ".block-container{padding-top:2rem;max-width:800px}"
    "footer{visibility:hidden}"
    ".banner{position:relative;overflow:hidden;border-radius:24px;padding:26px 22px 24px;margin:0 0 16px;"
    "background:linear-gradient(135deg,#1e1b4b 0%,#0f172a 48%,#082f49 100%);border:1px solid rgba(139,92,246,.5);"
    "box-shadow:inset 0 0 0 1px rgba(34,211,238,.08),0 18px 55px rgba(139,92,246,.28)}"
    ".banner:before{content:'';position:absolute;inset:0;background-size:26px 26px;"
    "background-image:linear-gradient(rgba(255,255,255,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.045) 1px,transparent 1px)}"
    ".banner:after{content:'';position:absolute;width:260px;height:260px;right:-70px;top:-110px;border-radius:50%;"
    "background:radial-gradient(circle,rgba(244,114,182,.35),transparent 70%)}"
    ".bn-chart{position:absolute;left:0;right:0;bottom:0;width:100%;height:50%;opacity:.55}"
    ".bn-content{position:relative;z-index:1}"
    ".bn-tag{display:inline-flex;align-items:center;gap:8px;font-size:.7rem;letter-spacing:.2em;font-weight:700;color:#67e8f9;"
    "padding:4px 10px;border-radius:999px;background:rgba(34,211,238,.1);border:1px solid rgba(34,211,238,.25)}"
    ".bn-dot{width:8px;height:8px;border-radius:50%;background:#4ade80;box-shadow:0 0 10px #4ade80;animation:pulse 1.8s ease-in-out infinite}"
    "@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}"
    ".bn-title{font-family:'Orbitron',sans-serif;font-weight:900;font-size:clamp(2.2rem,10vw,3.7rem);line-height:1.02;"
    "letter-spacing:.05em;margin:14px 0 8px;background:linear-gradient(90deg,#22d3ee,#a78bfa,#f472b6,#22d3ee);"
    "background-size:300% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;"
    "animation:shine 9s linear infinite;filter:drop-shadow(0 0 16px rgba(139,92,246,.55))}"
    "@keyframes shine{to{background-position:300% 0}}"
    ".bn-sub{color:#cbd5e1;font-size:.92rem;letter-spacing:.04em}"
    ".bn-sub b{color:#e5e7eb}"
    ".logo{width:52px;height:52px;border-radius:16px;display:flex;align-items:center;justify-content:center;font-size:28px;"
    "background:linear-gradient(135deg,#8b5cf6,#22d3ee);box-shadow:0 8px 28px rgba(139,92,246,.45)}"
    ".h-title{font-family:'Space Grotesk',sans-serif;font-size:2.1rem;font-weight:700;line-height:1.05;"
    "background:linear-gradient(90deg,#22d3ee,#a78bfa 55%,#f472b6);-webkit-background-clip:text;background-clip:text;color:transparent}"
    ".h-sub{opacity:.6;font-size:.9rem;margin-top:4px}"
    ".strip{display:flex;gap:8px;overflow-x:auto;padding:2px 0 14px;scrollbar-width:none}"
    ".strip::-webkit-scrollbar{display:none}"
    ".chip{flex:0 0 auto;display:flex;gap:8px;align-items:baseline;padding:8px 12px;border-radius:12px;"
    "background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);white-space:nowrap;font-size:.84rem}"
    ".chip .n{opacity:.6}.chip .v{font-weight:600}"
    ".card{border:1px solid rgba(255,255,255,.08);border-radius:18px;padding:16px 18px;margin-bottom:12px;"
    "background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.015));box-shadow:0 8px 30px rgba(0,0,0,.35)}"
    ".hdr{border-radius:20px;padding:18px 20px;margin-bottom:12px;border:1px solid rgba(139,92,246,.35);"
    "background:linear-gradient(135deg,rgba(139,92,246,.20),rgba(34,211,238,.07));box-shadow:0 10px 40px rgba(139,92,246,.18)}"
    ".hdr-top{display:flex;justify-content:space-between;align-items:flex-start;gap:10px}"
    ".hdr-name{font-family:'Space Grotesk',sans-serif;font-size:1.45rem;font-weight:700;line-height:1.2}"
    ".hdr-sub{opacity:.6;font-size:.84rem;margin-top:3px}"
    ".pea{display:inline-block;margin-top:8px;padding:3px 10px;border-radius:999px;font-size:.78rem;"
    "background:rgba(34,211,238,.12);color:#67e8f9;border:1px solid rgba(34,211,238,.3)}"
    ".hdr-price{font-family:'Space Grotesk',sans-serif;font-size:2.2rem;font-weight:700;margin-top:10px}"
    ".hdr-var{font-size:1.05rem;font-weight:600;margin-left:10px}"
    ".up{color:#4ade80}.down{color:#f87171}.flat{color:#94a3b8}"
    ".badge{display:inline-block;padding:4px 14px;border-radius:999px;font-weight:700;font-size:.92rem;white-space:nowrap}"
    ".b-buy{background:rgba(34,197,94,.15);color:#4ade80;box-shadow:0 0 14px rgba(34,197,94,.35)}"
    ".b-neu{background:rgba(245,158,11,.15);color:#fbbf24;box-shadow:0 0 14px rgba(245,158,11,.30)}"
    ".b-sell{background:rgba(239,68,68,.15);color:#f87171;box-shadow:0 0 14px rgba(239,68,68,.35)}"
    ".verdict{font-size:1.05rem;font-weight:600;margin:12px 0 6px}"
    ".muted{opacity:.6;font-size:.85rem}"
    ".resume{font-size:.92rem;margin:2px 0 10px;opacity:.85}"
    ".sec{font-family:'Space Grotesk',sans-serif;font-size:1.05rem;font-weight:700;margin:16px 0 8px;letter-spacing:.2px}"
    ".tips{margin:0;padding-left:18px}.tips li{margin:6px 0;line-height:1.45}"
    ".pil{margin:12px 0}.pil-h{display:flex;justify-content:space-between;font-size:.94rem}"
    ".pil small{opacity:.55;margin-left:6px}.pil.off{opacity:.45}"
    ".pil-bar{height:9px;border-radius:6px;background:rgba(255,255,255,.08);overflow:hidden;margin-top:6px}"
    ".pil-bar i{display:block;height:100%;border-radius:6px}"
    ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin-bottom:12px}"
    ".tile{border:1px solid rgba(255,255,255,.08);border-radius:14px;padding:12px 14px;background:rgba(255,255,255,.03)}"
    ".tile .l{opacity:.6;font-size:.8rem}.tile .v{font-family:'Space Grotesk',sans-serif;font-size:1.3rem;font-weight:700;margin-top:2px}"
    ".tile .h{opacity:.5;font-size:.75rem;margin-top:2px}"
    ".tb{width:100%;border-collapse:collapse;font-size:.9rem}"
    ".tb th{text-align:left;opacity:.55;font-weight:500;padding:6px 4px;border-bottom:1px solid rgba(255,255,255,.1)}"
    ".tb td{padding:8px 4px;border-bottom:1px solid rgba(255,255,255,.05)}"
    "div[data-testid='stButton'],.stButton{width:100%}"
    ".stButton button{width:100%;justify-content:flex-start;text-align:left;border-radius:14px;padding:.7rem 1rem;"
    "background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.08);transition:all .15s ease}"
    ".stButton button:hover{border-color:#8b5cf6;box-shadow:0 0 0 1px #8b5cf6,0 6px 22px rgba(139,92,246,.28);transform:translateY(-1px)}"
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
GITHUB_TOKEN = secret("GITHUB_TOKEN")
PARIS = ZoneInfo("Europe/Paris")

UNIVERS = {
    "Actions US": {
        "AAPL": "Apple", "MSFT": "Microsoft", "NVDA": "Nvidia", "AMZN": "Amazon", "GOOGL": "Alphabet (Google)",
        "META": "Meta", "TSLA": "Tesla", "AVGO": "Broadcom", "BRK-B": "Berkshire Hathaway", "JPM": "JPMorgan",
        "V": "Visa", "MA": "Mastercard", "UNH": "UnitedHealth", "JNJ": "Johnson & Johnson", "PG": "Procter & Gamble",
        "XOM": "ExxonMobil", "CVX": "Chevron", "WMT": "Walmart", "COST": "Costco", "HD": "Home Depot",
        "KO": "Coca-Cola", "PEP": "PepsiCo", "MCD": "McDonald’s", "SBUX": "Starbucks", "NFLX": "Netflix",
        "AMD": "AMD", "INTC": "Intel", "QCOM": "Qualcomm", "TSM": "TSMC", "ORCL": "Oracle", "CRM": "Salesforce",
        "ADBE": "Adobe", "CSCO": "Cisco", "IBM": "IBM", "PLTR": "Palantir", "UBER": "Uber", "PYPL": "PayPal",
        "COIN": "Coinbase", "LLY": "Eli Lilly", "ABBV": "AbbVie", "MRK": "Merck", "PFE": "Pfizer",
        "BAC": "Bank of America", "GS": "Goldman Sachs", "BA": "Boeing", "CAT": "Caterpillar", "GE": "GE Aerospace",
        "DIS": "Disney", "NKE": "Nike", "T": "AT&T",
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
    "France (moyennes)": {
        "AF.PA": "Air France-KLM", "ALO.PA": "Alstom", "AMUN.PA": "Amundi", "ADP.PA": "Aéroports de Paris",
        "AKE.PA": "Arkema", "BB.PA": "Bic", "BIM.PA": "bioMérieux", "BOL.PA": "Bolloré", "COFA.PA": "Coface",
        "COV.PA": "Covivio", "DIM.PA": "Sartorius Stedim", "EDEN.PA": "Edenred", "ELIS.PA": "Elis",
        "ERA.PA": "Eramet", "FGR.PA": "Eiffage", "FR.PA": "Valeo", "GET.PA": "Getlink", "GFC.PA": "Gecina",
        "GTT.PA": "GTT", "IPN.PA": "Ipsen", "ITP.PA": "Interparfums", "LI.PA": "Klépierre", "MF.PA": "Wendel",
        "NEX.PA": "Nexans", "NK.PA": "Imerys", "OVH.PA": "OVHcloud", "RCO.PA": "Rémy Cointreau", "RF.PA": "Eurazeo",
        "RXL.PA": "Rexel", "SCR.PA": "SCOR", "SK.PA": "SEB", "SOI.PA": "Soitec", "SOP.PA": "Sopra Steria",
        "SPIE.PA": "Spie", "SW.PA": "Sodexo", "TE.PA": "Technip Energies", "TEP.PA": "Teleperformance",
        "TFI.PA": "TF1", "UBI.PA": "Ubisoft", "VK.PA": "Vallourec", "VIV.PA": "Vivendi", "VRLA.PA": "Verallia",
        "WLN.PA": "Worldline",
    },
    "Actions Europe": {
        "ASML.AS": "ASML", "SAP.DE": "SAP", "NOVO-B.CO": "Novo Nordisk", "NESN.SW": "Nestlé", "ROG.SW": "Roche",
        "NOVN.SW": "Novartis", "SIE.DE": "Siemens", "ALV.DE": "Allianz", "DTE.DE": "Deutsche Telekom",
        "ADS.DE": "Adidas", "BMW.DE": "BMW", "SHEL.L": "Shell", "AZN.L": "AstraZeneca", "HSBA.L": "HSBC",
        "ULVR.L": "Unilever", "ITX.MC": "Inditex (Zara)", "SAN.MC": "Banco Santander", "IBE.MC": "Iberdrola",
        "ENEL.MI": "Enel", "RACE.MI": "Ferrari", "UCG.MI": "UniCredit", "INGA.AS": "ING", "ABI.BR": "AB InBev",
    },
    "PEA": {
        "CW8.PA": "ETF Amundi MSCI World", "EWLD.PA": "ETF Amundi MSCI World (distribuant)",
        "WPEA.PA": "ETF iShares MSCI World PEA", "DCAM.PA": "ETF Amundi PEA Monde", "GPEA.PA": "ETF Amundi PEA Global (ACWI)",
        "ESE.PA": "ETF BNP Easy S&P 500", "PSP5.PA": "ETF Amundi PEA S&P 500", "PUST.PA": "ETF Amundi PEA Nasdaq-100",
        "PAEEM.PA": "ETF Amundi PEA Émergents", "C40.PA": "ETF Amundi CAC 40", "C50.PA": "ETF Amundi Euro Stoxx 50",
        "MC.PA": "LVMH", "TTE.PA": "TotalEnergies", "AIR.PA": "Airbus", "SU.PA": "Schneider Electric",
        "SAF.PA": "Safran", "AI.PA": "Air Liquide", "OR.PA": "L’Oréal", "RMS.PA": "Hermès",
        "ASML.AS": "ASML", "SAP.DE": "SAP", "SIE.DE": "Siemens", "ALV.DE": "Allianz", "DTE.DE": "Deutsche Telekom",
        "NOVO-B.CO": "Novo Nordisk", "ITX.MC": "Inditex (Zara)", "IBE.MC": "Iberdrola", "SAN.MC": "Banco Santander",
        "ENEL.MI": "Enel", "RACE.MI": "Ferrari", "UCG.MI": "UniCredit", "INGA.AS": "ING", "ABI.BR": "AB InBev",
    },
    "ETF Monde & US": {
        "SPY": "S&P 500 (SPDR)", "VOO": "S&P 500 (Vanguard)", "IVV": "S&P 500 (iShares)", "QQQ": "Nasdaq 100 (Invesco)",
        "DIA": "Dow Jones (SPDR)", "IWM": "Petites capitalisations US (Russell 2000)", "VTI": "Marché US total (Vanguard)",
        "VT": "Monde (Vanguard)", "IWDA.AS": "MSCI World (iShares)", "VWCE.DE": "FTSE All-World (Vanguard)",
        "VEA": "Pays développés hors US (Vanguard)", "EEM": "Marchés émergents (iShares)", "VWO": "Marchés émergents (Vanguard)",
        "SCHD": "Dividendes US (Schwab)", "XLK": "Technologie US", "SMH": "Semi-conducteurs", "XLE": "Énergie US",
        "GLD": "Or (SPDR)", "SLV": "Argent (iShares)", "TLT": "Obligations US 20 ans+", "BND": "Obligations US (Vanguard)",
        "VNQ": "Immobilier US (Vanguard)", "IBIT": "Bitcoin (iShares)", "ARKK": "Innovation (ARK)",
    },
    "Cryptos": {
        "BTC-USD": "Bitcoin", "ETH-USD": "Ethereum", "SOL-USD": "Solana", "XRP-USD": "XRP", "BNB-USD": "BNB",
        "ADA-USD": "Cardano", "DOGE-USD": "Dogecoin", "AVAX-USD": "Avalanche", "DOT-USD": "Polkadot",
        "LINK-USD": "Chainlink", "LTC-USD": "Litecoin", "BCH-USD": "Bitcoin Cash", "XLM-USD": "Stellar",
        "TRX-USD": "Tron", "ATOM-USD": "Cosmos", "ETC-USD": "Ethereum Classic", "HBAR-USD": "Hedera",
        "NEAR-USD": "Near", "SHIB-USD": "Shiba Inu",
    },
    "Chine": {
        "BABA": "Alibaba", "PDD": "PDD (Temu)", "JD": "JD.com", "BIDU": "Baidu", "TCOM": "Trip.com",
        "NIO": "NIO", "LI": "Li Auto", "XPEV": "XPeng", "0700.HK": "Tencent", "1211.HK": "BYD",
        "1810.HK": "Xiaomi", "3690.HK": "Meituan", "2318.HK": "Ping An", "1398.HK": "ICBC",
        "0941.HK": "China Mobile", "300750.SZ": "CATL", "600519.SS": "Kweichow Moutai",
        "MCHI": "ETF Chine (iShares MSCI China)", "FXI": "ETF Chine grandes valeurs (iShares)",
        "KWEB": "ETF Internet chinois (KraneShares)", "ASHR": "ETF Chine continentale (Xtrackers)",
    },
    "Asie": {
        "7203.T": "Toyota", "6758.T": "Sony", "7974.T": "Nintendo", "9984.T": "SoftBank Group",
        "8306.T": "Mitsubishi UFJ", "6861.T": "Keyence", "005930.KS": "Samsung Electronics",
        "TSM": "TSMC (Taïwan)", "RELIANCE.NS": "Reliance Industries", "TCS.NS": "Tata Consultancy Services",
        "INFY": "Infosys", "HDB": "HDFC Bank", "IBN": "ICICI Bank",
        "EWJ": "ETF Japon (iShares)", "INDA": "ETF Inde (iShares)", "EWY": "ETF Corée du Sud (iShares)",
        "AAXJ": "ETF Asie hors Japon (iShares)",
    },
    "Devises": {
        "EURUSD=X": "Euro / Dollar US", "EURGBP=X": "Euro / Livre sterling", "EURCHF=X": "Euro / Franc suisse",
        "EURJPY=X": "Euro / Yen", "EURCNY=X": "Euro / Yuan", "EURCAD=X": "Euro / Dollar canadien",
        "EURAUD=X": "Euro / Dollar australien", "GBPUSD=X": "Livre / Dollar US", "USDJPY=X": "Dollar US / Yen",
        "USDCHF=X": "Dollar US / Franc suisse", "USDCNY=X": "Dollar US / Yuan", "AUDUSD=X": "Dollar australien / Dollar US",
        "USDCAD=X": "Dollar US / Dollar canadien", "DX-Y.NYB": "Indice du dollar (DXY)",
    },
    "Matières premières": {
        "GC=F": "Or", "SI=F": "Argent", "PL=F": "Platine", "HG=F": "Cuivre", "CL=F": "Pétrole WTI",
        "BZ=F": "Pétrole Brent", "NG=F": "Gaz naturel", "ZW=F": "Blé", "ZC=F": "Maïs", "KC=F": "Café",
        "CC=F": "Cacao", "SB=F": "Sucre",
    },
}
PEA_ETF = {"CW8.PA", "EWLD.PA", "WPEA.PA", "DCAM.PA", "GPEA.PA", "ESE.PA", "PSP5.PA", "PUST.PA", "PAEEM.PA", "C40.PA", "C50.PA"}
ETF_SET = set(UNIVERS["ETF Monde & US"]) | PEA_ETF | {"MCHI", "FXI", "KWEB", "ASHR", "EWJ", "INDA", "EWY", "AAXJ"}
ADR_REF = {"BABA": ("^HSI", "Hang Seng"), "PDD": ("^HSI", "Hang Seng"), "JD": ("^HSI", "Hang Seng"),
           "BIDU": ("^HSI", "Hang Seng"), "TCOM": ("^HSI", "Hang Seng"), "NIO": ("^HSI", "Hang Seng"),
           "LI": ("^HSI", "Hang Seng"), "XPEV": ("^HSI", "Hang Seng"),
           "INFY": ("^NSEI", "Nifty 50"), "HDB": ("^NSEI", "Nifty 50"), "IBN": ("^NSEI", "Nifty 50")}
ASIE_REF = {"HK": ("^HSI", "Hang Seng"), "SS": ("000300.SS", "CSI 300"), "SZ": ("000300.SS", "CSI 300"),
            "T": ("^N225", "Nikkei 225"), "KS": ("^KS11", "Kospi"), "NS": ("^NSEI", "Nifty 50")}
NOMS = {t: n for cat in UNIVERS.values() for t, n in cat.items()}
INDICES = {"^FCHI": "CAC 40", "^GSPC": "S&P 500", "^IXIC": "Nasdaq", "^STOXX50E": "Euro Stoxx 50",
           "^HSI": "Hang Seng", "^N225": "Nikkei", "BTC-USD": "Bitcoin", "EURUSD=X": "EUR/USD", "GC=F": "Or"}
POIDS = {"Technique": 0.35, "Fondamentaux": 0.20, "Analystes": 0.20, "Actualités": 0.15, "Marché": 0.10}
TYPES = {"EQUITY": "Action", "ETF": "ETF", "CRYPTOCURRENCY": "Crypto", "INDEX": "Indice", "MUTUALFUND": "Fonds",
         "FUTURE": "Matière première", "CURRENCY": "Devise"}
EEE = {"France", "Germany", "Netherlands", "Spain", "Italy", "Belgium", "Denmark", "Ireland", "Portugal", "Austria",
       "Finland", "Luxembourg", "Sweden", "Norway", "Iceland", "Liechtenstein", "Greece", "Poland", "Czech Republic",
       "Hungary", "Slovakia", "Slovenia", "Estonia", "Latvia", "Lithuania", "Croatia", "Romania", "Bulgaria",
       "Cyprus", "Malta"}
METHODES = {"tendance": "Suivi de tendance", "rebond": "Achat sur repli"}
FAV_COOKIE = "mt_fav"
PF_COOKIE = "mt_pf"
DEVISES = {"PA": "€", "AS": "€", "DE": "€", "MC": "€", "MI": "€", "BR": "€", "L": "GBp", "SW": "CHF", "CO": "DKK",
           "HK": "HKD", "SS": "CNY", "SZ": "CNY", "T": "JPY", "KS": "KRW", "NS": "INR"}
EUROPE_SUF = {"AS", "DE", "MC", "MI", "BR", "L", "SW", "CO"}
PERIODES = {"1 mois": 30, "6 mois": 182, "1 an": 365, "2 ans": 730, "5 ans": 1830}

st.session_state.setdefault("sel", None)
st.session_state.setdefault("cmp", [])
st.session_state.setdefault("cmp_v", 0)
st.session_state.setdefault("fav_dirty", False)
st.session_state.setdefault("pf_dirty", False)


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
    x = 0.0 if abs(x) < 0.5 * 10 ** -d else x
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def dec(x):
    ax = abs(x)
    return 8 if 0 < ax < 0.01 else 4 if ax < 1 else 2


def est_devise(t):
    return t.endswith("=X") or t == "DX-Y.NYB"


def fprix(x, t, info=None):
    if est_devise(t):
        return fnum(x, 4)
    return f"{fnum(x, dec(x))} {devise(t, info)}".strip()


def fpct(x, d=2):
    if x is not None and not pd.isna(x) and abs(x * 100) < 0.5 * 10 ** -d:
        return f"{0:.{d}f} %".replace(".", ",")
    return "—" if x is None or pd.isna(x) else f"{x * 100:+.{d}f} %".replace(".", ",").replace("-", "−")


def fpct0(x, d=1):
    return "—" if x is None or pd.isna(x) else f"{x * 100:.{d}f} %".replace(".", ",").replace("-", "−")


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


def bouton(label, key):
    return plein(st.button, label, key=key)


def ouvrir(t):
    st.session_state.sel = t
    st.rerun()


def style_fig(fig, h):
    fig.update_layout(height=h, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, sans-serif", color="#cbd5e1"), margin=dict(t=10, b=10, l=10, r=10))
    fig.update_xaxes(gridcolor="rgba(255,255,255,.06)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(255,255,255,.06)", zeroline=False)
    return fig


def section(titre):
    st.markdown(f"<div class='sec'>{titre}</div>", unsafe_allow_html=True)


# ---------- Données : Yahoo Finance ----------
@st.cache_data(ttl=300)
def load_many(tickers):
    try:
        raw = yf.download(list(tickers), period="5y", auto_adjust=True, group_by="ticker", progress=False)
        return {t: raw[t].dropna(subset=["Close"]) for t in tickers if t in raw.columns.get_level_values(0)}
    except Exception:
        return {}


@st.cache_data(ttl=120)
def load_one(t):
    try:
        return yf.Ticker(t).history(period="5y", auto_adjust=True)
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


def indice_ref(t, qtype=""):
    """Indice de comparaison pour la force relative et le bêta."""
    if qtype in ("ETF", "CURRENCY", "FUTURE", "INDEX") or t.startswith("^") or "=" in t or t == "DX-Y.NYB":
        return None, None
    if t.endswith("-USD"):
        return (None, None) if t == "BTC-USD" else ("BTC-USD", "Bitcoin")
    if t in ADR_REF:
        return ADR_REF[t]
    suf = t.rsplit(".", 1)[1] if "." in t else ""
    if suf == "PA":
        return "^FCHI", "CAC 40"
    if suf in ASIE_REF:
        return ASIE_REF[suf]
    if suf in EUROPE_SUF:
        return "^STOXX50E", "Euro Stoxx 50"
    if suf:
        return None, None
    return "^GSPC", "S&P 500"


def statut_pea(t, info):
    if t in PEA_ETF:
        return "Éligible au PEA (à vérifier auprès de votre courtier)"
    if info.get("quoteType") == "EQUITY" and info.get("country") in EEE:
        return "Probablement éligible au PEA (société européenne, à vérifier)"
    return None


def bench_close(code):
    if not code:
        return None
    d = load_one(code)
    return d["Close"] if d is not None and len(d) > 130 else None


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


# ---------- Indicateurs ----------
def _clamp(x):
    return max(0, min(100, x))


def _e(s):
    return "🟢" if s >= 60 else "🔴" if s <= 40 else "⚪"


def _fin(items):
    score = _clamp(50 + sum(p for p, _ in items))
    return score, [f"{'🟢' if p > 0 else '🔴' if p < 0 else '⚪'} {t}" for p, t in items]


def _par_date(s):
    idx = s.index
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    return pd.Series(s.values, index=idx.normalize())


def indicators(df):
    df = df.copy()
    c, hi, lo = df["Close"], df["High"], df["Low"]
    df["SMA50"], df["SMA200"] = c.rolling(50).mean(), c.rolling(200).mean()
    d = c.diff()
    g = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    l = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    df["RSI"] = 100 - 100 / (1 + g / l)
    df["MACD"] = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    df["SIG"] = df["MACD"].ewm(span=9, adjust=False).mean()
    m, s = c.rolling(20).mean(), c.rolling(20).std()
    df["M20"], df["SD20"] = m, s
    df["BBU"], df["BBL"] = m + 2 * s, m - 2 * s
    tr = pd.concat([hi - lo, (hi - c.shift()).abs(), (lo - c.shift()).abs()], axis=1).max(axis=1)
    df["ATR"] = tr.rolling(14).mean()
    # ADX : force de la tendance
    up, dn = hi.diff(), -lo.diff()
    pdm = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=df.index)
    mdm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=df.index)
    atr_w = tr.ewm(alpha=1 / 14, adjust=False).mean().replace(0, np.nan)
    df["PDI"] = 100 * pdm.ewm(alpha=1 / 14, adjust=False).mean() / atr_w
    df["MDI"] = 100 * mdm.ewm(alpha=1 / 14, adjust=False).mean() / atr_w
    dx = 100 * (df["PDI"] - df["MDI"]).abs() / (df["PDI"] + df["MDI"]).replace(0, np.nan)
    df["ADX"] = dx.ewm(alpha=1 / 14, adjust=False).mean()
    # Volumes : moyenne 5 jours / moyenne 50 jours
    if "Volume" in df:
        v50 = df["Volume"].rolling(50).mean().replace(0, np.nan)
        df["VR"] = df["Volume"].rolling(5).mean() / v50
    else:
        df["VR"] = np.nan
    return df


def tech_series(df, bench=None, crypto=False):
    """Points de chaque critère technique, jour par jour (sert au score et à l'historique du signal)."""
    c = df["Close"]
    an, six, mois = (365, 182, 30) if crypto else (252, 126, 21)
    p = pd.DataFrame(index=df.index)
    up = (c > df["SMA50"]) & (df["SMA50"] > df["SMA200"])
    dn = (c < df["SMA50"]) & (df["SMA50"] < df["SMA200"])
    p["tendance"] = np.where(df["SMA200"].isna(), 0, np.where(up, 15, np.where(dn, -15, 0)))
    p["rsi"] = np.where(df["RSI"] < 30, 10, np.where(df["RSI"] > 70, -10, 0))
    p["macd"] = np.where(df["MACD"] > df["SIG"], 10, -10)
    p["boll"] = np.where(c < df["BBL"], 5, np.where(c > df["BBU"], -5, 0))
    fort = df["ADX"] > 25
    p["adx"] = np.where(fort & (df["PDI"] > df["MDI"]), 5, np.where(fort & (df["MDI"] > df["PDI"]), -5, 0))
    ch5 = c.pct_change(5)
    p["volume"] = np.where((df["VR"] > 1.2) & (ch5 > 0), 5, np.where((df["VR"] > 1.2) & (ch5 < 0), -5, 0))
    mom = c.shift(mois) / c.shift(an) - 1
    p["momentum"] = np.where(mom > 0.10, 5, np.where(mom < -0.10, -5, 0))
    rel = pd.Series(np.nan, index=df.index)
    if bench is not None:
        cs, bs = _par_date(c), _par_date(bench).groupby(level=0).last().sort_index()
        b = bs.reindex(cs.index, method="ffill")
        rel = pd.Series(((cs / cs.shift(six)) / (b / b.shift(six)) - 1).values, index=df.index)
    p["relatif"] = np.where(rel > 0.05, 5, np.where(rel < -0.05, -5, 0))
    score = (50 + p.sum(axis=1)).clip(0, 100)
    extra = {"mom": mom, "rel": rel}
    return p, score, extra


def rebond_series(df):
    """Méthode « achat sur repli » : acheter quand le prix s'est trop éloigné vers le bas, vendre quand il a trop monté."""
    c = df["Close"]
    p = pd.DataFrame(index=df.index)
    p["rsi"] = np.where(df["RSI"] < 35, 15, np.where(df["RSI"] > 65, -15, 0))
    p["boll"] = np.where(c < df["BBL"], 10, np.where(c > df["BBU"], -10, 0))
    z = (c - df["M20"]) / df["SD20"].replace(0, np.nan)
    p["ecart"] = np.where(z < -1, 10, np.where(z > 1, -10, 0))
    p["fond"] = np.where(df["SMA200"].isna(), 0, np.where(c > df["SMA200"], 5, -5))
    ch5 = c.pct_change(5)
    p["repli"] = np.where(ch5 < -0.03, 5, np.where(ch5 > 0.03, -5, 0))
    return p, (50 + p.sum(axis=1)).clip(0, 100), z, ch5


def choisir_methode(df, s_tend, s_reb, crypto):
    """Choisit la méthode qui a le mieux marché sur la 1re moitié de l'historique, puis la vérifie sur la 2e moitié."""
    h = 30 if crypto else 21
    c = df["Close"]
    fwd = c.shift(-h) / c - 1
    base = pd.DataFrame({"tendance": s_tend, "rebond": s_reb, "f": fwd})[df["SMA200"].notna()].dropna()
    if len(base) < 120:
        return {"mode": "tendance", "statut": "court", "edges": {}, "h": h}
    half = len(base) // 2
    app, verif = base.iloc[:half], base.iloc[half + h:]

    def avantage(g, col):
        b = g[g[col] >= 65]
        return float(b["f"].mean() - g["f"].mean()) if len(b) >= 15 else None

    edges = {m: (avantage(app, m), avantage(verif, m)) for m in METHODES}
    cand = {m: e[0] for m, e in edges.items() if e[0] is not None}
    if not cand:
        return {"mode": "tendance", "statut": "indéterminé", "edges": edges, "h": h}
    mode = max(cand, key=cand.get)
    if cand[mode] <= 0:
        statut = "aucune"
    elif edges[mode][1] is not None and edges[mode][1] > 0:
        statut = "confirmée"
    else:
        statut = "non confirmée"
    return {"mode": mode, "statut": statut, "edges": edges, "h": h}


def technique_scores(df, bench=None, crypto=False):
    """Score technique adapté au titre : méthode choisie, atténuée si elle ne s'est pas confirmée."""
    p_t, s_t, ex = tech_series(df, bench, crypto)
    p_r, s_r, z, ch5 = rebond_series(df)
    ch = choisir_methode(df, s_t, s_r, crypto)
    brut = s_t if ch["mode"] == "tendance" else s_r
    eff = 50 + (brut - 50) * 0.5 if ch["statut"] in ("non confirmée", "aucune") else brut
    return {"eff": eff, "brut": brut, "ch": ch, "p_t": p_t, "ex": ex, "p_r": p_r, "z": z, "ch5": ch5}


def _lig(pp, t):
    return f"{'🟢' if pp > 0 else '🔴' if pp < 0 else '⚪'} {t}"


def pillar_technique(df, bench=None, bench_nom=None, crypto=False):
    ts = technique_scores(df, bench, crypto)
    ch, last = ts["ch"], df.iloc[-1]
    items = []
    if ch["mode"] == "tendance":
        pt, ex = ts["p_t"].iloc[-1], ts["ex"]
        if pd.isna(last["SMA200"]):
            items.append((0, "Historique trop court pour juger la tendance de fond"))
        else:
            items.append((pt["tendance"], {15: "Tendance haussière (prix > moyenne 50 j > moyenne 200 j)",
                                           -15: "Tendance baissière (prix < moyenne 50 j < moyenne 200 j)"}.get(pt["tendance"], "Tendance mixte")))
        r = last["RSI"]
        items.append((pt["rsi"], f"RSI {r:.0f} : " + ("survente" if r < 30 else "surachat" if r > 70 else "neutre")))
        items.append((pt["macd"], "MACD " + ("positif (élan haussier)" if pt["macd"] > 0 else "négatif (élan baissier)")))
        if pt["boll"]:
            items.append((pt["boll"], "Prix sous la bande de Bollinger basse" if pt["boll"] > 0 else "Prix au-dessus de la bande de Bollinger haute"))
        if pd.notna(last["ADX"]):
            force = "forte" if last["ADX"] > 25 else "faible"
            sens = (" et haussière" if last["PDI"] > last["MDI"] else " et baissière") if last["ADX"] > 25 else ""
            items.append((pt["adx"], f"Force de tendance (ADX {last['ADX']:.0f}) : {force}{sens}"))
        if pd.notna(last["VR"]):
            items.append((pt["volume"], {5: "Hausse récente confirmée par des volumes élevés",
                                         -5: "Baisse récente accompagnée de volumes élevés"}.get(pt["volume"], f"Volumes normaux (×{fnum(last['VR'], 1)} la moyenne)")))
        m = ex["mom"].iloc[-1]
        if pd.notna(m):
            items.append((pt["momentum"], f"Élan sur 12 mois : {fpct(m, 1)}"))
        rl = ex["rel"].iloc[-1]
        if pd.notna(rl) and bench_nom:
            items.append((pt["relatif"], f"{'Fait mieux' if rl >= 0 else 'Fait moins bien'} que le {bench_nom} sur 6 mois ({fpct(rl, 1)})"))
    else:
        pt, z, ch5 = ts["p_r"].iloc[-1], ts["z"].iloc[-1], ts["ch5"].iloc[-1]
        r = last["RSI"]
        items.append((pt["rsi"], f"RSI {r:.0f} : " + ("survente, rebond possible" if r < 35 else "surachat, repli possible" if r > 65 else "neutre")))
        if pt["boll"]:
            items.append((pt["boll"], "Prix sous la bande de Bollinger basse" if pt["boll"] > 0 else "Prix au-dessus de la bande de Bollinger haute"))
        if pd.notna(z):
            items.append((pt["ecart"], "Prix nettement sous sa moyenne 20 jours" if z < -1 else
                          "Prix nettement au-dessus de sa moyenne 20 jours" if z > 1 else "Prix proche de sa moyenne 20 jours"))
        if pd.notna(last["SMA200"]):
            items.append((pt["fond"], "Au-dessus de sa moyenne 200 jours (tendance de fond saine)" if pt["fond"] > 0
                          else "Sous sa moyenne 200 jours (tendance de fond fragile)"))
        if pt["repli"]:
            items.append((pt["repli"], f"{'Repli' if ch5 < 0 else 'Hausse'} de {fpct0(abs(ch5), 1)} sur 5 jours"))
    entete = {"confirmée": f"🧭 Méthode : {METHODES[ch['mode']].lower()}, la plus efficace sur ce titre et confirmée sur la période de vérification",
              "non confirmée": f"🧭 Méthode : {METHODES[ch['mode']].lower()}, mais non confirmée sur la période de vérification (signal atténué)",
              "aucune": "🧭 Aucune méthode n’a battu la moyenne sur ce titre (signal atténué)",
              "indéterminé": "🧭 Méthode : suivi de tendance (pas assez de signaux passés pour comparer)",
              "court": "🧭 Méthode : suivi de tendance (historique trop court pour comparer)"}[ch["statut"]]
    why = [entete] + [_lig(pp, t) for pp, t in items]
    return float(ts["eff"].iloc[-1]), why, ts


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


# ---------- Statistiques ----------
def historique_signal(df, score, crypto):
    """Ce qui s'est passé dans le mois qui suit chaque signal technique, sur ce titre."""
    h = 30 if crypto else 21
    fwd = df["Close"].shift(-h) / df["Close"] - 1
    d = pd.DataFrame({"s": score, "f": fwd})[df["SMA200"].notna()].dropna()
    if len(d) < 60:
        return None

    def st_(g):
        return (len(g), float(g["f"].mean()), float((g["f"] > 0).mean())) if len(g) else (0, None, None)

    res = {"h": h, "tous": st_(d), "buy": st_(d[d["s"] >= 65]),
           "neu": st_(d[(d["s"] > 35) & (d["s"] < 65)]), "sell": st_(d[d["s"] <= 35])}
    nb, mb, pb = res["buy"]
    _, mt, pt = res["tous"]
    ns, ms, _ = res["sell"]
    if nb >= 20:
        res["achat_utile"] = bool(mb > mt and pb >= pt)
    if ns >= 20:
        res["eviter_utile"] = bool(ms < mt)
    return res


def phrase_historique(hs, sc, methode="tendance"):
    if not hs:
        return None
    n = niveau(sc)
    if n == "buy" and "achat_utile" in hs:
        _, mb, pb = hs["buy"]
        if hs["achat_utile"]:
            return (f"Le signal technique actuel est « Achat ». Sur ce titre, ce signal a été suivi d’une hausse dans "
                    f"{fpct0(pb, 0)} des cas par le passé (moyenne {fpct(mb, 1)} à 1 mois) : il a plutôt bien fonctionné.")
        return "Le signal technique actuel est « Achat », mais sur ce titre ce signal n’a pas fait mieux que la moyenne par le passé : ne vous y fiez pas seul."
    if n == "sell" and "eviter_utile" in hs:
        if hs["eviter_utile"]:
            return "Le signal technique actuel est « Éviter ». Sur ce titre, ce signal a bien repéré les mois plus faibles par le passé."
        return "Le signal technique actuel est « Éviter », mais sur ce titre ce signal n’a pas été fiable par le passé : la baisse n’a pas toujours suivi."
    return None


def stats_risque(df, crypto, bench=None):
    c = df["Close"]
    r = c.pct_change().dropna()
    ann = 365 if crypto else 252
    h = 30 if crypto else 21
    if len(r) < 60:
        return None
    ans = max((c.index[-1] - c.index[0]).days / 365.25, 1e-9)
    vol = float(r.std() * math.sqrt(ann))
    neg = r[r < 0].std()
    out = {
        "cagr": float((c.iloc[-1] / c.iloc[0]) ** (1 / ans) - 1), "ans": ans, "vol": vol,
        "sharpe": float(r.mean() * ann / vol) if vol else None,
        "sortino": float(r.mean() * ann / (neg * math.sqrt(ann))) if neg and neg > 0 else None,
        "mdd": float((c / c.cummax() - 1).min()), "var95": float(r.quantile(0.05)),
        "hausse": float((r > 0).mean()), "beta": None, "corr": None,
    }
    fh = c.pct_change(h).dropna()
    if len(fh) > 60:
        out["q10"], out["q90"] = float(fh.quantile(0.10)), float(fh.quantile(0.90))
    if bench is not None:
        a = _par_date(r)
        b = _par_date(bench).groupby(level=0).last().pct_change()
        j = pd.concat([a, b], axis=1, join="inner").dropna()
        if len(j) > 60 and j.iloc[:, 1].var() > 0:
            out["beta"] = float(j.cov().iloc[0, 1] / j.iloc[:, 1].var())
            out["corr"] = float(j.corr().iloc[0, 1])
    return out


def prochains_resultats(info):
    ts = info.get("earningsTimestamp") or info.get("earningsTimestampStart")
    try:
        d = datetime.fromtimestamp(int(ts), tz=timezone.utc)
    except Exception:
        return None
    jours = (d - datetime.now(timezone.utc)).days
    return d if 0 <= jours <= 21 else None


# ---------- Analyse complète ----------
def analyse(t, news=True):
    df = load_one(t)
    if df is None or len(df) < 60:
        return None
    info, df = load_info(t), indicators(df)
    qtype = info.get("quoteType", "")
    crypto = qtype == "CRYPTOCURRENCY" or t.endswith("-USD")
    code, bnom = indice_ref(t, qtype)
    bench = bench_close(code)
    c = float(df["Close"].iloc[-1])
    fh = finnhub_reco(t, FINNHUB_KEY) if FINNHUB_KEY else None
    av = alpha_news(t, ALPHAV_KEY) if (news and ALPHAV_KEY) else None
    s_tech, why_tech, ts = pillar_technique(df, bench, bnom if bench is not None else None, crypto)
    piliers = {
        "Technique": (s_tech, why_tech),
        "Fondamentaux": pillar_fonda(info),
        "Analystes": pillar_analystes(info, fh, c),
        "Actualités": pillar_news(av),
        "Marché": pillar_marche(load_market()),
    }
    score, fiab, pour, contre, n = synthese(piliers)
    return {"t": t, "df": df, "info": info, "c": c, "fh": fh, "av": av, "piliers": piliers, "qtype": qtype, "crypto": crypto,
            "score": score, "fiab": fiab, "pour": pour, "contre": contre, "n": n, "bnom": bnom if bench is not None else None,
            "tech": ts, "hist": historique_signal(df, ts["brut"], crypto), "risque": stats_risque(df, crypto, bench)}


def conseils(a):
    df, score, qtype = a["df"], a["score"], a["qtype"]
    last = df.iloc[-1]
    c, out = last["Close"], []
    if score >= 65:
        out.append("Les signaux sont plutôt favorables : une entrée est envisageable, idéalement en 2 ou 3 achats étalés plutôt qu’en une fois.")
    elif score <= 35:
        out.append("Les signaux sont défavorables : mieux vaut attendre une amélioration (prix qui repasse au-dessus de la moyenne 50 jours, MACD positif).")
    else:
        out.append("Signaux mitigés : pas d’urgence, attendre une confirmation de tendance est plus prudent.")
    ch = a["tech"]["ch"]
    out.append({
        "confirmée": ("Sur ce titre, suivre la tendance a mieux marché par le passé, et cela s’est confirmé sur la période de vérification : "
                      "le signal technique utilise cette méthode." if ch["mode"] == "tendance" else
                      "Sur ce titre, acheter après les replis a mieux marché que suivre la tendance, et cela s’est confirmé sur la période "
                      "de vérification : le signal technique utilise cette méthode."),
        "non confirmée": "Sur ce titre, la méthode qui marchait le mieux ne s’est pas confirmée sur la période de vérification : le signal technique est volontairement atténué.",
        "aucune": "Sur ce titre, ni le suivi de tendance ni l’achat sur repli n’ont battu la moyenne : le signal technique est atténué, et investir régulièrement est souvent plus adapté.",
    }.get(ch["statut"], "Historique trop court pour savoir quelle méthode marche le mieux sur ce titre."))
    if a["pour"] and a["contre"]:
        out.append(f"Les sources ne sont pas d’accord ({a['pour']} favorable(s), {a['contre']} défavorable(s)) : réduisez la taille de la position ou attendez.")
    if a["fiab"] == "Faible":
        out.append("Peu de sources disponibles pour ce titre : l’avis est moins fiable.")
    res = prochains_resultats(a["info"])
    if res:
        out.append(f"Résultats de l’entreprise attendus vers le {res:%d/%m} : le cours peut beaucoup bouger ce jour-là.")
    if last["RSI"] > 70 or c > last["BBU"]:
        out.append(f"Le prix a beaucoup monté récemment : un repli vers la moyenne 50 jours (≈ {fnum(last['SMA50'])}) offrirait un meilleur point d’entrée.")
    if pd.notna(last["ATR"]):
        stop = c - 2 * last["ATR"]
        out.append(f"Stop-loss indicatif : {fnum(stop)} (2 × ATR, soit {fpct(stop / c - 1, 1)}). Limitez le risque à 1 ou 2 % de votre capital par position.")
    if qtype == "ETF":
        out.append("Pour un ETF large, investir régulièrement (par exemple chaque mois) réduit le risque de mal choisir le moment.")
    if a["crypto"]:
        out.append("Les cryptomonnaies sont très volatiles : n’y placez qu’une petite part de votre épargne.")
    if qtype == "CURRENCY":
        out.append("Les devises bougent peu en pourcentage, mais les courtiers les proposent souvent avec effet de levier : "
                   "une petite variation peut alors coûter cher. Le stop-loss est indispensable.")
    t_ = a.get("t", "")
    if t_ in UNIVERS["Chine"]:
        out.append("Actions chinoises : des décisions réglementaires ou des tensions commerciales peuvent faire bouger le cours "
                   "fortement, sans que les indicateurs techniques le voient venir.")
    return out


def type_probable(t):
    if t in ETF_SET:
        return "ETF"
    if t.endswith("-USD"):
        return "CRYPTOCURRENCY"
    if t.endswith("=F"):
        return "FUTURE"
    if est_devise(t):
        return "CURRENCY"
    return "" if t in NOMS else load_info(t).get("quoteType", "")


@st.cache_data(ttl=300)
def resume_tickers(tick):
    """Lignes de liste (score technique adapté au titre, pour rester rapide)."""
    data, rows, manquants = load_many(tick), [], []
    for t in tick:
        d = data.get(t)
        if d is None or len(d) < 60:
            manquants.append(NOMS.get(t, t))
            continue
        qtype = type_probable(t)
        code, _ = indice_ref(t, qtype)
        d = indicators(d)
        ts = technique_scores(d, bench_close(code), qtype == "CRYPTOCURRENCY" or t.endswith("-USD"))
        nom = NOMS.get(t) or load_info(t).get("shortName") or t
        rows.append({"nom": nom, "t": t, "cours": float(d["Close"].iloc[-1]), "date": f"{d.index[-1]:%d/%m}",
                     "jour": float(d["Close"].iloc[-1] / d["Close"].iloc[-2] - 1), "score": int(round(ts["eff"].iloc[-1]))})
    return rows, manquants


def resume(cat):
    return resume_tickers(tuple(UNIVERS[cat]))


# ---------- Sauvegarde permanente : fichier privé (Gist) sur le compte GitHub ----------
GIST_DESC, GIST_FILE, GH_API = "mon-trading-donnees", "mon_trading.json", "https://api.github.com"


def _gh(method, url, **kw):
    h = {"Authorization": f"Bearer {GITHUB_TOKEN}", "Accept": "application/vnd.github+json",
         "X-GitHub-Api-Version": "2022-11-28"}
    return requests.request(method, GH_API + url, headers=h, timeout=10, **kw)


def cloud_charger(force=False):
    """Lit favoris et portefeuille depuis le fichier privé GitHub (une fois par visite)."""
    if not GITHUB_TOKEN:
        return None
    if "_cloud" in st.session_state and not force:
        return st.session_state._cloud
    data = {}
    try:
        r = _gh("GET", "/gists?per_page=100")
        if r.status_code == 200:
            st.session_state.cloud_etat = "ok"
            for g in r.json():
                if g.get("description") == GIST_DESC and GIST_FILE in (g.get("files") or {}):
                    st.session_state.gist_id = g["id"]
                    r2 = _gh("GET", f"/gists/{g['id']}")
                    if r2.status_code != 200:
                        st.session_state.cloud_etat = f"lecture impossible (code {r2.status_code})"
                        break
                    f = r2.json()["files"][GIST_FILE]
                    contenu = f.get("content") or ""
                    if f.get("truncated") and f.get("raw_url"):
                        contenu = requests.get(f["raw_url"], timeout=10).text
                    data = json.loads(contenu) if contenu else {}
                    break
        elif r.status_code == 401:
            st.session_state.cloud_etat = "clé GitHub refusée (expirée ou mal copiée)"
        else:
            st.session_state.cloud_etat = f"erreur GitHub (code {r.status_code})"
    except Exception:
        st.session_state.cloud_etat = "pas de connexion avec GitHub"
    st.session_state._cloud = data if isinstance(data, dict) else {}
    return st.session_state._cloud


def cloud_sauver():
    """Écrit tout dans le fichier privé. Ne fait rien si la lecture a échoué, pour ne jamais écraser vos données."""
    if not GITHUB_TOKEN or st.session_state.get("cloud_etat") != "ok":
        return False
    data = {"v": 1, "maj": maintenant(), "favs": favs(), "pf": pf()}
    corps = {"files": {GIST_FILE: {"content": json.dumps(data, ensure_ascii=False)}}}
    try:
        gid = st.session_state.get("gist_id")
        if gid:
            r = _gh("PATCH", f"/gists/{gid}", json=corps)
        else:
            r = _gh("POST", "/gists", json=dict(corps, description=GIST_DESC, public=False))
            if r.status_code in (200, 201):
                st.session_state.gist_id = r.json()["id"]
        ok = r.status_code in (200, 201)
    except Exception:
        ok = False
    st.session_state.cloud_save_ok = ok
    return ok


def maintenant():
    return datetime.now(PARIS).strftime("%d/%m/%Y %H:%M")


# ---------- Ouverture des marchés (approximative : jours fériés et pauses de midi non gérés) ----------
HORAIRES = {"": ("America/New_York", (9, 30), (16, 0)), "PA": ("Europe/Paris", (9, 0), (17, 30)),
            "AS": ("Europe/Amsterdam", (9, 0), (17, 30)), "DE": ("Europe/Berlin", (9, 0), (17, 30)),
            "MC": ("Europe/Madrid", (9, 0), (17, 30)), "MI": ("Europe/Rome", (9, 0), (17, 30)),
            "BR": ("Europe/Brussels", (9, 0), (17, 30)), "CO": ("Europe/Copenhagen", (9, 0), (17, 0)),
            "L": ("Europe/London", (8, 0), (16, 30)), "SW": ("Europe/Zurich", (9, 0), (17, 30)),
            "HK": ("Asia/Hong_Kong", (9, 30), (16, 0)), "SS": ("Asia/Shanghai", (9, 30), (15, 0)),
            "SZ": ("Asia/Shanghai", (9, 30), (15, 0)), "T": ("Asia/Tokyo", (9, 0), (15, 30)),
            "KS": ("Asia/Seoul", (9, 0), (15, 30)), "NS": ("Asia/Kolkata", (9, 15), (15, 30))}


def marche_ouvert(t, now=None):
    now = now or datetime.now(timezone.utc)
    if t.endswith("-USD"):
        return True
    if est_devise(t) or t.endswith("=F"):
        ny = now.astimezone(ZoneInfo("America/New_York"))
        wd, h = ny.weekday(), ny.hour
        return not (wd == 5 or (wd == 4 and h >= 17) or (wd == 6 and h < 17))
    suf = t.rsplit(".", 1)[1] if "." in t else ""
    tz, o, f = HORAIRES.get(suf, HORAIRES[""])
    loc = now.astimezone(ZoneInfo(tz))
    return loc.weekday() < 5 and o <= (loc.hour, loc.minute) < f


def classe_var(x):
    return "up" if x > 1e-9 else "down" if x < -1e-9 else "flat"


# ---------- Favoris ----------
def favs():
    if "favs" not in st.session_state:
        d = cloud_charger()
        if d and isinstance(d.get("favs"), list):
            st.session_state.favs = [str(x) for x in d["favs"]]
            return st.session_state.favs
        raw = None
        try:
            raw = st.context.cookies.get(FAV_COOKIE)
        except Exception:
            pass
        if not raw:
            try:
                raw = st.query_params.get("fav")
            except Exception:
                raw = None
        st.session_state.favs = [x for x in unquote(raw).split(",") if x] if raw else []
    return st.session_state.favs


def basculer_favori(t):
    f = favs()
    st.session_state.favs = [x for x in f if x != t] if t in f else f + [t]
    st.session_state.fav_dirty = True
    st.rerun()


def sauvegarder():
    """Écrit favoris et portefeuille fictif dans des cookies (1 an), et les favoris dans l'adresse de la page."""
    cookies = {FAV_COOKIE: quote(",".join(favs()), safe=""), PF_COOKIE: pf_encode(pf())}
    js = "".join(
        "(function(){var v=" + json.dumps(f"{k}={v}; path=/; max-age=31536000; SameSite=Lax") + ";"
        "try{document.cookie=v}catch(e){}try{window.parent.document.cookie=v}catch(e){}"
        "try{window.top.document.cookie=v}catch(e){}})();" for k, v in cookies.items())
    try:
        components.html("<script>" + js + "</script>", height=0)
    except Exception:
        pass
    try:
        if favs():
            st.query_params["fav"] = ",".join(favs())
        elif "fav" in st.query_params:
            del st.query_params["fav"]
    except Exception:
        pass
    if GITHUB_TOKEN and not cloud_sauver():
        st.toast("⚠️ Sauvegarde en ligne impossible pour le moment : voir l’onglet Portefeuille.")
    st.session_state.fav_dirty = False
    st.session_state.pf_dirty = False


@st.cache_data(ttl=300)
def bandeau():
    data, chips = load_many(tuple(INDICES)), []
    for t, nom in INDICES.items():
        d = data.get(t)
        if d is None or len(d) < 2:
            continue
        c, v = float(d["Close"].iloc[-1]), float(d["Close"].iloc[-1] / d["Close"].iloc[-2] - 1)
        chips.append(f"<div class='chip'><span class='n'>{nom}</span><span class='v'>{fnum(c, 4 if '=X' in t else dec(c))}</span>"
                     f"<span class='{'up' if v >= 0 else 'down'}'>{fpct(v)}</span></div>")
    return "<div class='strip'>" + "".join(chips) + "</div>" if chips else ""


def perf(s, days):
    ref = s[s.index >= s.index[-1] - pd.Timedelta(days=days)]
    return float(s.iloc[-1] / ref.iloc[0] - 1) if len(ref) > 1 else None


def volatilite(s, crypto):
    r = s.pct_change().dropna().tail(365 if crypto else 252)
    return float(r.std() * math.sqrt(365 if crypto else 252)) if len(r) > 20 else None


def baisse_max(s, days=365):
    s1 = s[s.index >= s.index[-1] - pd.Timedelta(days=days)]
    return float((s1 / s1.cummax() - 1).min()) if len(s1) > 1 else None


# ---------- Éléments visuels ----------
def jauge(score):
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=score, number={"suffix": "/100", "font": {"size": 30, "color": "#e5e7eb"}},
        gauge={"axis": {"range": [0, 100], "tickvals": [0, 35, 65, 100], "tickcolor": "#64748b"},
               "bar": {"color": "#a78bfa", "thickness": 0.28}, "bgcolor": "rgba(0,0,0,0)", "borderwidth": 0,
               "steps": [{"range": [0, 35], "color": "rgba(239,68,68,0.35)"},
                         {"range": [35, 65], "color": "rgba(245,158,11,0.28)"},
                         {"range": [65, 100], "color": "rgba(34,197,94,0.35)"}]}))
    fig.update_layout(height=190, margin=dict(t=25, b=5, l=30, r=30), paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, sans-serif", color="#cbd5e1"))
    return fig


def barre(nom, poids, s):
    poids = f"{poids * 100:.0f} %"
    if s is None:
        return (f"<div class='pil off'><div class='pil-h'><span>{nom}<small>poids {poids}</small></span>"
                f"<span>non disponible</span></div><div class='pil-bar'></div></div>")
    col = VERT if s >= 60 else ROUGE if s <= 40 else AMBRE
    return (f"<div class='pil'><div class='pil-h'><span>{nom}<small>poids {poids}</small></span><b>{round(s)}</b></div>"
            f"<div class='pil-bar'><i style='width:{round(s)}%;background:linear-gradient(90deg,{col}66,{col});"
            f"box-shadow:0 0 10px {col}88'></i></div></div>")


def tuile(label, val, hint=""):
    return f"<div class='tile'><div class='l'>{label}</div><div class='v'>{val}</div><div class='h'>{hint}</div></div>"


def etiquette(r):
    var = fpct(r["jour"])
    col = "green" if r["jour"] > 0 else "red" if r["jour"] < 0 else "gray"
    e, _, _ = SIG[niveau(r["score"])]
    return f"{e} **{md_safe(r['nom'])}** · {r['t']} — {md_safe(fprix(r['cours'], r['t']))} · :{col}[{var}] · score {r['score']}"


# ---------- Portefeuille fictif (gardé dans un cookie du navigateur) ----------
PAIRES = {"$": ("EURUSD=X", 1), "GBp": ("EURGBP=X", 100), "CHF": ("EURCHF=X", 1), "DKK": ("EURDKK=X", 1)}


def feur(x):
    return f"{fnum(x, 2)} €"


def taux_eur(dev):
    """Valeur en euros d'une unité de la devise de cotation."""
    if dev in ("€", "EUR"):
        return 1.0
    pair, div = PAIRES.get(dev, (f"EUR{dev}=X", 1))
    d = load_one(pair)
    if d is None or len(d) == 0:
        return None
    return 1.0 / (float(d["Close"].iloc[-1]) * div)


def prix_eur(t, prix, info=None):
    tx = taux_eur(devise(t, info if info is not None else load_info(t)))
    return None if tx is None else prix * tx


def aujourd_hui():
    return datetime.now(PARIS).strftime("%d/%m/%Y")


def pf_vide(cap=10000.0):
    return {"v": 1, "cap": float(cap), "cash": float(cap), "pos": {}, "hist": [], "real": 0.0, "debut": aujourd_hui()}


def pf_valide(p):
    return isinstance(p, dict) and all(k in p for k in ("cap", "cash", "pos", "hist")) and isinstance(p["pos"], dict)


def pf_encode(p):
    p = dict(p, hist=list(p["hist"])[-40:])
    while True:
        raw = base64.urlsafe_b64encode(json.dumps(p, separators=(",", ":")).encode()).decode()
        if len(raw) < 3500 or not p["hist"]:
            return raw
        p["hist"] = p["hist"][1:]


def pf_decode(raw):
    try:
        p = json.loads(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)).decode())
        return p if pf_valide(p) else None
    except Exception:
        return None


def pf():
    if "pf" not in st.session_state:
        d = cloud_charger()
        p = d.get("pf") if d and pf_valide(d.get("pf")) else None
        try:
            if p is None:
                raw = st.context.cookies.get(PF_COOKIE)
                p = pf_decode(raw) if raw else None
        except Exception:
            p = None
        st.session_state.pf = p or pf_vide()
        p = st.session_state.pf
        p.setdefault("real", 0.0)
        p.setdefault("debut", aujourd_hui())
    return st.session_state.pf


def pf_modifie():
    st.session_state.pf_dirty = True
    st.rerun()


def acheter(t, montant, pe, score):
    p = pf()
    montant = min(float(montant), p["cash"])
    if montant <= 0 or not pe:
        return
    q, cout = p["pos"].get(t, [0.0, 0.0])
    p["pos"][t] = [round(q + montant / pe, 8), round(cout + montant, 2)]
    p["cash"] = round(p["cash"] - montant, 2)
    p["hist"].append([maintenant(), "A", t, round(montant / pe, 8), round(pe, 6), int(round(score))])


def vendre(t, part, pe, score):
    p = pf()
    if t not in p["pos"] or not pe:
        return
    q, cout = p["pos"][t]
    qv, cv = q * part, cout * part
    recette = qv * pe
    if part >= 0.999:
        del p["pos"][t]
    else:
        p["pos"][t] = [round(q - qv, 8), round(cout - cv, 2)]
    p["cash"] = round(p["cash"] + recette, 2)
    p["real"] = round(p.get("real", 0.0) + recette - cv, 2)
    p["hist"].append([maintenant(), "V", t, round(qv, 8), round(pe, 6), int(round(score))])


def bloc_achat_fictif(t, a):
    """Encadré de la fiche titre : acheter ou vendre en argent fictif."""
    p = pf()
    pe = prix_eur(t, a["c"], a["info"])
    with st.expander("🧪 Acheter ou vendre en argent fictif"):
        if pe is None:
            st.warning("Conversion en euros impossible pour ce titre en ce moment.")
            return
        st.caption(f"Liquidités fictives disponibles : {feur(p['cash'])} · cours actuel ≈ {feur(pe) if pe >= 0.01 else fnum(pe, 8) + ' €'}")
        if not marche_ouvert(t):
            st.caption("⏸️ Marché fermé en ce moment : l’achat se fait au dernier cours connu, "
                       "et la valeur ne bougera qu’à la réouverture.")
        if p["cash"] >= 1:
            montant = st.number_input("Montant à investir (€)", min_value=1.0, max_value=float(p["cash"]),
                                      value=float(min(1000.0, p["cash"])), step=100.0, key="mt_achat")
            if bouton(f"🧪 Acheter pour {feur(montant)}", "achat_fictif"):
                acheter(t, montant, pe, a["score"])
                st.toast(f"Achat fictif de {NOMS.get(t, t)} enregistré")
                pf_modifie()
        else:
            st.info("Plus de liquidités fictives : vendez une ligne ou recommencez à zéro dans l’onglet Portefeuille.")
        if t in p["pos"]:
            q, cout = p["pos"][t]
            val = q * pe
            st.markdown(f"Vous détenez **{fnum(q, 4)}** parts, valeur **{feur(val)}** ({fpct(val / cout - 1 if cout else 0)}).")
            if bouton("Vendre toute la ligne (fictif)", "vente_fictive"):
                vendre(t, 1.0, pe, a["score"])
                st.toast("Vente fictive enregistrée")
                pf_modifie()


def vue_portefeuille():
    p = pf()
    ticks = tuple(p["pos"])
    rows = {r["t"]: r for r in (resume_tickers(ticks)[0] if ticks else [])}
    lignes, investi, valeur = [], 0.0, 0.0
    for t, (q, cout) in p["pos"].items():
        r = rows.get(t)
        pe = prix_eur(t, r["cours"]) if r else None
        val = q * pe if pe else cout
        investi, valeur = investi + cout, valeur + val
        lignes.append({"t": t, "nom": (r or {}).get("nom") or NOMS.get(t, t), "q": q, "cout": cout, "val": val, "pe": pe,
                       "score": (r or {}).get("score", 50), "date": (r or {}).get("date", ""), "ouvert": marche_ouvert(t)})
    total = p["cash"] + valeur
    perf_tot = total / p["cap"] - 1 if p["cap"] else 0
    st.markdown(
        f"<div class='hdr'><div class='hdr-top'><div><div class='hdr-name'>🧪 Portefeuille fictif</div>"
        f"<div class='hdr-sub'>Capital de départ {feur(p['cap'])} · depuis le {esc(p.get('debut', ''))}</div></div></div>"
        f"<div class='hdr-price'>{feur(total)}<span class='hdr-var {classe_var(perf_tot)}'>{fpct(perf_tot)}</span></div></div>",
        unsafe_allow_html=True)
    tiles = [tuile("Liquidités", feur(p["cash"]), "argent fictif disponible"),
             tuile("Plus-value latente", feur(valeur - investi), "sur les lignes en cours"),
             tuile("Gains réalisés", feur(p.get("real", 0.0)), "sur les ventes"),
             tuile("Lignes", str(len(lignes)), "titres détenus")]
    ref = load_one("CW8.PA")
    try:
        d0 = pd.Timestamp(datetime.strptime(p.get("debut", ""), "%d/%m/%Y"))
        s = ref["Close"]
        idx = s.index.tz_localize(None) if getattr(s.index, "tz", None) is not None else s.index
        apres = s[idx >= d0]
        if len(apres) > 1:
            tiles.append(tuile("MSCI World, même période", fpct(float(apres.iloc[-1] / apres.iloc[0] - 1), 1), "pour comparer"))
    except Exception:
        pass
    st.markdown("<div class='grid'>" + "".join(tiles) + "</div>", unsafe_allow_html=True)

    section("Mes lignes")
    if lignes and not any(l["ouvert"] for l in lignes):
        st.info("⏸️ Les marchés de vos lignes sont fermés en ce moment : leur valeur ne bougera qu’à la réouverture. "
                "Bourse de Paris : 9 h – 17 h 30 en semaine · New York : 15 h 30 – 22 h · devises : du dimanche soir au "
                "vendredi soir · cryptos : 24 h/24, 7 j/7.")
    if lignes and bouton("🔄 Actualiser les cours", "maj_pf"):
        st.cache_data.clear()
        st.rerun()
    if not lignes:
        st.info("Aucune ligne pour l’instant. Ouvrez la fiche d’un titre et utilisez « 🧪 Acheter ou vendre en argent fictif ».")
    for l in sorted(lignes, key=lambda x: -x["val"]):
        pl = l["val"] / l["cout"] - 1 if l["cout"] else 0
        col = "green" if pl > 0 else "red" if pl < 0 else "gray"
        e, _, _ = SIG[niveau(l["score"])]
        if bouton(f"{e} **{md_safe(l['nom'])}** — {feur(l['val'])} · :{col}[{fpct(pl)}] · {fnum(l['q'], 4)} parts", f"pf_{l['t']}"):
            ouvrir(l["t"])
        st.caption(("🟢 Marché ouvert" if l["ouvert"] else "⏸️ Marché fermé")
                   + (f" · dernier cours du {l['date']}" if l["date"] else "")
                   + f" · investi {feur(l['cout'])}")
        if niveau(l["score"]) == "sell":
            st.caption("⚠️ Le signal de ce titre est passé en « Éviter » : envisagez de vendre ou de réduire la ligne.")
        c1, c2 = st.columns(2)
        with c1:
            if bouton("Vendre la moitié", f"v50_{l['t']}") and l["pe"]:
                vendre(l["t"], 0.5, l["pe"], l["score"])
                pf_modifie()
        with c2:
            if bouton("Tout vendre", f"v100_{l['t']}") and l["pe"]:
                vendre(l["t"], 1.0, l["pe"], l["score"])
                pf_modifie()

    achats = [h for h in p["hist"] if h[1] == "A"]
    if achats:
        section("Les signaux ont-ils bien marché ?")
        prix_now = {}
        for h in achats:
            t = h[2]
            if t not in prix_now:
                r = rows.get(t)
                if r is None:
                    rr = resume_tickers((t,))[0]
                    r = rr[0] if rr else None
                prix_now[t] = prix_eur(t, r["cours"]) if r else None
        groupes = {"buy": [], "neu": [], "sell": []}
        for h in achats:
            if prix_now.get(h[2]) and h[4]:
                groupes[niveau(h[5])].append(prix_now[h[2]] / h[4] - 1)
        corps = "".join(
            f"<tr><td>{SIG[k][0]} {SIG[k][1]}</td><td>{len(v)}</td>"
            f"<td>{fpct(sum(v) / len(v), 1) if v else '—'}</td><td>{fpct0(sum(x > 0 for x in v) / len(v), 0) if v else '—'}</td></tr>"
            for k, v in groupes.items())
        st.markdown("<div class='card'><table class='tb'><tr><th>Signal au moment de l’achat</th><th>Achats</th>"
                    f"<th>Évolution depuis l’achat</th><th>Gagnants</th></tr>{corps}</table></div>", unsafe_allow_html=True)
        st.caption("Pour chaque achat fictif : évolution du cours depuis l’achat, selon le signal affiché ce jour-là. "
                   "Avec le temps, ce tableau montre si les signaux de l’app vous font vraiment gagner.")

    if p["hist"]:
        section("Historique")
        corps = "".join(
            f"<tr><td>{esc(h[0])}</td><td>{'Achat' if h[1] == 'A' else 'Vente'}</td><td>{esc(NOMS.get(h[2], h[2]))}</td>"
            f"<td>{feur(h[3] * h[4])}</td><td>{SIG[niveau(h[5])][0]}</td></tr>"
            for h in reversed(p["hist"][-15:]))
        st.markdown("<div class='card'><table class='tb'><tr><th>Date</th><th>Opération</th><th>Titre</th><th>Montant</th>"
                    f"<th>Signal</th></tr>{corps}</table></div>", unsafe_allow_html=True)

    section("Sauvegarde")
    etat = st.session_state.get("cloud_etat")
    if GITHUB_TOKEN and etat == "ok" and st.session_state.get("cloud_save_ok", True):
        st.success("☁️ Sauvegarde permanente activée : chaque achat et chaque vente sont enregistrés dans un fichier privé "
                   "de votre compte GitHub, et retrouvés sur tous vos appareils.")
    elif GITHUB_TOKEN:
        st.warning(f"⚠️ La sauvegarde en ligne ne fonctionne pas ({etat or 'écriture refusée'}). Vos opérations de cette "
                   "visite risquent de ne pas être gardées.")
        if bouton("Réessayer la connexion", "retry_cloud"):
            d = cloud_charger(force=True)
            if st.session_state.get("cloud_etat") == "ok":
                if d and pf_valide(d.get("pf")):
                    st.session_state.pf = d["pf"]
                    st.toast("Portefeuille en ligne rechargé")
                else:
                    st.session_state.pf_dirty = True
            st.rerun()
    else:
        st.warning("⚠️ Sauvegarde temporaire : sans clé GitHub, le portefeuille peut se remettre à zéro quand l’app redémarre. "
                   "Ajoutez une clé GITHUB_TOKEN dans les Secrets de l’app pour une sauvegarde permanente.")
    st.caption("Vous pouvez aussi télécharger une copie de sécurité, ou restaurer une copie précédente.")
    try:
        st.download_button("💾 Télécharger une sauvegarde", data=json.dumps(p, ensure_ascii=False, indent=1),
                           file_name="portefeuille_fictif.json", mime="application/json", key="dl_pf")
    except Exception:
        pass
    fichier = st.file_uploader("Restaurer une sauvegarde", type=["json"], key="up_pf")
    if fichier is not None and bouton("Restaurer ce portefeuille", "restore_pf"):
        try:
            nouveau = json.loads(fichier.getvalue().decode("utf-8"))
        except Exception:
            nouveau = None
        if pf_valide(nouveau):
            st.session_state.pf = nouveau
            st.toast("Portefeuille restauré")
            pf_modifie()
        else:
            st.error("Ce fichier n’est pas une sauvegarde valide du portefeuille.")
    with st.expander("Recommencer à zéro"):
        cap = st.number_input("Capital de départ (€)", min_value=100.0, max_value=10_000_000.0, value=10000.0, step=1000.0, key="cap_pf")
        ok = st.checkbox("Je confirme : effacer le portefeuille actuel", key="ok_reset")
        if bouton("Recommencer avec ce capital", "reset_pf") and ok:
            st.session_state.pf = pf_vide(cap)
            pf_modifie()
    st.caption("Argent fictif : aucune somme réelle n’est engagée. Frais de courtage et impôts non pris en compte.")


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
        if bouton(etiquette(r), f"b_{r['t']}"):
            ouvrir(r["t"])
    st.caption("Le score de la liste est technique seulement (méthode adaptée à chaque titre). "
               "Touchez un titre pour l’avis complet multi-sources.")
    if cat == "PEA":
        st.caption("Éligibilité au PEA indicative : vérifiez-la auprès de votre courtier. Les actions des onglets "
                   "« Actions France » et « France (moyennes) » sont en principe aussi éligibles.")
    if cat == "Devises":
        st.caption("Cours des paires de devises : par exemple 1,08 pour Euro / Dollar US signifie qu’un euro vaut 1,08 dollar.")
    if cat == "Chine":
        st.caption("Actions chinoises cotées à New York, Hong Kong, Shanghai et Shenzhen, et ETF Chine. "
                   "Les titres de Hong Kong sont en dollars de Hong Kong (HKD), ceux de Chine continentale en yuans (CNY).")
    if cat == "Matières premières":
        st.caption("Cours des contrats à terme (en dollars). Pour investir, on passe en général par un ETF ou un ETC.")
    if manquants:
        st.caption("Indisponibles pour le moment : " + ", ".join(manquants))


def vue_detail(t):
    if bouton("← Retour", "retour"):
        st.session_state.sel = None
        st.rerun()
    with st.spinner("Analyse en cours : récupération des données de toutes les sources…"):
        a = analyse(t)
    if a is None:
        st.error("Pas assez de données pour ce titre. Vérifiez le ticker ou réessayez plus tard.")
        return
    df, info, c, score, qtype = a["df"], a["info"], a["c"], a["score"], a["qtype"]
    nom = info.get("longName") or info.get("shortName") or NOMS.get(t, t)
    var = float(c / df["Close"].iloc[-2] - 1)
    sous_titre = " · ".join(x for x in [t, TYPES.get(qtype, qtype), f"dernier cours du {df.index[-1]:%d/%m/%Y}"] if x)
    pea = statut_pea(t, info)
    pea_html = f"<span class='pea'>PEA · {esc(pea)}</span>" if pea else ""
    st.markdown(
        f"<div class='hdr'><div class='hdr-top'><div><div class='hdr-name'>{esc(nom)}</div>"
        f"<div class='hdr-sub'>{esc(sous_titre)}</div>{pea_html}</div>{badge(score)}</div>"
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
            f"<div class='card'><div class='muted'>Avis global</div><div class='verdict'>{verdict}</div>"
            f"<div class='muted'>Fiabilité : {a['fiab']} ({a['n']}/5 sources)</div></div>",
            unsafe_allow_html=True)
        if bouton("★ Retirer des favoris" if t in favs() else "☆ Ajouter aux favoris", "fav"):
            basculer_favori(t)
        if bouton("⚖️ Ajouter à la comparaison", "add_cmp"):
            if t not in st.session_state.cmp:
                st.session_state.cmp = (st.session_state.cmp + [t])[-4:]
                st.session_state.cmp_v += 1
            st.toast(f"{NOMS.get(t, t)} ajouté à la comparaison")

    bloc_achat_fictif(t, a)

    t_avis, t_stats, t_graph, t_chiffres, t_news = st.tabs(["💡 Avis", "📊 Statistiques", "📈 Graphique", "🔢 Chiffres", "📰 Actus"])

    with t_avis:
        section("Conseils")
        st.markdown("<div class='card'><ul class='tips'>" + "".join(f"<li>{esc(x)}</li>" for x in conseils(a)) + "</ul></div>",
                    unsafe_allow_html=True)
        section("Avis par source")
        st.markdown("<div class='card'>" + "".join(barre(k, POIDS[k], v[0]) for k, v in a["piliers"].items()) + "</div>",
                    unsafe_allow_html=True)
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

    with t_stats:
        hs, rk = a["hist"], a["risque"]
        ch = a["tech"]["ch"]
        section("Méthode choisie pour ce titre")
        if ch["edges"]:
            st.markdown(
                "<div class='muted' style='margin-bottom:8px'>L’app compare deux façons de lire les graphiques : "
                "<b>suivre la tendance</b> (acheter ce qui monte) et <b>acheter sur repli</b> (acheter après une baisse). "
                "Elle choisit celle qui a le mieux marché sur la 1re moitié de l’historique, puis vérifie qu’elle marche "
                "encore sur la 2e moitié, qu’elle n’a pas utilisée pour choisir.</div>", unsafe_allow_html=True)
            corps = "".join(
                f"<tr><td>{'👉 ' if m == ch['mode'] else ''}{METHODES[m]}</td><td>{fpct(e[0], 1)}</td><td>{fpct(e[1], 1)}</td></tr>"
                for m, e in ch["edges"].items())
            st.markdown("<div class='card'><table class='tb'><tr><th>Méthode</th><th>Avantage (apprentissage)</th>"
                        f"<th>Avantage (vérification)</th></tr>{corps}</table></div>", unsafe_allow_html=True)
            st.markdown({"confirmée": "✅ Méthode confirmée sur la période de vérification : le signal technique l’utilise pleinement.",
                         "non confirmée": "⚠️ Méthode non confirmée sur la période de vérification : le signal technique est atténué de moitié.",
                         "aucune": "⚠️ Aucune méthode n’a battu la moyenne : le signal technique est atténué de moitié.",
                         "indéterminé": "Pas assez de signaux Achat passés pour comparer les méthodes."}[ch["statut"]])
            st.caption("Avantage = évolution moyenne dans le mois qui suit un signal Achat, moins l’évolution moyenne de tous les jours. "
                       "Positif = le signal a fait mieux que la moyenne. « — » = moins de 15 signaux, pas assez pour juger.")
        else:
            st.info("Historique trop court pour comparer les méthodes.")

        section(f"Fiabilité passée du signal ({METHODES[ch['mode']].lower()})")
        if hs:
            unite = "Jours" if a["crypto"] else "Jours de bourse"
            st.markdown(
                f"<div class='muted' style='margin-bottom:8px'>Sur 5 ans, pour chaque signal : le nombre de {unite.lower()} où il était "
                f"affiché, l’évolution moyenne du cours dans le mois qui a suivi, et la part des cas où le cours avait monté. "
                f"Comparez chaque ligne à « Tous les jours » : un bon signal Achat fait mieux que cette moyenne.</div>",
                unsafe_allow_html=True)
            lignes = [("🟢 Achat", hs["buy"]), ("🟡 Neutre", hs["neu"]), ("🔴 Éviter", hs["sell"]), ("Tous les jours", hs["tous"])]
            corps = "".join(
                f"<tr><td>{lab}</td><td>{n}</td><td>{fpct(m, 1) if n else '—'}</td><td>{fpct0(p, 0) if n else '—'}</td></tr>"
                for lab, (n, m, p) in lignes)
            st.markdown(
                f"<div class='card'><table class='tb'><tr><th>Signal technique</th><th>{unite}</th>"
                f"<th>Évolution moyenne {'30 jours' if a['crypto'] else '1 mois'} après</th><th>Hausse</th></tr>{corps}</table></div>",
                unsafe_allow_html=True)
            if "achat_utile" in hs:
                st.markdown(("✅ " if hs["achat_utile"] else "⚠️ ") + (
                    "Sur ce titre, les jours en signal Achat ont fait mieux que la moyenne." if hs["achat_utile"]
                    else "Sur ce titre, les jours en signal Achat n’ont pas fait mieux que la moyenne."))
            else:
                st.caption("Trop peu de jours en signal Achat sur la période pour juger.")
            st.caption("Calcul sur les 5 dernières années (score technique uniquement, seul calculable dans le passé). "
                       "Les jours se chevauchent : c’est une indication, pas une preuve. Le passé ne garantit pas l’avenir.")
        else:
            st.info("Historique trop court pour mesurer la fiabilité du signal.")

        if rk:
            section("Risque et rendement")
            tiles = [
                tuile("Rendement annuel moyen", fpct(rk["cagr"], 1), f"sur {fnum(rk['ans'], 1)} ans"),
                tuile("Volatilité annuelle", fpct0(rk["vol"], 0), "amplitude des variations"),
                tuile("Pire baisse", fpct(rk["mdd"], 0), "du plus haut au plus bas"),
                tuile("Ratio rendement / risque", fnum(rk["sharpe"], 2) if rk["sharpe"] is not None else "—", "Sharpe, > 1 = très bon"),
                tuile("Ratio de Sortino", fnum(rk["sortino"], 2) if rk["sortino"] is not None else "—", "ne compte que les baisses"),
                tuile("Pire jour courant", fpct(rk["var95"], 1), "1 jour sur 20 fait pire"),
                tuile("Jours en hausse", fpct0(rk["hausse"], 0), "part des séances positives"),
            ]
            if rk["beta"] is not None:
                tiles.append(tuile(f"Bêta vs {a['bnom']}", fnum(rk["beta"], 2), "> 1 = bouge plus que l’indice"))
                tiles.append(tuile("Corrélation", fnum(rk["corr"], 2), f"avec le {a['bnom']}"))
            st.markdown("<div class='grid'>" + "".join(tiles) + "</div>", unsafe_allow_html=True)
            if "q10" in rk:
                section("Fourchette historique à 1 mois")
                bas, haut = c * (1 + rk["q10"]), c * (1 + rk["q90"])
                st.markdown(
                    f"<div class='card'>Par le passé, 8 fois sur 10, ce titre a évolué entre <b>{fpct(rk['q10'], 1)}</b> et "
                    f"<b>{fpct(rk['q90'], 1)}</b> en un mois. Appliqué au cours actuel : entre <b>{esc(fprix(bas, t, info))}</b> "
                    f"et <b>{esc(fprix(haut, t, info))}</b>.<div class='muted' style='margin-top:6px'>Ce n’est pas une prévision : "
                    f"c’est l’amplitude habituelle des mouvements, utile pour placer un stop-loss ou un objectif.</div></div>",
                    unsafe_allow_html=True)

    with t_graph:
        per = choix("Période", list(PERIODES), "per", "1 an")
        p = df[df.index >= df.index[-1] - pd.Timedelta(days=PERIODES[per])]
        fig = make_subplots(rows=3, cols=1, shared_xaxes=True, row_heights=[0.6, 0.18, 0.22], vertical_spacing=0.03)
        fig.add_trace(go.Candlestick(x=p.index, open=p["Open"], high=p["High"], low=p["Low"], close=p["Close"], name="Cours",
                                     increasing_line_color=VERT, decreasing_line_color=ROUGE), row=1, col=1)
        for col, color, lab in [("SMA50", AMBRE, "Moyenne 50 j"), ("SMA200", CYAN, "Moyenne 200 j")]:
            fig.add_trace(go.Scatter(x=p.index, y=p[col], line=dict(color=color, width=1.5), name=lab), row=1, col=1)
        fig.add_trace(go.Scatter(x=p.index, y=p["RSI"], line=dict(color="#a78bfa", width=1.3), name="RSI"), row=2, col=1)
        for lv in (30, 70):
            fig.add_hline(y=lv, line_dash="dot", line_width=1, line_color="#64748b", row=2, col=1)
        fig.add_trace(go.Scatter(x=p.index, y=p["MACD"], line=dict(color=CYAN, width=1.2), name="MACD"), row=3, col=1)
        fig.add_trace(go.Scatter(x=p.index, y=p["SIG"], line=dict(color="#f472b6", width=1.2), name="Signal MACD"), row=3, col=1)
        fig.update_layout(showlegend=False, xaxis_rangeslider_visible=False)
        plein(st.plotly_chart, style_fig(fig, 560), config={"displayModeBar": False})
        st.caption("Orange : moyenne 50 jours · Cyan : moyenne 200 jours · RSI (milieu) au-dessus de 70 = surachat, "
                   "sous 30 = survente · MACD (bas) au-dessus de sa ligne rose = élan positif.")

    with t_chiffres:
        an = df["Close"][df.index >= df.index[-1] - pd.Timedelta(days=365)]

        def _n(v, d=2):
            return None if v is None else fnum(v, d)

        div_rate, exp = info.get("dividendRate"), info.get("annualReportExpenseRatio")
        data = [
            ("Secteur", info.get("sector")), ("Devise", info.get("currency")),
            ("Plus haut 1 an", _n(an.max())), ("Plus bas 1 an", _n(an.min())),
            ("Performance 1 an", fpct(perf(df["Close"], 365), 1)),
            ("PER", _n(info.get("trailingPE"), 1)), ("PER prévisionnel", _n(info.get("forwardPE"), 1)),
            ("Croissance du CA", fpct0(info.get("revenueGrowth"))), ("Marge nette", fpct0(info.get("profitMargins"))),
            ("ROE", fpct0(info.get("returnOnEquity"))), ("Dette / capitaux propres (%)", _n(info.get("debtToEquity"), 0)),
            ("Rendement du dividende", fpct0(div_rate / c) if div_rate else None),
            ("Objectif moyen des analystes", _n(info.get("targetMeanPrice"))),
            ("Frais annuels (ETF)", fpct0(exp, 2) if exp else None),
        ]
        rows = "".join(f"<tr><td>{esc(k)}</td><td><b>{esc(v)}</b></td></tr>" for k, v in data if v not in (None, "", "—"))
        st.markdown(f"<div class='card'><table class='tb'>{rows}</table></div>", unsafe_allow_html=True)

    with t_news:
        news = load_news(t)
        if news:
            for title, url in news:
                st.markdown(f"- [{md_safe(title)}]({url})")
        else:
            st.info("Pas d’actualité disponible pour ce titre.")

    if bouton("🔄 Actualiser les données", "refresh"):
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
            if bouton(f"➕ **{sym}** · {md_safe(name)}", f"cadd_{sym}"):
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
    for i, (t, a) in enumerate(res.items()):
        s = a["df"]["Close"]
        s = s[s.index >= s.index[-1] - pd.Timedelta(days=PERIODES[per])]
        fig.add_trace(go.Scatter(x=s.index, y=s / s.iloc[0] * 100, name=NOMS.get(t, t), mode="lines",
                                 line=dict(color=PALETTE[i % 4], width=2)))
    fig.update_layout(hovermode="x unified", yaxis_title="Base 100", legend=dict(orientation="h", y=-0.15))
    plein(st.plotly_chart, style_fig(fig, 380), config={"displayModeBar": False})
    st.caption("Base 100 : chaque titre part de 100 au début de la période, pour comparer leur évolution "
               "(sans conversion de devise).")

    lignes = {}
    for t, a in res.items():
        s, info, rk = a["df"]["Close"], a["info"], a["risque"] or {}
        div = info.get("dividendRate")
        lignes[NOMS.get(t, t)] = {
            "Avis global*": f"{a['score']}/100",
            "Signal": signal(a["score"]),
            "Cours": fprix(a["c"], t, info),
            "Perf. 1 mois": fpct(perf(s, 30), 1),
            "Perf. 6 mois": fpct(perf(s, 182), 1),
            "Perf. 1 an": fpct(perf(s, 365), 1),
            "Rendement annuel moyen": fpct(rk.get("cagr"), 1),
            "Volatilité annuelle": fpct0(volatilite(s, a["crypto"]), 0),
            "Baisse max sur 1 an": fpct(baisse_max(s), 0),
            "Rendement / risque": fnum(rk["sharpe"], 2) if rk.get("sharpe") is not None else "—",
            "RSI": f"{a['df']['RSI'].iloc[-1]:.0f}",
            "PER": fnum(info["trailingPE"], 1) if info.get("trailingPE") else "—",
            "Dividende": fpct0(div / a["c"]) if div else "—",
        }
    plein(st.dataframe, pd.DataFrame(lignes))

    best = max(res, key=lambda t: res[t]["score"])
    sharpes = {t: (a["risque"] or {}).get("sharpe") for t, a in res.items()}
    sharpes = {t: v for t, v in sharpes.items() if v is not None}
    msg = f"Meilleur avis global : **{md_safe(NOMS.get(best, best))}** ({res[best]['score']}/100)."
    if sharpes:
        top = max(sharpes, key=sharpes.get)
        msg += f" Meilleur rendement pour le risque pris : **{md_safe(NOMS.get(top, top))}**."
    st.success(msg)
    st.caption("* Avis global sans le pilier Actualités, pour économiser le quota gratuit d’Alpha Vantage. "
               "Comparaison indicative, pas un conseil en investissement.")


def vue_favoris():
    f = favs()
    if not f:
        st.info("Aucun favori pour l’instant. Ouvrez la fiche d’un titre et touchez « ☆ Ajouter aux favoris ».")
        return
    with st.spinner("Chargement de vos favoris…"):
        rows, manquants = resume_tickers(tuple(f))
    rows = sorted(rows, key=lambda r: -r["score"])
    for r in rows:
        if bouton(etiquette(r), f"f_{r['t']}"):
            ouvrir(r["t"])
    if manquants:
        st.caption("Indisponibles pour le moment : " + ", ".join(manquants))
    st.caption("Vos favoris sont gardés dans ce navigateur. Sur un autre appareil, il faudra les ajouter à nouveau.")


def vue_recherche():
    q = st.text_input("Nom ou ticker de n’importe quelle action, ETF ou crypto", key="q",
                      placeholder="ex : Apple, LVMH, MSCI World, Bitcoin")
    res = search_symbols(q) if q else []
    for sym, name, typ in res:
        if bouton(f"**{sym}** · {md_safe(name)} · {TYPES.get(typ, typ)}", f"s_{sym}"):
            ouvrir(sym)
    if q and not res:
        st.info("Aucun résultat. Essayez un autre nom ou le ticker exact.")
    st.caption("Astuce : à la Bourse de Paris, les tickers finissent par .PA (ex : MC.PA pour LVMH).")


# ---------- Application ----------
st.markdown(
    "<div class='banner'>"
    "<svg class='bn-chart' viewBox='0 0 400 120' preserveAspectRatio='none'><defs>"
    "<linearGradient id='bnl' x1='0' x2='1'><stop offset='0' stop-color='#22d3ee'/><stop offset='1' stop-color='#a78bfa'/></linearGradient>"
    "<linearGradient id='bnf' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#8b5cf6' stop-opacity='.35'/>"
    "<stop offset='1' stop-color='#8b5cf6' stop-opacity='0'/></linearGradient></defs>"
    "<path d='M0,100 L28,92 L52,96 L78,78 L102,84 L128,64 L154,70 L180,50 L206,58 L232,40 L258,46 L284,28 L310,34 L338,18 L366,22 L400,6 L400,120 L0,120 Z' fill='url(#bnf)'/>"
    "<path d='M0,100 L28,92 L52,96 L78,78 L102,84 L128,64 L154,70 L180,50 L206,58 L232,40 L258,46 L284,28 L310,34 L338,18 L366,22 L400,6' "
    "fill='none' stroke='url(#bnl)' stroke-width='2.5' vector-effect='non-scaling-stroke'/></svg>"
    "<div class='bn-content'><div class='bn-tag'><span class='bn-dot'></span>MARCHÉS · ANALYSE · SIGNAUX</div>"
    "<div class='bn-title'>MON TRADING</div>"
    "<div class='bn-sub'><b>Actions</b> · <b>ETF</b> · <b>PEA</b> · <b>Cryptos</b> · <b>Devises</b> · <b>Matières premières</b></div>"
    "</div></div>",
    unsafe_allow_html=True)
st.markdown(bandeau(), unsafe_allow_html=True)
favs()
pf()
if st.session_state.fav_dirty or st.session_state.pf_dirty:
    sauvegarder()
if st.session_state.sel:
    vue_detail(st.session_state.sel)
else:
    page = choix("Menu", ["📊 Marché", "⭐ Favoris", "🧪 Portefeuille", "⚖️ Comparer", "🔍 Recherche"], "page", "📊 Marché")
    if page == "📊 Marché":
        vue_marche()
    elif page == "⭐ Favoris":
        vue_favoris()
    elif page == "🧪 Portefeuille":
        vue_portefeuille()
    elif page == "⚖️ Comparer":
        vue_comparer()
    else:
        vue_recherche()
st.caption("Données Yahoo Finance, Finnhub et Alpha Vantage, parfois différées. Aide à l’analyse, pas un conseil en investissement.")
