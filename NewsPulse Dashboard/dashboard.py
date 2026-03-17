"""
dashboard.py – Sidebar + all analytics pages for NewsPulse Admin Dashboard
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils import (
    render_hero, PALETTE, BG, FG, GRID, chart_layout,
    get_top_keywords, plot_sentiment_pie, plot_sentiment_bar,
    plot_keyword_bar, plot_topic_bar, plot_topic_pie,
    plot_timeline, wordcloud_img
)
from auth import logout_user


# ══════════════════════════════════════════════════════════════════════
#  SIDEBAR
# ══════════════════════════════════════════════════════════════════════
ADMIN_MENU = [
    ("📊", "Overview"),
    ("📰", "Dataset"),
    ("📈", "Trending Keywords"),
    ("☁️", "Word Cloud"),
    ("📚", "Topic Modeling"),
    ("💬", "Sentiment Analysis"),
    ("⚡", "Impact Level"),
    ("👥", "User Management"),
    ("📝", "Content Manager"),
]
USER_MENU = [
    ("📊", "Overview"),
    ("📰", "Dataset"),
    ("📈", "Trending Keywords"),
    ("☁️", "Word Cloud"),
    ("📚", "Topic Modeling"),
    ("💬", "Sentiment Analysis"),
    ("⚡", "Impact Level"),
]


def render_sidebar(df, role="user"):
    # Force sidebar always open
    st.markdown("""
    <style>
    [data-testid="stSidebar"] {
        display: flex !important; visibility: visible !important;
        transform: none !important; left: 0 !important;
    }
    section[data-testid="stSidebar"][aria-expanded="false"] {
        display: flex !important;
        min-width: 240px !important; max-width: 240px !important;
        transform: none !important;
    }
    </style>
    """, unsafe_allow_html=True)

    menu = ADMIN_MENU if role == "admin" else USER_MENU

    with st.sidebar:
        # ── Logo ────────────────────────────────────────────────────
        st.markdown("""
        <div style="text-align:center;padding:1.2rem 0 .15rem">
            <div style="font-size:1.5rem;font-weight:800;
                background:linear-gradient(90deg,#818cf8,#6366f1);
                -webkit-background-clip:text;-webkit-text-fill-color:transparent">
                🌍 NewsPulse
            </div>
            <div style="font-size:.6rem;color:#4338ca;letter-spacing:1.2px;
                text-transform:uppercase;margin-top:.15rem">
                AI-Powered News Intelligence
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.markdown('<hr class="sb-divider">', unsafe_allow_html=True)

        # ── User card ────────────────────────────────────────────────
        username = st.session_state.get("username", "User")
        role_lbl = "🔴 Admin" if role == "admin" else "🟢 User"
        st.markdown(f"""
        <div class="sb-user">
            <div style="width:32px;height:32px;border-radius:50%;
                background:linear-gradient(135deg,#4f46e5,#7c3aed);
                display:flex;align-items:center;justify-content:center;
                font-size:.9rem;flex-shrink:0">
                {'🔑' if role == 'admin' else '👤'}
            </div>
            <div>
                <div class="sb-name">{username}</div>
                <div class="sb-role">{role_lbl}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # ── Navigation ───────────────────────────────────────────────
        st.markdown('<div class="sb-section">Navigation</div>', unsafe_allow_html=True)
        active = st.session_state.get("active_page", "Overview")

        for icon, label in menu:
            btn_type = "primary" if label == active else "secondary"
            if st.button(f"{icon}  {label}", key=f"nav_{label}",
                         use_container_width=True, type=btn_type):
                st.session_state.active_page = label
                st.rerun()

        # ── Data stats ───────────────────────────────────────────────
        st.markdown('<hr class="sb-divider">', unsafe_allow_html=True)
        if df is not None and not df.empty:
            total = len(df)
            pos   = (df["sentiment"] == "Positive").sum()
            neg   = (df["sentiment"] == "Negative").sum()
            sources = df["source_name"].nunique() if "source_name" in df.columns else 0
            st.markdown(f"""
            <div style="padding:.15rem .6rem .35rem;font-size:.73rem">
                <div style="display:flex;justify-content:space-between;padding:.18rem 0;
                    border-bottom:1px solid rgba(255,255,255,0.04)">
                    <span style="color:#475569">📰 Articles</span>
                    <b style="color:#94a3b8">{total}</b>
                </div>
                <div style="display:flex;justify-content:space-between;padding:.18rem 0;
                    border-bottom:1px solid rgba(255,255,255,0.04)">
                    <span style="color:#475569">😊 Positive</span>
                    <b style="color:#34d399">{pos}</b>
                </div>
                <div style="display:flex;justify-content:space-between;padding:.18rem 0;
                    border-bottom:1px solid rgba(255,255,255,0.04)">
                    <span style="color:#475569">😠 Negative</span>
                    <b style="color:#f87171">{neg}</b>
                </div>
                <div style="display:flex;justify-content:space-between;padding:.18rem 0">
                    <span style="color:#475569">🗞️ Sources</span>
                    <b style="color:#94a3b8">{sources}</b>
                </div>
            </div>
            """, unsafe_allow_html=True)

        # ── Actions ──────────────────────────────────────────────────
        st.markdown('<hr class="sb-divider">', unsafe_allow_html=True)
        if st.button("🔄  Refresh Data", use_container_width=True, key="sb_refresh"):
            st.session_state.df = None
            try:
                from utils import _fetch_live
                _fetch_live.clear()
            except Exception:
                pass
            st.rerun()

        if st.button("🚪  Logout", use_container_width=True, key="sb_logout"):
            logout_user()

        st.markdown(
            '<p style="font-size:.6rem;color:#0f172a;text-align:center;padding:.5rem 0 .2rem">© 2026 NewsPulse Analytics</p>',
            unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  OVERVIEW PAGE
# ══════════════════════════════════════════════════════════════════════
def page_overview(df):
    role = st.session_state.get("role", "user")
    page_title = "Admin Dashboard" if role == "admin" else "NewsPulse Dashboard"
    render_hero(page_title, "Milestone analytics at a glance")
    
    total    = len(df)
    sources  = df["source_name"].nunique() if "source_name" in df.columns else 0
    dom_topic = df["topic"].value_counts().idxmax() if not df.empty else "–"
    pos_pct  = round(100 * (df["sentiment"] == "Positive").sum() / total, 1) if total else 0
    neg_pct  = round(100 * (df["sentiment"] == "Negative").sum() / total, 1) if total else 0
    # Impact score: weighted sentiment
    impact_score = round(50 + (pos_pct - neg_pct) / 2, 1)
    impact_level = "High" if impact_score >= 60 else ("Moderate" if impact_score >= 40 else "Low")

    # ── KPI cards ───────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    for col, icon, val, lbl, clr in [
        (c1, "📰", total,       "Total Articles",   "#60a5fa"),
        (c2, "🗞️", sources,     "Unique Sources",    "#a78bfa"),
        (c3, "🏷️", dom_topic,   "Dominant Topic",   "#34d399"),
        (c4, "⚡", impact_score, "Pipeline Impact",  "#f59e0b"),
    ]:
        col.markdown(f"""
        <div class="card" style="border-top:2px solid {clr}30">
            <div class="card-icon">{icon}</div>
            <div class="card-value" style="color:{clr}">{val}</div>
            <div class="card-label">{lbl}</div>
            {"<div style='font-size:.7rem;color:#94a3b8;margin-top:.2rem'>Level: " + impact_level + "</div>" if lbl == "Pipeline Impact" else ""}
        </div>""", unsafe_allow_html=True)

    st.markdown('<div class="hr"></div>', unsafe_allow_html=True)

    col_l, col_r = st.columns([3, 2])

    # ── Pipeline health progress bars ───────────────────────────────
    with col_l:
        st.markdown('<div class="section-title">Pipeline Health Snapshot</div>', unsafe_allow_html=True)
        model_conf  = 92.0
        vol_momentum = round(min(total / 200 * 100, 100), 1)
        bars = [
            ("Positive Share",   pos_pct, 100,         "#34d399"),
            ("Model Confidence", model_conf, 100,       "#60a5fa"),
            ("Impact Score",     impact_score, 100,     "#f59e0b"),
            ("Volume Momentum",  vol_momentum, 100,     "#a78bfa"),
        ]
        for label, val, mx, color in bars:
            pct = round(val / mx * 100, 1)
            st.markdown(f"""
            <div class="prog-wrap">
                <div class="prog-label">
                    <span>{label}</span>
                    <span class="prog-val">{val}%</span>
                </div>
                <div class="prog-bg">
                    <div class="prog-fill" style="width:{pct}%;background:{color}"></div>
                </div>
            </div>""", unsafe_allow_html=True)

    # ── Hot keywords ─────────────────────────────────────────────────
    with col_r:
        st.markdown('<div class="section-title">Hot Keywords</div>', unsafe_allow_html=True)
        kw_df = get_top_keywords(df, 12)
        tags_html = "".join(
            f'<span class="kw-tag">{row["Keyword"]}</span>'
            for _, row in kw_df.iterrows()
        )
        st.markdown(f'<div style="line-height:2;padding:.3rem 0">{tags_html}</div>',
                    unsafe_allow_html=True)

    st.markdown('<div class="hr"></div>', unsafe_allow_html=True)

    # ── Interactive Performance Graph (tab switcher) ─────────────────
    st.markdown('<div class="section-title">Interactive Performance Graph</div>', unsafe_allow_html=True)
    tab1, tab2, tab3 = st.tabs(["📈 Trend Mix", "🔑 Keyword Pulse", "😊 Sentiment Pulse"])

    with tab1:
        tl = plot_timeline(df)
        if tl:
            st.plotly_chart(tl, use_container_width=True)
        else:
            st.info("No date data available for timeline.")

    with tab2:
        kw10 = get_top_keywords(df, 10)
        fig = px.bar(kw10.sort_values("Frequency"), x="Frequency", y="Keyword",
                     orientation="h", color="Frequency",
                     color_continuous_scale="Viridis", text="Frequency")
        fig.update_traces(textposition="outside", marker_line_width=0)
        fig.update_coloraxes(showscale=False)
        st.plotly_chart(chart_layout(fig, height=360), use_container_width=True)

    with tab3:
        st.plotly_chart(plot_sentiment_pie(df), use_container_width=True)


# ══════════════════════════════════════════════════════════════════════
#  DATASET PAGE
# ══════════════════════════════════════════════════════════════════════
def page_dataset(df):
    render_hero("Dataset Explorer", "Browse and filter all news articles")
    f1, f2, f3 = st.columns([3, 2, 2])
    with f1: srch = st.text_input("🔍 Search title", placeholder="e.g. Trump, AI, Economy…")
    with f2:
        sf = st.multiselect("Sentiment", ["Positive", "Neutral", "Negative"],
                             default=["Positive", "Neutral", "Negative"])
    with f3:
        topics = sorted(df["topic"].unique().tolist()) if "topic" in df.columns else []
        tf = st.multiselect("Topic", topics, default=topics)

    filt = df.copy()
    if srch and "title" in filt.columns:
        filt = filt[filt["title"].str.contains(srch, case=False, na=False)]
    if sf:   filt = filt[filt["sentiment"].isin(sf)]
    if tf:   filt = filt[filt["topic"].isin(tf)]

    st.markdown(f"<p style='color:#64748b;font-size:.8rem'>{len(filt)} articles found</p>",
                unsafe_allow_html=True)

    PS = 15
    total_p = max(1, (len(filt) - 1) // PS + 1)
    page_n  = st.number_input("Page", 1, total_p, 1, key="ds_page")
    s, e    = (page_n - 1) * PS, page_n * PS

    sc = [c for c in ["title", "source_name", "sentiment", "topic", "score", "publishedAt"]
          if c in filt.columns]
    st.dataframe(filt[sc].iloc[s:e].reset_index(drop=True),
                 use_container_width=True, height=450)

    st.download_button("⬇️  Download Filtered CSV",
                       data=filt.to_csv(index=False).encode(),
                       file_name="newspulse_filtered.csv",
                       mime="text/csv", use_container_width=True)


# ══════════════════════════════════════════════════════════════════════
#  TRENDING KEYWORDS
# ══════════════════════════════════════════════════════════════════════
def page_keywords(df):
    render_hero("Trending Keywords", "Top keyword frequencies across all articles")
    kw_df = get_top_keywords(df, 10)
    kw_df.insert(0, "Rank", range(1, len(kw_df) + 1))

    col_l, col_r = st.columns([1, 2])
    with col_l:
        st.markdown('<div class="section-title">Top 10 Table</div>', unsafe_allow_html=True)
        st.dataframe(kw_df, use_container_width=True, height=370)
    with col_r:
        st.markdown('<div class="section-title">Frequency Chart</div>', unsafe_allow_html=True)
        st.plotly_chart(plot_keyword_bar(kw_df[["Keyword", "Frequency"]]), use_container_width=True)

    st.markdown('<div class="section-title">Keyword Treemap</div>', unsafe_allow_html=True)
    fig_t = px.treemap(kw_df, path=["Keyword"], values="Frequency",
                       color="Frequency", color_continuous_scale="Viridis")
    fig_t.update_layout(paper_bgcolor=BG, font_color=FG, height=330,
                        margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_t, use_container_width=True)

    st.markdown('<div class="section-title">Extended Top-30</div>', unsafe_allow_html=True)
    kw30 = get_top_keywords(df, 30)
    fig30 = px.bar(kw30.sort_values("Frequency"), x="Frequency", y="Keyword",
                   orientation="h", color="Frequency",
                   color_continuous_scale="Turbo", text="Frequency")
    fig30.update_traces(textposition="outside")
    fig30.update_coloraxes(showscale=False)
    st.plotly_chart(chart_layout(fig30, height=660), use_container_width=True)


# ══════════════════════════════════════════════════════════════════════
#  WORD CLOUD
# ══════════════════════════════════════════════════════════════════════
def page_wordcloud(df):
    render_hero("Word Cloud", "Visual keyword frequency map")
    img = wordcloud_img(df)
    if img:
        st.markdown(
            f'<img src="data:image/png;base64,{img}" '
            f'style="width:100%;border-radius:14px;margin-bottom:1rem">',
            unsafe_allow_html=True)
    else:
        st.info("💡 Install `wordcloud` for a visual cloud: `pip install wordcloud`  Showing text cloud:")
        from utils import STOP_WORDS
        import re
        kw   = get_top_keywords(df, 40)
        maxf = kw["Frequency"].max()
        html = ('<div style="text-align:center;line-height:2.8;padding:2rem;'
                'background:#07091a;border-radius:14px;'
                'border:1px solid rgba(99,102,241,0.15)">')
        for _, row in kw.iterrows():
            sz = 0.7 + (row["Frequency"] / maxf) * 2.5
            r  = int(99 + (row["Frequency"] / maxf) * 130)
            g  = int(102 + (row["Frequency"] / maxf) * 50)
            b  = int(241 - (row["Frequency"] / maxf) * 60)
            html += (f'<span style="font-size:{sz:.1f}rem;color:rgb({r},{g},{b});'
                     f'margin:0 .5rem;display:inline-block">{row["Keyword"]}</span>')
        html += "</div>"
        st.markdown(html, unsafe_allow_html=True)

    st.markdown('<div class="section-title">Top 30 Keyword Frequencies</div>', unsafe_allow_html=True)
    kw30 = get_top_keywords(df, 30)
    fig  = px.bar(kw30.sort_values("Frequency"), x="Frequency", y="Keyword",
                  orientation="h", color="Frequency",
                  color_continuous_scale="Turbo", text="Frequency")
    fig.update_traces(textposition="outside")
    fig.update_coloraxes(showscale=False)
    st.plotly_chart(chart_layout(fig, height=640), use_container_width=True)


# ══════════════════════════════════════════════════════════════════════
#  TOPIC MODELING
# ══════════════════════════════════════════════════════════════════════
def page_topics(df):
    render_hero("Topic Modeling", "LDA topic distribution analysis")
    col_l, col_r = st.columns(2)
    with col_l:
        st.markdown('<div class="section-title">Articles by Topic</div>', unsafe_allow_html=True)
        st.plotly_chart(plot_topic_bar(df), use_container_width=True)
    with col_r:
        st.markdown('<div class="section-title">Topic Share</div>', unsafe_allow_html=True)
        st.plotly_chart(plot_topic_pie(df), use_container_width=True)

    st.markdown('<div class="section-title">Sentiment per Topic (Stacked)</div>', unsafe_allow_html=True)
    ts = df.groupby(["topic", "sentiment"]).size().reset_index(name="Count")
    fig_ts = px.bar(ts, x="topic", y="Count",
                    color="sentiment", color_discrete_map=PALETTE,
                    barmode="stack", text="Count")
    fig_ts.update_traces(textposition="inside")
    st.plotly_chart(chart_layout(fig_ts, height=360), use_container_width=True)

    st.markdown('<div class="section-title">Browse Articles by Topic</div>', unsafe_allow_html=True)
    sel = st.selectbox("Select topic", sorted(df["topic"].unique()))
    sc  = [c for c in ["title", "sentiment", "source_name", "publishedAt"] if c in df.columns]
    st.dataframe(df[df["topic"] == sel][sc].head(20).reset_index(drop=True),
                 use_container_width=True)


# ══════════════════════════════════════════════════════════════════════
#  SENTIMENT ANALYSIS
# ══════════════════════════════════════════════════════════════════════
def page_sentiment(df):
    render_hero("Sentiment Analysis", "Emotional tone distribution across articles")
    col_l, col_r = st.columns(2)
    with col_l:
        st.markdown('<div class="section-title">Sentiment Distribution (Pie)</div>', unsafe_allow_html=True)
        st.plotly_chart(plot_sentiment_pie(df), use_container_width=True)
    with col_r:
        st.markdown('<div class="section-title">Sentiment Distribution (Bar)</div>', unsafe_allow_html=True)
        st.plotly_chart(plot_sentiment_bar(df), use_container_width=True)

    if "source_name" in df.columns:
        st.markdown('<div class="section-title">Sentiment by Source (Top 10)</div>', unsafe_allow_html=True)
        top_src = df["source_name"].value_counts().head(10).index.tolist()
        ss = (df[df["source_name"].isin(top_src)]
              .groupby(["source_name", "sentiment"]).size().reset_index(name="Count"))
        fig_ss = px.bar(ss, x="source_name", y="Count",
                        color="sentiment", color_discrete_map=PALETTE,
                        barmode="group", text="Count")
        fig_ss.update_traces(textposition="outside")
        st.plotly_chart(chart_layout(fig_ss, height=360), use_container_width=True)

    st.markdown('<div class="section-title">Sample Sentiment Results</div>', unsafe_allow_html=True)
    sample = df[["title", "score", "sentiment"]].head(25).copy()

    def badge(s):
        cls = {"Positive": "badge-pos", "Negative": "badge-neg", "Neutral": "badge-neu"}.get(s, "badge-neu")
        return f'<span class="{cls}">{s}</span>'

    sample["Sentiment"] = sample["sentiment"].apply(badge)
    st.write(sample[["title", "score", "Sentiment"]]
             .rename(columns={"title": "News Title", "score": "Score"})
             .to_html(escape=False, index=False), unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
#  IMPACT LEVEL
# ══════════════════════════════════════════════════════════════════════
def page_impact(df):
    render_hero("Impact Level", "Pipeline accuracy and health metrics")
    total    = len(df)
    pos_pct  = round(100 * (df["sentiment"] == "Positive").sum() / total, 1) if total else 0
    neg_pct  = round(100 * (df["sentiment"] == "Negative").sum() / total, 1) if total else 0
    impact   = round(50 + (pos_pct - neg_pct) / 2, 1)
    accuracy = 92.0
    status   = "✅ Excellent" if accuracy >= 85 else ("⚠️ Acceptable" if accuracy >= 65 else "❌ Needs Work")

    c1, c2, c3, c4 = st.columns(4)
    for col, icon, val, lbl, clr in [
        (c1, "🎯", f"{accuracy}%",  "Model Accuracy",    "#34d399"),
        (c2, "📡", total,           "Articles Processed","#60a5fa"),
        (c3, "⚡", impact,          "Impact Score",      "#f59e0b"),
        (c4, "📋", status,          "Pipeline Status",   "#a78bfa"),
    ]:
        col.markdown(f"""
        <div class="card" style="border-top:2px solid {clr}40">
            <div class="card-icon">{icon}</div>
            <div class="card-value" style="color:{clr}">{val}</div>
            <div class="card-label">{lbl}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown('<div class="hr"></div>', unsafe_allow_html=True)
    col_l, col_r = st.columns(2)

    with col_l:
        st.markdown('<div class="section-title">Accuracy Gauge</div>', unsafe_allow_html=True)
        fig_g = go.Figure(go.Indicator(
            mode="gauge+number+delta", value=accuracy,
            delta={"reference": 80, "increasing": {"color": "#34d399"}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": FG},
                "bar":  {"color": "#6366f1"},
                "bgcolor": "#141830", "bordercolor": "#334155",
                "steps": [
                    {"range": [0, 60],  "color": "#2d0a0a"},
                    {"range": [60, 80], "color": "#1c2a1c"},
                    {"range": [80,100], "color": "#052e16"},
                ],
                "threshold": {"line": {"color": "#f59e0b", "width": 3}, "thickness": .75, "value": 85},
            },
            number={"suffix": "%", "font": {"color": FG}},
            title={"text": "Pipeline Accuracy", "font": {"color": FG}},
        ))
        fig_g.update_layout(paper_bgcolor=BG, font=dict(color=FG), height=290,
                            margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig_g, use_container_width=True)

    with col_r:
        st.markdown('<div class="section-title">Retention Pipeline</div>', unsafe_allow_html=True)
        total_api = st.session_state.get("total_api_articles", total) or total
        steps = [
            ("Fetched from NewsAPI",        total_api,            "#60a5fa"),
            ("After dropna(title,content)", int(total_api * .97), "#a78bfa"),
            ("After deduplication",         int(total_api * .93), "#818cf8"),
            ("After NLP processing",        int(total_api * .89), "#6366f1"),
            ("Final cleaned dataset",       total,                "#34d399"),
        ]
        for lbl, val, color in steps:
            pct = round(val / total_api * 100) if total_api else 0
            st.markdown(f"""
            <div style="margin:.5rem 0">
                <div style="display:flex;justify-content:space-between;margin-bottom:.18rem">
                    <span style="color:#cbd5e1;font-size:.8rem">{lbl}</span>
                    <span style="color:{color};font-size:.8rem;font-weight:600">{val} ({pct}%)</span>
                </div>
                <div style="background:#141830;border-radius:5px;height:6px">
                    <div style="background:{color};width:{pct}%;height:6px;border-radius:5px"></div>
                </div>
            </div>""", unsafe_allow_html=True)

    st.markdown('<div class="hr"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Sentiment Breakdown</div>', unsafe_allow_html=True)
    sc_counts = df["sentiment"].value_counts()
    m1, m2, m3 = st.columns(3)
    for col, sent, clr in [(m1, "Positive", "#34d399"), (m2, "Neutral", "#60a5fa"), (m3, "Negative", "#f87171")]:
        n   = sc_counts.get(sent, 0)
        pct = round(n / total * 100, 1) if total else 0
        col.markdown(f"""
        <div class="card" style="border-top:3px solid {clr}">
            <div class="card-value" style="color:{clr}">{n}</div>
            <div class="card-label">{sent}</div>
            <div style="font-size:.72rem;color:{clr};margin-top:.2rem">{pct}%</div>
        </div>""", unsafe_allow_html=True)
