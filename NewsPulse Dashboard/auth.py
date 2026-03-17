"""
auth.py – Authentication module for NewsPulse Admin Dashboard
- SQLite-backed user store
- bcrypt password hashing
- Role-based access (admin / user)
- Login history tracking
- Session management
"""

import os, sqlite3, datetime, secrets, string
import streamlit as st

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "newspulse.db")

# ── Database init ───────────────────────────────────────────────────
def get_db_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role       TEXT DEFAULT 'user',
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS login_history (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT NOT NULL,
            login_time TEXT DEFAULT (datetime('now')),
            status     TEXT DEFAULT 'success'
        )
    """)
    conn.commit()

    # Seed default admin if not exists
    c.execute("SELECT id FROM users WHERE username='admin'")
    if not c.fetchone():
        try:
            import bcrypt
            hashed = bcrypt.hashpw("admin123".encode(), bcrypt.gensalt()).decode()
        except ImportError:
            import hashlib
            hashed = "bcrypt_unavailable:" + hashlib.sha256("admin123".encode()).hexdigest()
        c.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?,?,?)",
            ("admin", hashed, "admin")
        )

    # Migrate legacy JSON users
    _migrate_json_users(c)
    conn.commit()
    conn.close()


def _migrate_json_users(c):
    import json, os
    json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "users_db.json")
    if not os.path.exists(json_path):
        return
    try:
        with open(json_path) as f:
            data = json.load(f)
        for username, info in data.items():
            c.execute("SELECT id FROM users WHERE username=?", (username,))
            if not c.fetchone():
                raw_pass = info.get("pass", "changeme")
                try:
                    import bcrypt
                    hashed = bcrypt.hashpw(raw_pass.encode(), bcrypt.gensalt()).decode()
                except ImportError:
                    import hashlib
                    hashed = "bcrypt_unavailable:" + hashlib.sha256(raw_pass.encode()).hexdigest()
                c.execute(
                    "INSERT OR IGNORE INTO users (username, password_hash, role) VALUES (?,?,?)",
                    (username, hashed, "user")
                )
    except Exception:
        pass


# ── Password helpers ────────────────────────────────────────────────
def hash_password(plain: str) -> str:
    try:
        import bcrypt
        return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()
    except ImportError:
        import hashlib
        return "bcrypt_unavailable:" + hashlib.sha256(plain.encode()).hexdigest()


def verify_password(plain: str, stored: str) -> bool:
    try:
        import bcrypt
        if stored.startswith("bcrypt_unavailable:"):
            import hashlib
            return stored == "bcrypt_unavailable:" + hashlib.sha256(plain.encode()).hexdigest()
        return bcrypt.checkpw(plain.encode(), stored.encode())
    except ImportError:
        import hashlib
        if stored.startswith("bcrypt_unavailable:"):
            return stored == "bcrypt_unavailable:" + hashlib.sha256(plain.encode()).hexdigest()
        return False


def generate_password(length=10) -> str:
    chars = string.ascii_letters + string.digits + "!@#$"
    return "".join(secrets.choice(chars) for _ in range(length))


# ── Login history ───────────────────────────────────────────────────
def record_login(username: str, status: str = "success"):
    conn = get_db_connection()
    conn.execute(
        "INSERT INTO login_history (username, login_time, status) VALUES (?,?,?)",
        (username, datetime.datetime.utcnow().isoformat(sep=" "), status)
    )
    conn.commit()
    conn.close()


# ── User queries ────────────────────────────────────────────────────
def get_all_users():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT u.id, u.username, u.role, u.created_at,
               (SELECT login_time FROM login_history
                WHERE username=u.username AND status='success'
                ORDER BY login_time DESC LIMIT 1) AS last_login
        FROM users u ORDER BY u.id
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_login_stats():
    conn = get_db_connection()
    total   = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    success = conn.execute("SELECT COUNT(*) FROM login_history WHERE status='success'").fetchone()[0]
    failed  = conn.execute("SELECT COUNT(*) FROM login_history WHERE status='failed'").fetchone()[0]
    history = conn.execute("SELECT COUNT(*) FROM login_history").fetchone()[0]
    conn.close()
    return {"total": total, "success": success, "failed": failed, "history": history}


def create_user(username: str, password: str, role: str = "user") -> tuple[bool, str]:
    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?,?,?)",
            (username, hash_password(password), role)
        )
        conn.commit()
        return True, "User created successfully"
    except sqlite3.IntegrityError:
        return False, f"Username '{username}' already exists"
    finally:
        conn.close()


def reset_user_password(username: str, new_password: str) -> bool:
    conn = get_db_connection()
    conn.execute(
        "UPDATE users SET password_hash=? WHERE username=?",
        (hash_password(new_password), username)
    )
    conn.commit()
    changed = conn.execute(
        "SELECT changes()"
    ).fetchone()[0]
    conn.close()
    return changed > 0


def delete_user(user_id: int) -> bool:
    conn = get_db_connection()
    conn.execute("DELETE FROM users WHERE id=?", (user_id,))
    conn.commit()
    conn.close()
    return True


# ── Session ─────────────────────────────────────────────────────────
def init_session():
    defaults = {
        "authenticated": False,
        "username": "",
        "role": "user",
        "active_page": "Overview",
        "df": None,
        "df_editable": None,
        "data_source": "",
        "fetch_error": "",
        "total_api_articles": 0,
        "sidebar_collapsed": False,
        "toast": None,
        "login_tab": "signin",
        "login_msg": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def logout_user():
    for k in ["authenticated", "username", "role", "df", "df_editable",
              "active_page", "data_source", "fetch_error", "total_api_articles"]:
        if k in ["authenticated"]:
            st.session_state[k] = False
        elif k in ["df", "df_editable"]:
            st.session_state[k] = None
        else:
            st.session_state[k] = ""
    st.session_state.active_page = "Overview"
    st.rerun()


# ── Glassmorphism Login Page ─────────────────────────────────────────
def render_login():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');
    html, body, [data-testid="stAppViewContainer"], .main { background: transparent !important; }
    [data-testid="stAppViewContainer"] {
        background: #03000f !important;
        font-family: 'Outfit', sans-serif !important;
    }
    [data-testid="stAppViewContainer"]::before {
        content: '';
        position: fixed; inset: 0; z-index: 0;
        background:
            radial-gradient(ellipse 65% 60% at 15% 15%, #4a1d96 0%, transparent 70%),
            radial-gradient(ellipse 55% 55% at 85% 85%, #7c3aed 0%, transparent 70%),
            radial-gradient(ellipse 50% 45% at 50% 50%, #1e1b4b 0%, transparent 65%);
        filter: blur(55px);
        animation: blobMove 20s ease-in-out infinite alternate;
        opacity: 0.9;
    }
    @keyframes blobMove {
        0%   { transform: translate(0,0) scale(1); }
        50%  { transform: translate(4vw,3vh) scale(1.06); }
        100% { transform: translate(-4vw,4vh) scale(0.96); }
    }
    header[data-testid="stHeader"], [data-testid="stToolbar"], footer { display:none !important; }
    .block-container {
        position: relative; z-index: 5;
        max-width: 520px !important;
        margin: 0 auto !important;
        padding: 2rem 1rem !important;
        min-height: 100vh;
        display: flex; flex-direction: column;
        justify-content: center; align-items: center;
    }
    .block-container > div { width: 100%; }

    /* Glassmorphism card wrapper */
    .login-card {
        background: rgba(255,255,255,0.06);
        backdrop-filter: blur(24px);
        -webkit-backdrop-filter: blur(24px);
        border: 1px solid rgba(255,255,255,0.15);
        border-radius: 24px;
        padding: 2.5rem 2rem;
        box-shadow: 0 8px 60px rgba(0,0,0,0.5);
        margin-bottom: 1rem;
    }
    .np-logo {
        text-align: center; margin-bottom: 1.5rem;
    }
    .np-logo .np-icon {
        font-size: 2.8rem; display: block; 
    }
    .np-logo .np-title {
        font-size: 1.8rem; font-weight: 700; color: #fff;
        letter-spacing: -0.5px; margin: 0.3rem 0 0;
        background: linear-gradient(135deg, #a78bfa, #7c3aed, #60a5fa);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .np-logo .np-sub {
        font-size: 0.75rem; color: rgba(255,255,255,0.5);
        letter-spacing: 1.5px; text-transform: uppercase; margin-top: 0.2rem;
    }
    .stTextInput > label { color: rgba(255,255,255,0.75) !important;
        font-family:'Outfit',sans-serif !important; font-size: 13px !important;
        font-weight: 500 !important;
    }
    .stTextInput input {
        background: rgba(0,0,0,0.35) !important;
        border: 1px solid rgba(255,255,255,0.15) !important;
        border-radius: 12px !important; color: #fff !important;
        font-family:'Outfit',sans-serif !important; font-size: 15px !important;
        caret-color: #a78bfa;
        box-shadow: inset 0 2px 8px rgba(0,0,0,0.25) !important;
        padding: 0.6rem 0.9rem !important;
    }
    .stTextInput input:focus {
        border-color: rgba(167,139,250,0.7) !important;
        box-shadow: 0 0 0 3px rgba(167,139,250,0.18), inset 0 2px 8px rgba(0,0,0,0.3) !important;
    }
    .stTextInput input::placeholder { color: rgba(255,255,255,0.28) !important; }
    .stFormSubmitButton button {
        width: 100% !important;
        background: linear-gradient(135deg,#7c3aed,#4f46e5) !important;
        border: none !important; border-radius: 12px !important;
        color: #fff !important; font-size: 15px !important;
        font-weight: 600 !important; font-family: 'Outfit',sans-serif !important;
        padding: 14px !important; transition: all .25s !important;
        box-shadow: 0 4px 20px rgba(124,58,237,0.4) !important;
        letter-spacing: 0.3px;
    }
    .stFormSubmitButton button:hover {
        background: linear-gradient(135deg,#8b5cf6,#6366f1) !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 30px rgba(124,58,237,0.5) !important;
    }
    .stFormSubmitButton button:active {
        background: linear-gradient(135deg,#2563eb,#4f46e5) !important;
        transform: translateY(0px) !important;
    }
    .stButton > button {
        background: rgba(255,255,255,0.07) !important;
        border: 1px solid rgba(255,255,255,0.15) !important;
        border-radius: 10px !important; color: rgba(255,255,255,0.6) !important;
        font-family:'Outfit',sans-serif !important;
        transition: all .25s !important;
    }
    .stButton > button[kind="primary"] {
        background: rgba(167,139,250,0.18) !important;
        border-color: rgba(167,139,250,0.4) !important;
        color: #c4b5fd !important; font-weight: 600 !important;
    }
    .msg-success {
        background: rgba(16,185,129,0.13); border: 1px solid rgba(16,185,129,0.35);
        border-radius: 12px; padding: 12px 15px; color: #a7f3d0;
        font-size: 14px; margin-bottom: 14px; line-height: 1.45;
    }
    .msg-error {
        background: rgba(239,68,68,0.11); border: 1px solid rgba(239,68,68,0.3);
        border-radius: 12px; padding: 12px 15px; color: #fca5a5;
        font-size: 14px; margin-bottom: 14px; line-height: 1.45;
    }
    .login-title { color:#fff; font-size:22px; font-weight:700; margin:4px 0 3px;
        font-family:'Outfit',sans-serif; }
    .login-sub { color:rgba(255,255,255,0.55); font-size:13px; margin:0 0 20px;
        font-family:'Outfit',sans-serif; }
    .admin-hint {
        text-align:center; font-size: 12px; color: rgba(255,255,255,0.4);
        margin-top: 1rem; font-family:'Outfit',sans-serif;
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="login-card">
        <div class="np-logo">
            <span class="np-icon">🌍</span>
            <div class="np-title">NewsPulse</div>
            <div class="np-sub">AI-Powered News Intelligence</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Tab switcher
    col_si, col_su = st.columns(2, gap="small")
    with col_si:
        if st.button("Sign In", key="tab_signin", use_container_width=True,
                     type="primary" if st.session_state.login_tab == "signin" else "secondary"):
            st.session_state.login_tab = "signin"
            st.session_state.login_msg = None
            st.rerun()
    with col_su:
        if st.button("Sign Up", key="tab_signup", use_container_width=True,
                     type="primary" if st.session_state.login_tab == "signup" else "secondary"):
            st.session_state.login_tab = "signup"
            st.session_state.login_msg = None
            st.rerun()

    # Alert
    if st.session_state.login_msg:
        mtype, mtext = st.session_state.login_msg
        css_cls = "msg-success" if mtype == "success" else "msg-error"
        icon = "✅" if mtype == "success" else "❌"
        st.markdown(f'<div class="{css_cls}">{icon} {mtext}</div>', unsafe_allow_html=True)

    if st.session_state.login_tab == "signin":
        st.markdown('<p class="login-title">Welcome Back</p>', unsafe_allow_html=True)
        st.markdown('<p class="login-sub">Access your NewsPulse dashboard</p>', unsafe_allow_html=True)
        with st.form("signin_form", clear_on_submit=False):
            username = st.text_input("Username", placeholder="Enter your username",
                                     label_visibility="visible", key="si_user")
            password = st.text_input("Password", placeholder="Enter your password",
                                     type="password", label_visibility="visible", key="si_pass")
            submitted = st.form_submit_button("🔐  Sign In", use_container_width=True)

        if submitted:
            u = username.strip()
            p = password
            if not u or not p:
                st.session_state.login_msg = ("error", "Please enter both username and password.")
                st.rerun()
            else:
                conn = get_db_connection()
                row = conn.execute(
                    "SELECT * FROM users WHERE username=?", (u,)
                ).fetchone()
                conn.close()
                if row and verify_password(p, row["password_hash"]):
                    record_login(u, "success")
                    st.session_state.authenticated = True
                    st.session_state.username = u
                    st.session_state.role = row["role"]
                    st.session_state.active_page = "Overview"
                    st.session_state.login_msg = None
                    st.rerun()
                else:
                    if row:
                        record_login(u, "failed")
                    st.session_state.login_msg = (
                        "error", "Incorrect username or password.")
                    st.rerun()
    else:
        st.markdown('<p class="login-title">Create Account</p>', unsafe_allow_html=True)
        st.markdown('<p class="login-sub">Join NewsPulse analytics today</p>', unsafe_allow_html=True)
        with st.form("signup_form", clear_on_submit=True):
            username = st.text_input("Username", placeholder="Choose a username",
                                     label_visibility="visible", key="su_user")
            password = st.text_input("Password", placeholder="Create a password",
                                     type="password", label_visibility="visible", key="su_pass")
            submitted = st.form_submit_button("🚀  Register Now", use_container_width=True)

        if submitted:
            u = username.strip()
            p = password
            if not u or not p:
                st.session_state.login_msg = ("error", "Username and password are required.")
                st.rerun()
            elif len(p) < 4:
                st.session_state.login_msg = ("error", "Password must be at least 4 characters.")
                st.rerun()
            else:
                ok, msg = create_user(u, p, role="user")
                if ok:
                    st.session_state.login_msg = ("success", f"Account created for <b>{u}</b>! You can now sign in.")
                    st.session_state.login_tab = "signin"
                else:
                    st.session_state.login_msg = ("error", msg)
                st.rerun()

    st.markdown('<p class="admin-hint">Admin credentials: admin / admin123</p>', unsafe_allow_html=True)
