"""
utils.py – Shared utilities: global CSS, NLP pipeline, chart helpers, data loading
"""

import os, re, datetime
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from collections import Counter
from io import BytesIO
import base64

# ── Constants ────────────────────────────────────────────────────────
CSV_FALLBACK = "news_pulse_final_m3.csv"
API_KEY      = "c67022900ffd4712920607d50d418f26"
API_QUERY    = "global"

PALETTE = {"Positive": "#34d399", "Neutral": "#60a5fa", "Negative": "#f87171"}
BG, FG, GRID = "rgba(0,0,0,0)", "#e2e8f0", "rgba(255,255,255,0.06)"

STOP_WORDS = {
    "the","is","at","on","and","a","to","in","of","for","with","it","its","as",
    "be","by","this","that","are","was","were","has","have","had","but","an","or",
    "not","from","will","says","say","new","more","after","than","also","about",
    "over","into","would","could","should","been","do","did","us","up","s","t",
    "their","they","he","she","we","i","you","my","our","if","so","no","re","ve",
    "just","like","one","can","get","may","much","many","now","even","still","yet",
    "back","last","first","way","two","use","made","make","take","know","people",
    "year","years","time","day","days","week","weeks","month","months","world","country",
    "well","also","most","some","such","then","than","these","those","very","too","here"
}

TOPIC_PATTERNS = {
    r"trump|tariff|court|supreme|congress|senate|president|election|politic|democrat|republican|vote|govern|parliament|minister|policy|biden|ukraine|russia|nato|war|military|strike|attack|weapon|iran|sanction|troops|bomb|missile": "Politics",
    r"stock|market|economy|inflation|finance|bank|trade|invest|gdp|wall street|dollar|price|revenue|profit|loss|fund|crypto|bitcoin|equity|hedge|tariff|fiscal|bonds|nasdaq|dow|s&p": "Finance",
    r"ai|tech|software|apple|google|microsoft|openai|model|robot|data|cloud|cyber|chip|silicon|app|startup|digital|machine learning|chatgpt|llm|gpt|samsung|tiktok|meta|nvidia|semiconductor": "Technology",
    r"climate|environment|carbon|solar|energy|green|emiss|weather|sustain|forest|pollution|renewable|antarc|greenhouse|warming|fossil": "Environment",
    r"health|covid|vaccine|cancer|drug|hospital|medical|virus|disease|treatment|mental|doctor|patient|fda|cdc|pandemic|surgery|medicine": "Health",
    r"sport|fifa|nfl|nba|olympic|tennis|cricket|football|basketball|baseball|soccer|league|match|tournament|championship|athlete|player": "Sports",
}

# ── Global CSS ───────────────────────────────────────────────────────
GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
html,body,[class*="css"],.stApp { font-family:'Inter',sans-serif !important; }
#MainMenu, footer, header { visibility:hidden !important; }

/* ── Hide Streamlit collapse button ── */
[data-testid="stSidebarHeader"]         { display:none !important; }
[data-testid="stSidebarCollapseButton"] { display:none !important; }
[data-testid="collapsedControl"]        { display:none !important; }
button[kind="header"]                   { display:none !important; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#04051a 0%,#080c22 55%,#0c1130 100%) !important;
    border-right: 1px solid rgba(99,102,241,0.14) !important;
    min-width: 240px !important;
    max-width: 240px !important;
    transform: none !important;
    visibility: visible !important;
    display: flex !important;
}
[data-testid="stSidebar"] > div:first-child { padding-top:0 !important; }
section[data-testid="stSidebar"][aria-expanded="false"] {
    display: flex !important;
    min-width: 240px !important;
    max-width: 240px !important;
    transform: none !important;
}

/* ── Sidebar nav buttons ── */
[data-testid="stSidebar"] .stButton > button {
    background: transparent !important;
    border: none !important;
    color: #64748b !important;
    text-align: left !important;
    font-size: .84rem !important;
    font-weight: 500 !important;
    padding: .48rem .85rem !important;
    border-radius: 9px !important;
    margin: 1px 2px !important;
    width: 100% !important;
    transition: all .15s !important;
    box-shadow: none !important;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(99,102,241,0.14) !important;
    color: #c7d2fe !important;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: rgba(99,102,241,0.2) !important;
    color: #a5b4fc !important;
    border-left: 3px solid #6366f1 !important;
    font-weight: 600 !important;
}

/* ── Main background ── */
[data-testid="stAppViewContainer"] {
    background: linear-gradient(135deg,#03040f 0%,#060818 50%,#080d1f 100%) !important;
}
[data-testid="block-container"], .block-container {
    padding: 1.8rem 2.2rem 2rem !important;
}

/* ── Hero banner ── */
.hero {
    background: linear-gradient(125deg,#0d0b26,#1c1654,#1e1248);
    padding: 1.65rem 2rem 1.3rem; border-radius: 16px;
    margin-bottom: 1.3rem;
    box-shadow: 0 8px 40px rgba(30,18,72,0.6);
    position: relative; overflow: hidden;
}
.hero::before {
    content:''; position:absolute; top:-60px; right:-60px;
    width:220px; height:220px; border-radius:50%;
    background: rgba(99,102,241,0.09); pointer-events:none;
}
.hero h1 { color:#fff; font-size:1.8rem; font-weight:800; margin:0; letter-spacing:-.5px; }
.hero p  { color:#94a3b8; font-size:.87rem; margin:.35rem 0 0; }
.hero-badge {
    display:inline-block; background:rgba(99,102,241,0.22); color:#a5b4fc;
    font-size:.66rem; border-radius:20px; padding:.18rem .7rem; margin-top:.5rem;
    border:1px solid rgba(99,102,241,0.3); letter-spacing:.5px; text-transform:uppercase;
}

/* ── KPI Cards ── */
.card {
    background: linear-gradient(135deg,#101428,#181e3c);
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 14px; padding: 1.1rem .9rem; text-align:center;
    box-shadow: 0 4px 24px rgba(0,0,0,0.38);
    transition: transform .2s, box-shadow .2s;
    min-height: 118px; display:flex; flex-direction:column;
    align-items:center; justify-content:center;
}
.card:hover { transform:translateY(-4px); box-shadow:0 12px 32px rgba(0,0,0,0.5); }
.card-icon  { font-size:1.55rem; margin-bottom:.22rem; }
.card-value { font-size:1.6rem; font-weight:700; color:#e2e8f0; line-height:1; }
.card-label { font-size:.65rem; color:#64748b; text-transform:uppercase; letter-spacing:.9px; margin-top:.28rem; }

/* ── Section title ── */
.section-title {
    font-size:1rem; font-weight:600; color:#e2e8f0;
    border-left:3px solid #6366f1; padding-left:.65rem;
    margin: 1.4rem 0 .75rem;
}
.hr { border:none; border-top:1px solid rgba(255,255,255,0.055); margin:1.2rem 0; }

/* ── Sidebar header ── */
.sb-logo {
    text-align:center; padding:1.3rem 0 .3rem; font-size:1.35rem; font-weight:800;
    background:linear-gradient(90deg,#818cf8,#6366f1);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
}
.sb-np { text-align:center; font-size:.62rem; color:#7c3aed !important;
    letter-spacing:.9px; text-transform:uppercase; margin-bottom:.7rem; }
.sb-user {
    background:rgba(99,102,241,0.09); border-radius:10px;
    padding:.58rem .75rem; margin:.3rem .4rem .55rem;
    border:1px solid rgba(99,102,241,0.2);
    display:flex; align-items:center; gap:.5rem;
}
.sb-name  { font-size:.79rem; font-weight:600; color:#c7d2fe !important; }
.sb-role  { font-size:.64rem; color:#7c3aed !important; text-transform:uppercase; letter-spacing:.5px; }
.sb-divider { border:none; border-top:1px solid rgba(255,255,255,0.05); margin:.35rem .5rem; }
.sb-section {
    font-size:.62rem; color:#334155 !important; text-transform:uppercase;
    letter-spacing:.8px; padding:.25rem .85rem; margin-top:.15rem;
}

/* ── Progress bars ── */
.prog-wrap { margin:.5rem 0; }
.prog-label {
    display:flex; justify-content:space-between; margin-bottom:.2rem;
    color:#cbd5e1; font-size:.8rem;
}
.prog-val { color:#a5b4fc; font-weight:600; }
.prog-bg { background:#141830; border-radius:6px; height:7px; overflow:hidden; }
.prog-fill { height:7px; border-radius:6px; transition:width .8s ease; }

/* ── Hot keyword tags ── */
.kw-tag {
    display:inline-block; background:rgba(99,102,241,0.13);
    border:1px solid rgba(99,102,241,0.28); color:#a5b4fc;
    border-radius:20px; padding:.23rem .75rem; font-size:.76rem;
    margin:.2rem; font-weight:500; transition:.2s;
}
.kw-tag:hover { background:rgba(99,102,241,0.25); color:#c4b5fd; }

/* ── Content manager table ── */
.cm-table { width:100%; border-collapse:collapse; font-size:.83rem; }
.cm-table th {
    background:rgba(99,102,241,0.1); color:#a5b4fc; 
    padding:.6rem .8rem; text-align:left; font-weight:600;
    border-bottom:1px solid rgba(99,102,241,0.2);
    white-space:nowrap;
}
.cm-table td {
    padding:.55rem .8rem; border-bottom:1px solid rgba(255,255,255,0.04);
    color:#cbd5e1; vertical-align:middle;
}
.cm-table tr:hover td { background:rgba(99,102,241,0.05); }
.badge-pos { background:#052e16; color:#4ade80; border-radius:6px; padding:2px 8px; font-size:.73rem; }
.badge-neg { background:#2d0a0a; color:#f87171; border-radius:6px; padding:2px 8px; font-size:.73rem; }
.badge-neu { background:#1e2a3a; color:#93c5fd; border-radius:6px; padding:2px 8px; font-size:.73rem; }

/* ── Toast notification ── */
.toast {
    position:fixed; bottom:1.5rem; right:1.5rem; z-index:9999;
    background:rgba(16,185,129,0.14); border:1px solid rgba(16,185,129,0.4);
    backdrop-filter:blur(16px); border-radius:12px;
    padding:.8rem 1.2rem; color:#a7f3d0; font-size:.85rem;
    animation: slideIn .35s ease; box-shadow:0 8px 32px rgba(0,0,0,0.5);
    max-width:320px;
}
.toast.error {
    background:rgba(239,68,68,0.13); border-color:rgba(239,68,68,0.4); color:#fca5a5;
}
@keyframes slideIn { from{transform:translateX(120%);opacity:0} to{transform:translateX(0);opacity:1} }

/* ── Refresh/Logout sidebar buttons ── */
[data-testid="stSidebar"] .stButton:nth-last-child(1) > button { color:#f87171 !important; }
[data-testid="stSidebar"] .stButton:nth-last-child(2) > button { color:#34d399 !important; }

/* ── Dataframe dark ── */
.stDataFrame { background:transparent !important; }
.stDataFrame [data-testid="stDataFrameResizable"] { border-radius:12px; overflow:hidden; }
</style>
"""


# ── Toast helper ─────────────────────────────────────────────────────
def show_toast(msg: str, success: bool = True):
    cls = "toast" if success else "toast error"
    icon = "✅" if success else "❌"
    st.markdown(f'<div class="{cls}">{icon} {msg}</div>', unsafe_allow_html=True)


# ── NLP helpers ─────────────────────────────────────────────────────
def assign_topic(text):
    text_l = str(text).lower()
    for pattern, topic in TOPIC_PATTERNS.items():
        if re.search(pattern, text_l):
            return topic
    return "General"


def analyze_vader(text):
    try:
        from nltk.sentiment.vader import SentimentIntensityAnalyzer
        import nltk
        try:
            nltk.data.find("sentiment/vader_lexicon.zip")
        except LookupError:
            nltk.download("vader_lexicon", quiet=True)
        sc = SentimentIntensityAnalyzer().polarity_scores(str(text))["compound"]
        if sc >= 0.05:   return "Positive", round(sc, 3)
        elif sc <= -0.05: return "Negative", round(sc, 3)
        else:             return "Neutral",   round(sc, 3)
    except Exception:
        try:
            from textblob import TextBlob
            p = TextBlob(str(text)).sentiment.polarity
            if p > 0: return "Positive", round(p, 3)
            elif p < 0: return "Negative", round(p, 3)
            else: return "Neutral", 0.0
        except Exception:
            return "Neutral", 0.0


def clean_tokens(text):
    tokens = re.sub(r"[^\w\s]", "", str(text).lower()).split()
    return " ".join(w for w in tokens if w not in STOP_WORDS and len(w) > 2)


# ── Data loading ─────────────────────────────────────────────────────
def load_csv(path=None) -> pd.DataFrame:
    search = [
        path or CSV_FALLBACK,
        os.path.join(os.path.dirname(os.path.abspath(__file__)), CSV_FALLBACK),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "news_pulse_final_milestone3.csv"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "milestone3_output.csv"),
    ]
    for p in search:
        if p and os.path.exists(p):
            df = pd.read_csv(p, on_bad_lines='skip')
            # Normalise columns
            df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
            col_map = {"title": "title", "source_name": "source_name", "publishedat": "publishedAt",
                       "published_at": "publishedAt", "source": "source_name",
                       "processed_text": "processed_text"}
            for old, new in col_map.items():
                if old in df.columns and new not in df.columns:
                    df.rename(columns={old: new}, inplace=True)
            if "sentiment" not in df.columns:
                df["sentiment"] = "Neutral"
            df["sentiment"] = df["sentiment"].fillna("Neutral").str.strip().str.capitalize()
            if "score" not in df.columns:
                df["score"] = df["sentiment"].map({"Positive": 1, "Neutral": 0, "Negative": -1}).fillna(0)
            if "processed_text" not in df.columns:
                title_col = "title" if "title" in df.columns else df.columns[0]
                df["processed_text"] = df[title_col].fillna("").apply(clean_tokens)
            if "topic" not in df.columns:
                title_col = "title" if "title" in df.columns else df.columns[0]
                df["topic"] = df[title_col].fillna("").apply(assign_topic)
            if "publishedAt" in df.columns:
                df["publishedAt"] = pd.to_datetime(df["publishedAt"], errors="coerce")
                df["date"] = df["publishedAt"].dt.date
            if "source_name" not in df.columns:
                df["source_name"] = "Unknown"
            # Try to parse source dict strings
            if "source" in df.columns and "source_name" not in df.columns:
                import ast
                def parse_src(x):
                    try:
                        d = ast.literal_eval(str(x))
                        return d.get("name", "Unknown") if isinstance(d, dict) else str(x)
                    except Exception:
                        return str(x)
                df["source_name"] = df["source"].apply(parse_src)
            st.session_state.data_source = f"CSV · {len(df)} articles"
            st.session_state.total_api_articles = len(df)
            return df.reset_index(drop=True)
    return pd.DataFrame()


@st.cache_data(show_spinner=False, ttl=600)
def _fetch_live() -> pd.DataFrame:
    import requests as req
    url = (f"https://newsapi.org/v2/everything"
           f"?q={API_QUERY}&language=en&pageSize=100&apiKey={API_KEY}")
    resp = req.get(url, timeout=12)
    data = resp.json()
    if resp.status_code != 200 or data.get("status") != "ok":
        raise ValueError(data.get("message", f"HTTP {resp.status_code}"))
    articles = data.get("articles", [])
    df = pd.DataFrame(articles)
    df.dropna(subset=["title", "content"], inplace=True)
    df.drop_duplicates(subset=["title"], inplace=True)
    df["source_name"] = df["source"].apply(
        lambda x: x["name"] if isinstance(x, dict) else "Unknown")
    df["processed_text"] = df["title"].apply(clean_tokens)
    sentiments = df["processed_text"].apply(analyze_vader)
    df["sentiment"] = sentiments.apply(lambda x: x[0])
    df["score"]     = sentiments.apply(lambda x: x[1])
    df["topic"]     = df["title"].apply(assign_topic)
    if "publishedAt" in df.columns:
        df["publishedAt"] = pd.to_datetime(df["publishedAt"], errors="coerce")
        df["date"]        = df["publishedAt"].dt.date
    return df.reset_index(drop=True)


def load_news_data() -> pd.DataFrame:
    try:
        df = _fetch_live()
        st.session_state.data_source = f"Live · NewsAPI · {len(df)} articles"
        st.session_state.total_api_articles = len(df)
        st.session_state.fetch_error = ""
        return df
    except Exception as e:
        st.session_state.fetch_error = str(e)
        return load_csv()


# ── Chart helpers ────────────────────────────────────────────────────
def chart_layout(fig, title="", height=380):
    fig.update_layout(
        title=dict(text=title, font=dict(color=FG, size=13, family="Inter")),
        paper_bgcolor=BG, plot_bgcolor=BG,
        font=dict(color=FG, family="Inter"),
        height=height,
        margin=dict(l=30, r=20, t=50 if title else 22, b=40),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=FG)),
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, color=FG)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, color=FG)
    return fig


def get_top_keywords(df, n=10):
    text  = " ".join(df["processed_text"].dropna())
    words = re.sub(r"[^\w\s]", "", text.lower()).split()
    words = [w for w in words if w not in STOP_WORDS and len(w) > 2]
    top   = Counter(words).most_common(n)
    return pd.DataFrame(top, columns=["Keyword", "Frequency"])


def plot_sentiment_pie(df):
    c = df["sentiment"].value_counts().reset_index()
    c.columns = ["Sentiment", "Count"]
    fig = px.pie(c, names="Sentiment", values="Count",
                 color="Sentiment", color_discrete_map=PALETTE, hole=0.44)
    fig.update_traces(textfont_size=13,
                      marker=dict(line=dict(color="#141830", width=2)))
    return chart_layout(fig, height=340)


def plot_sentiment_bar(df):
    c = df["sentiment"].value_counts().reset_index()
    c.columns = ["Sentiment", "Count"]
    fig = px.bar(c, x="Sentiment", y="Count",
                 color="Sentiment", color_discrete_map=PALETTE, text="Count")
    fig.update_traces(textposition="outside", marker_line_width=0)
    return chart_layout(fig, height=340)


def plot_keyword_bar(kw_df):
    fig = px.bar(kw_df.sort_values("Frequency"),
                 x="Frequency", y="Keyword", orientation="h",
                 color="Frequency", color_continuous_scale="Viridis", text="Frequency")
    fig.update_traces(textposition="outside", marker_line_width=0)
    fig.update_coloraxes(showscale=False)
    return chart_layout(fig, height=400)


def plot_topic_bar(df):
    c = df["topic"].value_counts().reset_index()
    c.columns = ["Topic", "Count"]
    fig = px.bar(c.sort_values("Count"), x="Count", y="Topic",
                 orientation="h", color="Count",
                 color_continuous_scale="Plasma", text="Count")
    fig.update_traces(textposition="outside", marker_line_width=0)
    fig.update_coloraxes(showscale=False)
    return chart_layout(fig, height=360)


def plot_topic_pie(df):
    c = df["topic"].value_counts().reset_index()
    c.columns = ["Topic", "Count"]
    fig = px.pie(c, names="Topic", values="Count", hole=0.38,
                 color_discrete_sequence=px.colors.qualitative.Bold)
    fig.update_traces(marker=dict(line=dict(color="#141830", width=2)))
    return chart_layout(fig, height=360)


def plot_timeline(df):
    if "date" not in df.columns or df["date"].isna().all():
        return None
    tl = df.groupby(["date", "sentiment"]).size().reset_index(name="Count")
    fig = px.line(tl, x="date", y="Count", color="sentiment",
                  color_discrete_map=PALETTE, markers=True)
    return chart_layout(fig, "Sentiment Over Time", 310)


def wordcloud_img(df):
    try:
        from wordcloud import WordCloud
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        text = " ".join(df["processed_text"].dropna())
        wc = WordCloud(
            width=900, height=380, background_color="#07091a",
            colormap="cool", stopwords=STOP_WORDS,
            max_words=120, prefer_horizontal=0.85
        ).generate(text)
        buf = BytesIO()
        wc.to_image().save(buf, "PNG")
        return base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


def render_hero(page_name, subtitle=""):
    src = st.session_state.get("data_source", "")
    err = st.session_state.get("fetch_error", "")
    username = st.session_state.get("username", "User")
    role     = st.session_state.get("role", "user")
    now_str  = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
    warn = (f' <span style="color:#f87171">⚠ API unavailable – cached data</span>' if err else "")
    banner = (
        f'<div style="display:flex;align-items:center;gap:.5rem;background:rgba(52,211,153,0.06);'
        f'border:1px solid rgba(52,211,153,0.18);border-radius:9px;'
        f'padding:.5rem .9rem;margin-bottom:.9rem;font-size:.77rem;color:#64748b">'
        f'<div style="width:7px;height:7px;border-radius:50%;background:#34d399;'
        f'animation:blink 2s infinite;flex-shrink:0"></div>'
        f'<span>Signed in as <b style="color:#a5b4fc">{username}</b> ({role}) | '
        f'Data: {src}{warn}</span>'
        f'<span style="margin-left:auto;color:#475569">{now_str}</span>'
        f'</div>'
    ) if src else ""
    st.markdown(f"""
    <div class="hero">
        <h1>🌍 {page_name}</h1>
        <p>NewsPulse – AI-Powered News Intelligence{' · ' + subtitle if subtitle else ''}</p>
        <span class="hero-badge">Live NLP Pipeline</span>
    </div>
    {banner}
    """, unsafe_allow_html=True)
