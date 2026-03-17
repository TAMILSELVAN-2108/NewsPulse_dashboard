import streamlit as st

st.set_page_config(
    page_title="NewsPulse Admin Dashboard",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Must import after set_page_config ──────────────────────────────
from auth import (
    init_db, init_session, render_login,
    logout_user, get_db_connection
)
from dashboard import (
    render_sidebar, page_overview, page_dataset,
    page_keywords, page_wordcloud, page_topics,
    page_sentiment, page_impact
)
from user_management import page_user_management
from content_manager import page_content_manager
from utils import GLOBAL_CSS, load_news_data

# ── Global CSS ──────────────────────────────────────────────────────
st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

# ── DB + Session init ───────────────────────────────────────────────
init_db()
init_session()


def main():
    if not st.session_state.get("authenticated"):
        render_login()
        return

    # Load news data
    if st.session_state.get("df") is None:
        with st.spinner("🔄 Loading news data…"):
            st.session_state.df = load_news_data()

    df = st.session_state.df

    role = st.session_state.get("role", "user")
    render_sidebar(df, role)

    page = st.session_state.get("active_page", "Overview")

    admin_pages = {
        "Overview":         page_overview,
        "Dataset":          page_dataset,
        "Trending Keywords": page_keywords,
        "Word Cloud":       page_wordcloud,
        "Topic Modeling":   page_topics,
        "Sentiment Analysis": page_sentiment,
        "Impact Level":     page_impact,
        "User Management":  page_user_management,
        "Content Manager":  page_content_manager,
    }
    user_pages = {
        "Overview":           page_overview,
        "Dataset":            page_dataset,
        "Trending Keywords":  page_keywords,
        "Word Cloud":         page_wordcloud,
        "Topic Modeling":     page_topics,
        "Sentiment Analysis": page_sentiment,
        "Impact Level":       page_impact,
    }

    page_map = admin_pages if role == "admin" else user_pages
    fn = page_map.get(page, page_overview)

    if df is not None and not df.empty:
        fn(df)
    else:
        st.error("❌ No data. Place `news_pulse_final_m3.csv` next to this script.")


if __name__ == "__main__":
    main()
