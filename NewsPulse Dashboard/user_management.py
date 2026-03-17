"""
user_management.py – Admin User Management page for NewsPulse
- Create new users with password generator
- Manage users table (reset password, delete)
- Login stats cards
- Search/filter + toast notifications
"""

import streamlit as st
import pandas as pd
import datetime
from auth import (
    get_all_users, get_login_stats, create_user,
    reset_user_password, delete_user, generate_password, get_db_connection
)
from utils import render_hero, show_toast


def page_user_management(df):
    render_hero("User Management", "Admin can allocate usernames/passwords and manage user access")

    # ── Stats cards ──────────────────────────────────────────────────
    stats = get_login_stats()
    c1, c2, c3, c4 = st.columns(4)
    for col, icon, val, lbl, clr in [
        (c1, "👥", stats["total"],   "Total Users",    "#60a5fa"),
        (c2, "✅", stats["success"], "Success Logins",  "#34d399"),
        (c3, "❌", stats["failed"],  "Failed Logins",   "#f87171"),
        (c4, "📋", stats["history"], "History Events",  "#a78bfa"),
    ]:
        col.markdown(f"""
        <div class="card" style="border-top:2px solid {clr}40;min-height:90px">
            <div class="card-icon">{icon}</div>
            <div class="card-value" style="color:{clr}">{val}</div>
            <div class="card-label">{lbl}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown('<div class="hr"></div>', unsafe_allow_html=True)

    # ── Two-column layout ────────────────────────────────────────────
    col_create, col_manage = st.columns([1, 2], gap="large")

    # ── Create New User ──────────────────────────────────────────────
    with col_create:
        st.markdown('<div class="section-title">Create New User</div>', unsafe_allow_html=True)
        st.markdown('<p style="color:#64748b;font-size:.82rem;margin-bottom:1rem">Admin can create new user accounts with assigned roles.</p>', unsafe_allow_html=True)

        with st.form("create_user_form", clear_on_submit=True):
            new_username = st.text_input("Username", placeholder="Enter username", key="cu_user")
            new_password = st.text_input("Password", placeholder="Enter password",
                                          type="password", key="cu_pass",
                                          value=st.session_state.get("gen_pass", ""))
            new_role     = st.selectbox("Role", ["user", "admin"], key="cu_role")

            col_gen, col_sub = st.columns(2)
            with col_gen:
                gen = st.form_submit_button("🔑 Generate Password", use_container_width=True)
            with col_sub:
                submitted = st.form_submit_button("➕ Create User", type="primary", use_container_width=True)

        if gen:
            st.session_state.gen_pass = generate_password(12)
            st.rerun()

        if submitted:
            u = new_username.strip()
            p = new_password.strip()
            r = new_role
            if not u or not p:
                st.error("Username and password are required.")
            elif len(p) < 4:
                st.error("Password must be at least 4 characters.")
            else:
                ok, msg = create_user(u, p, role=r)
                if ok:
                    show_toast(f"User '{u}' created successfully! 🎉")
                    st.session_state.gen_pass = ""
                    st.rerun()
                else:
                    show_toast(msg, success=False)

        # Show generated password hint
        if st.session_state.get("gen_pass"):
            st.markdown(f"""
            <div style="background:rgba(99,102,241,0.12);border:1px solid rgba(99,102,241,0.3);
                border-radius:10px;padding:.7rem 1rem;margin-top:.5rem">
                <span style="color:#94a3b8;font-size:.78rem">Generated password:</span><br>
                <code style="color:#a5b4fc;font-size:1rem;font-weight:700">{st.session_state.gen_pass}</code>
            </div>
            """, unsafe_allow_html=True)

    # ── Manage Users Table ───────────────────────────────────────────
    with col_manage:
        st.markdown('<div class="section-title">Manage Registered Users</div>', unsafe_allow_html=True)
        search_u = st.text_input("🔍 Search by username", placeholder="Search by username…", key="um_search")

        users = get_all_users()
        if search_u:
            users = [u for u in users if search_u.lower() in u["username"].lower()]

        if not users:
            st.info("No users found.")
        else:
            for user in users:
                if user["username"] == "admin" and st.session_state.get("username") != "admin":
                    continue  # Non-admin cannot see admin user
                with st.container():
                    row_cols = st.columns([0.4, 1.5, 2, 2, 1.5, 1])
                    with row_cols[0]:
                        st.markdown(f'<span style="color:#6366f1;font-weight:700;font-size:.85rem">#{user["id"]}</span>', unsafe_allow_html=True)
                    with row_cols[1]:
                        role_badge = '🔑' if user.get("role") == "admin" else '👤'
                        st.markdown(f'<span style="color:#e2e8f0;font-size:.85rem">{role_badge} {user["username"]}</span>', unsafe_allow_html=True)
                    with row_cols[2]:
                        created = user.get("created_at", "N/A")
                        if created and created != "N/A":
                            try:
                                created = created[:16]
                            except Exception:
                                pass
                        st.markdown(f'<span style="color:#64748b;font-size:.78rem">{created}</span>', unsafe_allow_html=True)
                    with row_cols[3]:
                        last_login = user.get("last_login") or "Never"
                        if last_login and last_login != "Never":
                            try:
                                last_login = last_login[:16]
                            except Exception:
                                pass
                        st.markdown(f'<span style="color:#64748b;font-size:.78rem">{last_login}</span>', unsafe_allow_html=True)
                    with row_cols[4]:
                        new_pw_key = f"reset_pw_{user['id']}"
                        new_pw = st.text_input("New pw", placeholder="New password",
                                               key=f"rpw_{user['id']}", label_visibility="collapsed")
                        if st.button("Reset", key=f"reset_{user['id']}",
                                     type="primary", use_container_width=True):
                            if new_pw.strip() and len(new_pw.strip()) >= 4:
                                ok = reset_user_password(user["username"], new_pw.strip())
                                if ok:
                                    show_toast(f"Password reset for {user['username']} ✅")
                                else:
                                    show_toast("Reset failed.", success=False)
                            else:
                                show_toast("Enter at least 4 characters.", success=False)
                            st.rerun()
                    with row_cols[5]:
                        if user["username"] != "admin":
                            if st.button("🗑️", key=f"del_{user['id']}", help=f"Delete {user['username']}",
                                         use_container_width=True):
                                delete_user(user["id"])
                                show_toast(f"User '{user['username']}' deleted.")
                                st.rerun()
                        else:
                            st.markdown('<span style="color:#334155;font-size:.75rem">Protected</span>', unsafe_allow_html=True)

                    st.markdown('<div style="border-bottom:1px solid rgba(255,255,255,0.04);margin:.3rem 0"></div>', unsafe_allow_html=True)

    st.markdown('<div class="hr"></div>', unsafe_allow_html=True)

    # ── Login History ─────────────────────────────────────────────────
    st.markdown('<div class="section-title">Login History</div>', unsafe_allow_html=True)
    conn = get_db_connection()
    history = pd.read_sql_query(
        "SELECT username, login_time, status FROM login_history ORDER BY login_time DESC LIMIT 50",
        conn
    )
    conn.close()

    if history.empty:
        st.info("No login history yet.")
    else:
        def status_badge(s):
            if s == "success":
                return '<span style="background:#052e16;color:#4ade80;border-radius:5px;padding:2px 8px;font-size:.73rem">✅ Success</span>'
            return '<span style="background:#2d0a0a;color:#f87171;border-radius:5px;padding:2px 8px;font-size:.73rem">❌ Failed</span>'

        history["Status"] = history["status"].apply(status_badge)
        st.write(
            history[["username", "login_time", "Status"]]
            .rename(columns={"username": "User", "login_time": "Time"})
            .to_html(escape=False, index=False),
            unsafe_allow_html=True
        )
