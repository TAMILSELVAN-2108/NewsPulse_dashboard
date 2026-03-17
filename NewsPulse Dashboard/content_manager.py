"""
content_manager.py – Admin Content Manager page for NewsPulse
- View dataset with pagination
- Search by title
- Edit title, topic, sentiment per row
- Delete rows from the dataset (session state)
"""

import streamlit as st
import pandas as pd
from utils import render_hero, show_toast


def page_content_manager(df):
    render_hero("Content Manager", "Edit and delete records from the active dataset")

    # Sync a working copy of df if not present
    if st.session_state.get("df_editable") is None:
        st.session_state.df_editable = df.copy()

    working_df = st.session_state.df_editable

    # ── Search & Filter ────────────────────────────────────────────────
    col_search, col_stats = st.columns([3, 1])
    with col_search:
        search_q = st.text_input("🔍 Search by title", placeholder="Search records…", key="cm_search")
    with col_stats:
        st.markdown(f"""
        <div style="background:rgba(99,102,241,0.1);border:1px solid rgba(99,102,241,0.25);
            border-radius:10px;padding:.5rem 1rem;text-align:center;height:100%;
            display:flex;flex-direction:column;justify-content:center;margin-top:1.7rem">
            <span style="font-size:.7rem;color:#94a3b8;text-transform:uppercase;letter-spacing:1px">Records</span>
            <span style="font-size:1.2rem;font-weight:700;color:#c7d2fe">{len(working_df)}</span>
        </div>
        """, unsafe_allow_html=True)

    # Filter
    filt_indices = working_df.index.tolist()
    if search_q:
        match_idx = working_df[working_df["title"].str.contains(search_q, case=False, na=False)].index
        filt_indices = [i for i in match_idx if i in filt_indices]

    st.markdown('<div class="hr"></div>', unsafe_allow_html=True)

    # ── Pagination logic ───────────────────────────────────────────────
    PS = 10
    total_found = len(filt_indices)

    if total_found == 0:
        st.info("No records found.")
        return

    total_pages = max(1, (total_found - 1) // PS + 1)
    
    # Ensure current page is valid
    current_page = st.session_state.get("cm_page", 1)
    if current_page > total_pages:
        current_page = total_pages
        st.session_state.cm_page = total_pages

    col_pg1, col_pg2, _, col_pg3, col_pg4 = st.columns([1, 1, 4, 1, 1])
    with col_pg1:
        if st.button("◀ Prev", disabled=(current_page == 1), use_container_width=True):
            st.session_state.cm_page = current_page - 1
            st.rerun()
    with col_pg2:
        st.markdown(f'<div style="text-align:center;padding:.5rem 0;color:#94a3b8;font-size:.85rem">'
                    f'Page {current_page} of {total_pages}</div>', unsafe_allow_html=True)
    with col_pg4:
        if st.button("Next ▶", disabled=(current_page == total_pages), use_container_width=True):
            st.session_state.cm_page = current_page + 1
            st.rerun()

    start_idx = (current_page - 1) * PS
    end_idx   = start_idx + PS
    page_indices = filt_indices[start_idx:end_idx]

    # ── Table Header ───────────────────────────────────────────────────
    st.markdown("""
    <style>
    .cm-header-text { color:#a5b4fc; font-weight:600; font-size:.85rem; padding:.5rem 0; text-transform:uppercase; letter-spacing:.5px; }
    .cm-row-text { color:#cbd5e1; font-size:.82rem; padding:.5rem 0; line-height: 1.4; display:block; }
    .cm-badge { padding: .15rem .6rem; border-radius: 6px; font-size:.75rem; font-weight:500; }
    .cm-row { border-bottom:1px solid rgba(255,255,255,0.05); padding: .2rem 0; }
    </style>
    """, unsafe_allow_html=True)

    st.markdown('<div style="background:rgba(99,102,241,0.08);padding:.3rem .5rem;border-radius:8px 8px 0 0;border:1px solid rgba(255,255,255,0.05)">', unsafe_allow_html=True)
    hc1, hc2, hc3, hc4, hc5, hc6 = st.columns([1.5, 4, 1.5, 1.5, 1.2, 1.5])
    hc1.markdown('<div class="cm-header-text">Date</div>', unsafe_allow_html=True)
    hc2.markdown('<div class="cm-header-text">Title</div>', unsafe_allow_html=True)
    hc3.markdown('<div class="cm-header-text">Source</div>', unsafe_allow_html=True)
    hc4.markdown('<div class="cm-header-text">Topic</div>', unsafe_allow_html=True)
    hc5.markdown('<div class="cm-header-text">Sentiment</div>', unsafe_allow_html=True)
    hc6.markdown('<div class="cm-header-text" style="text-align:center">Actions</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # ── Table Body ─────────────────────────────────────────────────────
    st.markdown('<div style="background:rgba(255,255,255,0.01);padding:0 .5rem;border:1px solid rgba(255,255,255,0.05);border-top:none;border-radius:0 0 8px 8px">', unsafe_allow_html=True)

    edit_mode_idx = st.session_state.get("edit_mode_idx")

    def get_badge(sent):
        colors = {"Positive":"#052e16;color:#4ade80", "Negative":"#2d0a0a;color:#f87171", "Neutral":"#1e2a3a;color:#93c5fd"}
        c = colors.get(sent, "#1e2a3a;color:#93c5fd")
        return f'<span class="cm-badge" style="background:{c}">{sent}</span>'

    topics_list = sorted(working_df["topic"].unique().tolist()) if "topic" in working_df.columns else ["General", "Politics", "Finance", "Technology", "Health", "Sports", "World Affairs", "Environment"]
    sents_list  = ["Positive", "Neutral", "Negative"]

    for i in page_indices:
        row = working_df.loc[i]
        
        # Format Date
        date_str = str(row.get("publishedAt", ""))
        if "T" in date_str: date_str = date_str.split("T")[0]
        if date_str in ["NaT", "NaN", "None", ""]: date_str = "–"

        source_str = str(row.get("source_name", "Unknown"))
        title_str  = str(row.get("title", ""))
        topic_str  = str(row.get("topic", "General"))
        sent_str   = str(row.get("sentiment", "Neutral"))

        # Row render
        with st.container():
            nc1, nc2, nc3, nc4, nc5, nc6 = st.columns([1.5, 4, 1.5, 1.5, 1.2, 1.5])
            
            # Form vs Display
            if edit_mode_idx == i:
                # Edit Mode
                nc1.markdown(f'<div class="cm-row-text">{date_str}</div>', unsafe_allow_html=True)
                new_title = nc2.text_input("Title", value=title_str, key=f"et_{i}", label_visibility="collapsed")
                nc3.markdown(f'<div class="cm-row-text">{source_str}</div>', unsafe_allow_html=True)
                new_topic = nc4.selectbox("Topic", topics_list, index=topics_list.index(topic_str) if topic_str in topics_list else 0, key=f"etop_{i}", label_visibility="collapsed")
                new_sent  = nc5.selectbox("Sentiment", sents_list, index=sents_list.index(sent_str), key=f"esen_{i}", label_visibility="collapsed")
                
                with nc6:
                    sc1, sc2 = st.columns(2)
                    with sc1:
                        if st.button("💾", key=f"save_{i}", help="Save"):
                            # Update df
                            working_df.at[i, "title"] = new_title
                            working_df.at[i, "topic"] = new_topic
                            working_df.at[i, "sentiment"] = new_sent
                            # Sync back to global session state if we consider it authoritative
                            st.session_state.df = working_df.copy()
                            show_toast("Record updated! ✨")
                            st.session_state.edit_mode_idx = None
                            st.rerun()
                    with sc2:
                        if st.button("❌", key=f"canc_{i}", help="Cancel"):
                            st.session_state.edit_mode_idx = None
                            st.rerun()
            else:
                # View Mode
                nc1.markdown(f'<div class="cm-row-text" style="color:#64748b">{date_str}</div>', unsafe_allow_html=True)
                nc2.markdown(f'<div class="cm-row-text">{title_str}</div>', unsafe_allow_html=True)
                nc3.markdown(f'<div class="cm-row-text" style="color:#94a3b8">{source_str}</div>', unsafe_allow_html=True)
                nc4.markdown(f'<div class="cm-row-text" style="color:#818cf8">{topic_str}</div>', unsafe_allow_html=True)
                nc5.markdown(f'<div class="cm-row-text">{get_badge(sent_str)}</div>', unsafe_allow_html=True)
                
                with nc6:
                    ac1, ac2 = st.columns(2)
                    with ac1:
                        if st.button("✏️", key=f"e_{i}", help="Edit"):
                            st.session_state.edit_mode_idx = i
                            st.rerun()
                    with ac2:
                        if st.button("🗑️", key=f"d_{i}", help="Delete"):
                            working_df.drop(i, inplace=True)
                            st.session_state.df = working_df.copy()
                            show_toast("Record deleted. 🗑️")
                            # If page is empty after drop
                            if len(working_df) <= (current_page-1)*PS and current_page > 1:
                                st.session_state.cm_page = current_page - 1
                            st.rerun()
            st.markdown('<div class="cm-row"></div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
