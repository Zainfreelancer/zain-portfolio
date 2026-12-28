import os
import io
import base64
import subprocess
import sys
import uuid
import secrets
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo



import streamlit as st




from PIL import Image
import requests
from supabase import create_client, Client
from astronomy import Observer, SearchRiseSet, Direction, Body, Time

from langchain_core.tools import tool
from langchain_core.messages import RemoveMessage
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg_pool import ConnectionPool
from youngjin_langchain_tools import StreamlitLanggraphHandler

# --- PAKISTAN STANDARD TIME (UTC+5) ---
PKT = timezone(timedelta(hours=5))

def now_pkt():
    """Current time in Pakistan Standard Time."""
    return datetime.now(PKT)

def get_user_timezone():
    try:
        timezone_name = st.context.timezone

        if timezone_name:
            return ZoneInfo(timezone_name), timezone_name

    except Exception:
        pass

    # Fallback to Pakistan time
    return ZoneInfo("Asia/Karachi"), "Asia/Karachi"

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="CraftGPT Agent",
    page_icon="logo.svg",
    layout="centered"
)

# --- SHARE CONFIG ---
SHARE_BASE_URL = "https://craftgpt-agent.streamlit.app"

# --- META AI-INSPIRED GLOBAL CSS ---
st.markdown("""
    <style>
        .stApp {
            background-color: #08090D !important;
            color: #C4C7D0 !important;
        }
        html, body, [class*="css"] {
            font-family: Inter, -apple-system, BlinkMacSystemFont,
                 "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            font-size: 15px;
            -webkit-font-smoothing: antialiased;
        }
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header {background: transparent !important;}

        h1 {
            background: linear-gradient(90deg, #A78BFA, #F472B6, #60A5FA);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-weight: 700 !important;
            letter-spacing: -0.5px;
        }
        section[data-testid="stSidebar"] {
            background-color: #0a0a0a !important;
            border-right: 1px solid #1a1a1a;
        }
        section[data-testid="stSidebar"] * { color: #E3E3E3 !important; }

        /* --- SLEEK SIDEBAR FIX --- */
        section[data-testid="stSidebar"] .stButton > button {
            font-size: 13px !important;
            padding: 4px 10px !important;
            color: #aaa !important;
            font-weight: 400 !important;
            height: auto !important;
            min-height: 30px !important;
            border: none !important;
            margin-bottom: -5px !important;
        }
        section[data-testid="stSidebar"] .stButton > button:hover {
            color: #fff !important;
            background-color: #1a1a1a !important;
        }

        .stChatInput {
            background-color: #141414 !important;
            border: 1px solid #262626 !important;
            border-radius: 26px !important;
        }
        .stChatInput textarea {
            background-color: transparent !important;
            color: #E3E3E3 !important;
            padding: 12px 18px !important;
            font-size: 15px !important;
        }
        .stChatInput textarea::placeholder { color: #666 !important; }

        

        [data-testid="stChatMessage"] {
            background-color: transparent !important;
            padding: 6px 0 !important;
        }
        [data-testid="stChatMessage"] p {
            color: #C4C7D0 !important;
            font-size: 15px !important;
            line-height: 1.7 !important;
            font-weight: 400 !important;
        }

        .stDownloadButton > button {
            background-color: transparent !important;
            color: #777 !important;
            border: none !important;
            border-radius: 8px !important;
            padding: 4px 10px !important;
            font-size: 13px !important;
        }
        .stDownloadButton > button:hover {
            color: #E3E3E3 !important;
            background-color: #1a1a1a !important;
        }

        .stTextInput input, .stTextArea textarea {
            background-color: #141414 !important;
            color: #E3E3E3 !important;
            border: 1px solid #262626 !important;
            border-radius: 10px !important;
        }
        div[data-baseweb="select"] > div {
            background-color: #141414 !important;
            border: 1px solid #262626 !important;
            border-radius: 10px !important;
        }
        .stTabs [data-baseweb="tab"] { color: #888 !important; }
        .stTabs [aria-selected="true"] { color: #E3E3E3 !important; }
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            border-bottom: 1px solid #1f1f1f;
        }
        hr { border-color: #1f1f1f !important; }
        ::-webkit-scrollbar { width: 8px; height: 8px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: #222; border-radius: 4px; }
        ::-webkit-scrollbar-thumb:hover { background: #333; }

        .model-badge {
            display: inline-block;
            background: #141414;
            color: #aaa;
            padding: 6px 14px;
            border-radius: 20px;
            font-size: 12px;
            border: 1px solid #262626;
        }

        .sb-label {
            font-size: 11px;
            color: #666 !important;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin: 16px 0 6px 4px;
            font-weight: 600;
        }
        .account-chip {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 10px 12px;
            border-radius: 12px;
            background: #141414;
            border: 1px solid #1f1f1f;
            color: #E3E3E3;
            font-size: 14px;
            margin-top: 8px;
        }
        .account-avatar {
            width: 28px; height: 28px;
            border-radius: 50%;
            background: linear-gradient(135deg, #A78BFA, #F472B6);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 13px;
            font-weight: 700;
            color: #fff;
            flex-shrink: 0;
        }
        .sb-divider {
            height: 1px;
            background: #1f1f1f;
            margin: 12px 0;
        }

        .share-url-box {
            background: #141414;
            border: 1px solid #262626;
            border-radius: 10px;
            padding: 12px 14px;
            color: #E3E3E3;
            font-family: monospace;
            font-size: 13px;
            word-break: break-all;
            margin: 8px 0;
        }
        .shared-banner {
            background: #141414;
            border: 1px solid #262626;
            border-radius: 12px;
            padding: 12px 16px;
            color: #aaa;
            font-size: 13px;
            margin-bottom: 16px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        .pkt-clock {
            text-align: center;
            color: #777;
            font-size: 13px;
            margin-top: -14px;
            margin-bottom: 14px;
        }
        /* Desktop: hide until hover */
div[data-testid="stChatMessage"]:has(.user-message-marker) iframe,
div[data-testid="stChatMessage"]:has(.user-message-marker) div[data-testid="stButton"] {
    opacity: 0 !important;
    pointer-events: none !important;
    transition: opacity 0.18s ease !important;
}

/* Desktop: reveal on hover */
div[data-testid="stChatMessage"]:has(.user-message-marker):hover iframe,
div[data-testid="stChatMessage"]:has(.user-message-marker):hover div[data-testid="stButton"] {
    opacity: 1 !important;
    pointer-events: auto !important;
}

/* Touch devices: always visible */
@media (hover: none), (pointer: coarse) {
    div[data-testid="stChatMessage"]:has(.user-message-marker) iframe,
    div[data-testid="stChatMessage"]:has(.user-message-marker) div[data-testid="stButton"] {
        opacity: 1 !important;
        pointer-events: auto !important;
        visibility: visible !important;
    }
}

/* Temporary Chat — top-right, below Streamlit toolbar */
div[class*="st-key-temporary_chat_toggle"] {
    position: fixed !important;
    top: 4.5rem !important;
    right: 1.5rem !important;
    z-index: 99999 !important;
    pointer-events: auto !important;
}

div[class*="st-key-temporary_chat_toggle"] button {
    width: 44px !important;
    height: 44px !important;
    min-height: 44px !important;
    padding: 0 !important;
    border-radius: 50% !important;
    font-size: 21px !important;
    background: #14141c !important;
    border: 1px solid #34314D !important;
    pointer-events: auto !important;
}
/* --- DEEPTHINK POSITION --- */
div[class*="st-key-deepthink_enabled"] {
    position: fixed !important;
    bottom: 5.15rem !important;
    right: calc(50% - 420px) !important;
    z-index: 100000 !important;
    width: auto !important;
    background: transparent !important;
}

div[class*="st-key-deepthink_enabled"] label {
    font-size: 12px !important;
    white-space: nowrap !important;
}

div[class*="st-key-deepthink_enabled"] [data-testid="stToggle"] {
    transform: scale(0.85);
}

        

    </style>
""", unsafe_allow_html=True)

# --- SPARKLE AVATAR ---
SPARKLE_AVATAR = (
    "data:image/svg+xml;utf8,"
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'>"
    "<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
    "<stop offset='0' stop-color='%23A78BFA'/>"
    "<stop offset='0.5' stop-color='%23F472B6'/>"
    "<stop offset='1' stop-color='%2360A5FA'/>"
    "</linearGradient></defs>"
    "<path fill='url(%23g)' d='M16 3l1.8 8.2L26 13l-8.2 1.8L16 23l-1.8-8.2L6 13l8.2-1.8z'/>"
    "<circle fill='url(%23g)' cx='25' cy='6' r='2'/>"
    "<circle fill='url(%23g)' cx='6' cy='24' r='2'/>"
    "</svg>"
)

if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0
if "message_feedback" not in st.session_state:
    st.session_state.message_feedback = {}
if "regenerate_request" not in st.session_state:
    st.session_state.regenerate_request = None
if "stop_generation" not in st.session_state:
    st.session_state.stop_generation = False
if "temporary_chat" not in st.session_state:
    st.session_state.temporary_chat = False
if "temporary_thread_id" not in st.session_state:
    st.session_state.temporary_thread_id = None

if "temporary_messages" not in st.session_state:
    st.session_state.temporary_messages = []

# --- API KEYS ---
OPENROUTER_KEY = st.secrets.get("OPENROUTER_API_KEY") or os.getenv("OPENROUTER_API_KEY")
GROQ_KEY       = st.secrets.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY")
TAVILY_KEY     = st.secrets.get("TAVILY_API_KEY") or os.getenv("TAVILY_API_KEY")
FIRECRAWL_KEY  = st.secrets.get("FIRECRAWL_API_KEY") or os.getenv("FIRECRAWL_API_KEY")
IPGEO_SECRET = st.secrets.get("IPGEOLOCATION_API_KEY")
IPGEO_ENV = os.getenv("IPGEOLOCATION_API_KEY")
IPGEO_KEY = IPGEO_SECRET or IPGEO_ENV
HUGGINGFACE_KEY = st.secrets.get("HUGGINGFACE_API_KEY") or os.getenv("HUGGINGFACE_API_KEY")
SUPABASE_URL   = st.secrets.get("SUPABASE_URL") or os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = st.secrets.get("SUPABASE_ANON_KEY") or os.getenv("SUPABASE_ANON_KEY")
SUPABASE_DB_URL = st.secrets.get("SUPABASE_DB_URL") or os.getenv("SUPABASE_DB_URL")
SERPER_KEY = st.secrets.get("SERPER_API_KEY") or os.getenv("SERPER_API_KEY")
CLOUDFLARE_API_TOKEN = st.secrets.get("CLOUDFLARE_API_TOKEN") or os.getenv("CLOUDFLARE_API_TOKEN")
CLOUDFLARE_ACCOUNT_ID = st.secrets.get("CLOUDFLARE_ACCOUNT_ID") or os.getenv("CLOUDFLARE_ACCOUNT_ID")


def search_web(query):
    if not TAVILY_KEY:
        return "Web search unavailable: Tavily API key is missing."

    try:
        response = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": TAVILY_KEY,
                "query": query,
                "search_depth": "basic",
                "max_results": 5
            },
            timeout=20
        )

        response.raise_for_status()
        data = response.json()

        results = data.get("results", [])

        if not results:
            return "No relevant search results found."

        return "\n\n".join(
            f"Title: {item.get('title', '')}\n"
            f"URL: {item.get('url', '')}\n"
            f"Content: {item.get('content', '')}"
            for item in results
        )

    except Exception as exc:
        return f"Web search failed: {exc}"


def test_cloudflare():
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{CLOUDFLARE_ACCOUNT_ID}/ai/v1/chat/completions"
    )

    headers = {
        "Authorization": f"Bearer {CLOUDFLARE_API_TOKEN}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": "@cf/openai/gpt-oss-20b",
        "messages": [
            {"role": "user", "content": "Reply exactly: CraftGPT Cloudflare connected!"}
        ],
    }

    try:
        response = requests.post(
            url, headers=headers, json=payload, timeout=60
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"Cloudflare test failed: {e}"

# --- TEMPORARY CLOUDFLARE TEST ---
if st.button("Test Cloudflare AI"):
    with st.spinner("Testing Cloudflare..."):
        result = test_cloudflare()

    if "CraftGPT Cloudflare connected!" in result:
        st.success(result)
    else:
        st.error(result)


# --- WORKSPACE ---
WORKSPACE = "agent_workspace"
os.makedirs(WORKSPACE, exist_ok=True)

# --- CHECKPOINTER ---
@st.cache_resource
def get_checkpointer():
    try:
        pool = ConnectionPool(
            SUPABASE_DB_URL,
            max_size=5,
            max_idle=300.0,
            kwargs={"autocommit": True, "prepare_threshold": 0},
        )
        checkpointer = PostgresSaver(pool)
        checkpointer.setup()
        return checkpointer
    except Exception as e:
        st.error(f"Checkpointer failed to initialize: {e}")
        return None

checkpointer = get_checkpointer()

# --- SUPABASE CLIENT ---
@st.cache_resource
def init_supabase() -> Client:
    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        return None
    return create_client(SUPABASE_URL, SUPABASE_ANON_KEY)

supabase = init_supabase()

# --- PRIVATE EXAM HISTORY CLIENT ---
SUPABASE_SERVICE_ROLE_KEY = (
    st.secrets.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
)

@st.cache_resource
def init_exam_history_supabase():
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        return None

    return create_client(
        SUPABASE_URL,
        SUPABASE_SERVICE_ROLE_KEY
    )

exam_history_supabase = init_exam_history_supabase()


# --- PASSWORD HASHING ---
import bcrypt
import secrets as pysecrets
import hashlib

def hash_pwd(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def check_pwd(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except Exception:
        return False

# ============================================================
# PERSISTENT LOGIN — SESSION TOKEN HELPERS
# ============================================================

def generate_session_token():
    """Generate a secure random authentication token."""
    return pysecrets.token_urlsafe(32)


def hash_session_token(token):
    """Hash a session token before database storage."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# ============================================================
# PERSISTENT LOGIN — SESSION DATABASE FUNCTIONS
# ============================================================

def create_auth_session(user_id: str, days: int = 30):
    if not exam_history_supabase or not user_id:
        return None

    try:
        token = generate_session_token()
        token_hash = hash_session_token(token)
        expires_at = datetime.now(timezone.utc) + timedelta(days=days)

        exam_history_supabase.table("auth_sessions").insert({
            "user_id": user_id,
            "token_hash": token_hash,
            "expires_at": expires_at.isoformat()
        }).execute()

        return token

    except Exception as e:
        print(f"Auth session creation failed: {e}")
        return None


def validate_auth_session(token: str):
    if not exam_history_supabase or not token:
        return None

    try:
        token_hash = hash_session_token(token)

        result = (
            exam_history_supabase.table("auth_sessions")
            .select("user_id, expires_at")
            .eq("token_hash", token_hash)
            .limit(1)
            .execute()
        )

        if not result.data:
            return None

        session = result.data[0]
        expiry_value = session["expires_at"]

        if isinstance(expiry_value, str):
            expiry = datetime.fromisoformat(
                expiry_value.replace("Z", "+00:00")
            )
        else:
            expiry = expiry_value

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        if expiry <= datetime.now(timezone.utc):
            revoke_auth_session(token)
            return None

        profile = (
            exam_history_supabase.table("profiles")
            .select("id, username")
            .eq("id", session["user_id"])
            .limit(1)
            .execute()
        )

        return profile.data[0] if profile.data else None

    except Exception as e:
        print(f"Auth session validation failed: {e}")
        return None


def revoke_auth_session(token: str):
    if not exam_history_supabase or not token:
        return False

    try:
        token_hash = hash_session_token(token)

        (
            exam_history_supabase.table("auth_sessions")
            .delete()
            .eq("token_hash", token_hash)
            .execute()
        )

        return True

    except Exception as e:
        print(f"Auth session revocation failed: {e}")
        return False



# --- AUTH FUNCTIONS ---
def sign_up(username: str, password: str, email: str = ""):
    username = username.strip().lower()
    email = email.strip().lower()
    if not username or not password:
        return False, "Fill in all fields."
    if " " in username:
        return False, "Username cannot contain spaces."
    if len(username) < 3:
        return False, "Username must be 3+ characters."
    if len(password) < 6:
        return False, "Password must be 6+ characters."
    try:
        existing = supabase.table("profiles").select("id").eq("username", username).execute()
        if existing.data:
            return False, "Username already taken."
        recovery = "-".join(pysecrets.token_hex(2).upper() for _ in range(3))
        recovery_hash = bcrypt.hashpw(recovery.encode(), bcrypt.gensalt()).decode()
        payload = {
            "username": username,
            "password_hash": hash_pwd(password),
            "recovery_hash": recovery_hash,
        }
        if email:
            payload["email"] = email
        result = supabase.table("profiles").insert(payload).execute()
        if result.data:
            return True, recovery
        return False, "Signup failed."
    except Exception as e:
        return False, f"Error: {e}"


def log_in(username: str, password: str):
    username = username.strip().lower()
    try:
        res = supabase.table("profiles").select("id, username, password_hash").eq("username", username).execute()
        if not res.data:
            return None
        user = res.data[0]
        if not user.get("password_hash"):
            return None
        if check_pwd(password, user["password_hash"]):
            return {"id": user["id"], "username": user["username"]}
        return None
    except Exception:
        return None


def reset_password(username: str, recovery_code: str, new_password: str):
    username = username.strip().lower()
    if len(new_password) < 6:
        return False, "Password must be 6+ characters."
    try:
        res = supabase.table("profiles").select("id, recovery_hash").eq("username", username).execute()
        if not res.data:
            return False, "Username not found."
        user = res.data[0]
        if not user.get("recovery_hash"):
            return False, "No recovery code set for this account."
        if not check_pwd(recovery_code.strip().upper(), user["recovery_hash"]):
            return False, "Invalid recovery code."
        supabase.table("profiles").update({
            "password_hash": hash_pwd(new_password)
        }).eq("id", user["id"]).execute()
        return True, "Password updated!"
    except Exception as e:
        return False, f"Error: {e}"

# ============================================================
# PUBLIC SHARE VIEW — checked BEFORE auth gate
# ============================================================
share_token = st.query_params.get("share")
if share_token and supabase:
    try:
        row = supabase.table("shared_chats").select("session_id, user_id") \
            .eq("share_token", share_token).execute().data
        if row:
            sid = row[0]["session_id"]
            msgs = supabase.table("chat_messages").select("role, content, image_base64") \
                .eq("session_id", sid).order("created_at").execute().data

            st.markdown(
                "<div class='shared-banner'>"
                "<span>📎 This is a shared chat — read only</span>"
                "<span>Powered by CraftGPT</span>"
                "</div>",
                unsafe_allow_html=True,
            )
            st.title("CraftGPT Agent")

            for m in msgs or []:
                avatar = SPARKLE_AVATAR if m["role"] == "assistant" else "👤"
                with st.chat_message(m["role"], avatar=avatar):
                    if m.get("image_base64"):
                        st.markdown(f'<img src="data:image/jpeg;base64,{m["image_base64"]}" style="max-width: 300px; border-radius: 10px; margin-bottom: 10px;">', unsafe_allow_html=True)
                    st.write(m["content"])

            st.markdown(
                "<div style='text-align:center;color:#666;margin-top:40px;"
                "font-size:13px;'>Shared with CraftGPT</div>",
                unsafe_allow_html=True,
            )
            st.stop()
        else:
            st.warning("This shared chat link is invalid or has been deleted.")
            st.stop()
    except Exception as e:
        st.error(f"Could not load shared chat: {e}")
        st.stop()

# ============================================================
# AUTH GATE
# ============================================================
if "user" not in st.session_state:
    st.session_state.user = None
if "is_guest" not in st.session_state:
    st.session_state.is_guest = False
if "show_reset" not in st.session_state:
    st.session_state.show_reset = False
if "show_search" not in st.session_state:
    st.session_state.show_search = False
if "show_media" not in st.session_state:
    st.session_state.show_media = False
if "show_share_modal" not in st.session_state:
    st.session_state.show_share_modal = False

if "guest_messages" not in st.session_state:
    st.session_state.guest_messages = []
if "guest_thread_id" not in st.session_state:
    st.session_state.guest_thread_id = str(uuid.uuid4())

if st.session_state.user is None and not st.session_state.is_guest:
    st.title("CraftGPT Agent")
    st.markdown("### Welcome")

    if not supabase:
        st.error("Supabase not configured. Check secrets.")
        st.stop()

    # --- FORGOT PASSWORD ---
    if st.session_state.show_reset:
        st.markdown("#### Reset Your Password")
        with st.form("reset_form"):
            r_user = st.text_input("Username")
            r_code = st.text_input("Recovery code", placeholder="XXXX-XXXX-XXXX")
            r_new1 = st.text_input("New password", type="password")
            r_new2 = st.text_input("Confirm new password", type="password")
            c1, c2 = st.columns(2)
            with c1:
                do_reset = st.form_submit_button("Reset Password", use_container_width=True)
            with c2:
                back = st.form_submit_button("← Back to Login", use_container_width=True)
            if do_reset:
                if r_new1 != r_new2:
                    st.error("Passwords don't match.")
                else:
                    ok, msg = reset_password(r_user, r_code, r_new1)
                    if ok:
                        st.success(msg + " You can now log in.")
                        st.session_state.show_reset = False
                    else:
                        st.error(msg)
            if back:
                st.session_state.show_reset = False
                st.rerun()
        st.stop()

    tab_login, tab_signup = st.tabs(["Login", "Sign Up"])

    
    with tab_login:
        with st.form("login_form"):
            login_user = st.text_input("Username", placeholder="yourname")
            login_pwd = st.text_input("Password", type="password")

            if st.form_submit_button("Login", use_container_width=True):
                user = log_in(login_user, login_pwd)

                if user:
                    st.session_state.user = user
                    st.session_state.is_guest = False
                    st.session_state.guest_messages = []
                    st.session_state.active_session_id = None
                    st.rerun()
                else:
                    st.error("Invalid username or password.")

    with tab_signup:
        with st.form("signup_form"):
            new_user = st.text_input("Choose username", placeholder="yourname")
            new_email = st.text_input("Email (optional)", placeholder="you@example.com")
            new_pwd = st.text_input("Password (min 6 chars)", type="password")
            new_pwd2 = st.text_input("Confirm password", type="password")

            if st.form_submit_button("Create account", use_container_width=True):
                if new_pwd != new_pwd2:
                    st.error("Passwords don't match.")
                else:
                    ok, result = sign_up(new_user, new_pwd, new_email)

                    if ok:
                        st.success("Account created!")
                        st.warning(
                            f"### SAVE THIS RECOVERY CODE\n\n"
                            f"## `{result}`\n\n"
                            "**Write it down right now.** You'll need it if you forget your password."
                        )

                        user = log_in(new_user, new_pwd)

                        if user:
                            st.session_state.user = user
                            st.session_state.is_guest = False
                            st.session_state.guest_messages = []
                            st.session_state.active_session_id = None
                            st.rerun()
                    else:
                        st.error(result)


    st.divider()
    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("Forgot Password", use_container_width=True):
            st.session_state.show_reset = True
            st.rerun()
    with col_b:
        if st.button("Continue as Guest", use_container_width=True):
            st.session_state.is_guest = True
            st.session_state.user = None
            st.rerun()
    st.stop()

# --- AUTH SUCCESS PATH ---
is_guest = st.session_state.is_guest
user_id = st.session_state.user["id"] if st.session_state.user else None
user_name = st.session_state.user["username"] if st.session_state.user else "guest"

# --- DATABASE HELPERS ---
def load_sessions():
    if is_guest or not user_id:
        return []

    try:
        rows = supabase.table("chat_sessions").select("*") \
            .eq("user_id", user_id).order(
                "created_at", desc=True
            ).execute().data or []

        return sorted(
            rows,
            key=lambda s: bool(s.get("is_pinned", False)),
            reverse=True
        )
    except Exception:
        return []

def save_message(sid, role, content, image_base64=None):
    if is_guest or not user_id or not sid:
        return

    try:
        payload = {
            "session_id": sid,
            "user_id": user_id,
            "role": role,
            "content": content
        }

        if image_base64:
            payload["image_base64"] = image_base64

        supabase.table("chat_messages").insert(payload).execute()

    except Exception as e:
        st.error(f"Message saving failed: {e}")

def update_session_title(sid, new_title):
    if is_guest or not user_id or not sid: return
    try:
        supabase.table("chat_sessions").update(
            {"session_name": new_title}
        ).eq("id", sid).eq("user_id", user_id).execute()
    except Exception:
        pass

def set_session_pinned(sid, pinned):
    if is_guest or not user_id or not sid:
        return False

    try:
        supabase.table("chat_sessions").update(
            {"is_pinned": pinned}
        ).eq("id", sid).eq("user_id", user_id).execute()
        return True
    except Exception as e:
        st.error(f"Pin failed: {e}")
        return False
    
    # --- SESSION HELPERS ---

def create_session(title="New Chat"):
    if is_guest or not user_id:
        return None

    try:
        result = supabase.table("chat_sessions").insert({
            "user_id": user_id,
            "session_name": title
        }).execute()

        return result.data[0] if result.data else None

    except Exception as e:
        st.error(f"Session creation failed: {e}")
        return None


def load_messages(session_id):
    if is_guest or not user_id or not session_id:
        return []

    try:
        result = supabase.table("chat_messages").select("*") \
            .eq("session_id", session_id) \
            .eq("user_id", user_id) \
            .order("created_at", desc=False) \
            .execute()

        return result.data or []

    except Exception as e:
        st.error(f"Message loading failed: {e}")
        return []


def delete_session(session_id):
    if is_guest or not user_id or not session_id:
        return False

    try:
        # Verify this chat belongs to the logged-in user
        session = supabase.table("chat_sessions").select("id") \
            .eq("id", session_id) \
            .eq("user_id", user_id) \
            .execute()

        if not session.data:
            return False

        # Delete only this user's messages
        supabase.table("chat_messages").delete() \
            .eq("session_id", session_id) \
            .eq("user_id", user_id).execute()

        # Delete the chat
        supabase.table("chat_sessions").delete() \
            .eq("id", session_id) \
            .eq("user_id", user_id).execute()

        return True

    except Exception as e:
        st.error(f"Session deletion failed: {e}")
        return False

def generate_session_title(first_message: str) -> str:
    try:
        model = ChatOpenAI(
            model="openai/gpt-oss-20b",
            base_url="https://api.groq.com/openai/v1",
            api_key=GROQ_KEY,
            temperature=0.3,
            max_tokens=20,
        )
        resp = model.invoke(
            "Generate a concise 3-5 word title for this conversation. "
            "Return ONLY the title. No quotes, no trailing punctuation.\n\n"
            f"First user message: {first_message[:500]}"
        )
        title = resp.content.strip().strip('"').strip("'").rstrip(".")
        return title[:60] or first_message.strip()[:30] or "New Chat"
    except Exception:
        return first_message.strip()[:30] or "New Chat"

# --- SHARE HELPERS ---
def generate_share_token():
    return pysecrets.token_urlsafe(32)

def get_share_link(sid):
    if is_guest or not user_id or not sid: return None
    try:
        r = supabase.table("shared_chats").select("share_token") \
            .eq("session_id", sid).eq("user_id", user_id).execute().data
        return r[0]["share_token"] if r else None
    except Exception:
        return None

def create_share_link(sid):
    if is_guest or not user_id or not sid:
        return None, "Not logged in or no active session."
    existing = get_share_link(sid)
    if existing:
        return existing, None
    try:
        token = generate_share_token()
        resp = supabase.table("shared_chats").insert({
            "session_id": sid, "user_id": user_id, "share_token": token
        }).execute()
        if not resp.data:
            return None, "Insert returned no data."
        return token, None
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

def delete_share_link(sid):
    if is_guest or not user_id or not sid: return
    try:
        supabase.table("shared_chats").delete() \
            .eq("session_id", sid).eq("user_id", user_id).execute()
    except Exception:
        pass

def _run_suggestion(text):
    st.session_state.suggested_prompt = text
    st.rerun()

# --- MESSAGE EDIT STATE ---
if "editing_message" not in st.session_state:
    st.session_state.editing_message = None

if "edit_request" not in st.session_state:
    st.session_state.edit_request = None

# --- SESSION BOOTSTRAP ---
if is_guest:
    st.session_state.active_session_id = None
else:
    current_sid = st.session_state.get("active_session_id")
    sessions = load_sessions()
    session_ids = [s["id"] for s in sessions]

    if current_sid not in session_ids:
        if sessions:
            st.session_state.active_session_id = sessions[0]["id"]
        else:
            new = create_session("New Chat")
            st.session_state.active_session_id = new["id"] if new else None

# --- TOOL FUNCTIONS ---
def serper_search(query):
    if not SERPER_KEY:
        return "Serper search unavailable. API key missing."

    try:
        r = requests.post(
            "https://google.serper.dev/search",
            headers={
                "X-API-KEY": SERPER_KEY,
                "Content-Type": "application/json"
            },
            json={
                "q": query,
                "num": 5
            },
            timeout=15
        )

        r.raise_for_status()
        data = r.json()
        
        out = []

        if data.get("answerBox"):
            answer = data["answerBox"].get("answer") or data["answerBox"].get("snippet")
            if answer:
                out.append(f"**Answer:** {answer}\n")

        for i, item in enumerate(data.get("organic", [])[:5], 1):
            out.append(
                f"{i}. **{item.get('title', '')}**\n"
                f"   {item.get('snippet', '')}\n"
                f"   Source: {item.get('link', '')}\n"
            )

        return "\n".join(out) or "No search results."

    except Exception as e:
        return f"Serper search failed: {e}"





def tavily_search(query):
    if not TAVILY_KEY: return "Search unavailable."
    try:
        r = requests.post("https://api.tavily.com/search", headers={"Authorization": f"Bearer {TAVILY_KEY}"},
            json={"query": query, "search_depth": "advanced", "max_results": 5, "include_answer": True}, timeout=15)
        r.raise_for_status(); data = r.json(); out = []
        if data.get("answer"): out.append(f"**Answer:** {data['answer']}\n")
        for i, x in enumerate(data.get("results", [])[:5], 1):
            out.append(f"{i}. **{x.get('title','')}**\n   {x.get('content','')[:300]}...\n   Source: {x.get('url','')}\n")
        return "\n".join(out) or "No results."
    except Exception as e: return f"Search failed: {e}"


def firecrawl_search(query):
    """Search the web and retrieve page content using Firecrawl V2."""

    if not FIRECRAWL_KEY:
        return "Firecrawl unavailable: API key missing."

    try:
        r = requests.post(
            "https://api.firecrawl.dev/v2/search",
            headers={
                "Authorization": f"Bearer {FIRECRAWL_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "query": query,
                "limit": 3,
                "scrapeOptions": {
                    "formats": ["markdown"]
                },
            },
            timeout=35,
        )

        r.raise_for_status()
        payload = r.json()

        if not payload.get("success", False):
            return "Firecrawl search failed: API reported unsuccessful request."

        results = payload.get("data", [])

        if isinstance(results, dict):
            results = results.get("web", [])

        out = []

        for i, item in enumerate(results[:3], 1):
            title = item.get("title", "Untitled source")
            url = item.get("url", "")
            content = (
                item.get("markdown")
                or item.get("description")
                or "No readable content retrieved."
            )

            metadata = item.get("metadata") or {}
            page_status = metadata.get("statusCode", "Unknown")
            published = (
                metadata.get("publishedTime")
                or metadata.get("published_time")
                or metadata.get("date")
                or "Not provided"
            )

            out.append(
                f"SOURCE {i}: {title}\n"
                f"URL: {url}\n"
                f"Page status: {page_status}\n"
                f"Publication date: {published}\n"
                f"Retrieved content:\n{content[:3500]}\n"
            )

        return "\n".join(out) if out else "No Firecrawl results."

    except requests.HTTPError as e:
        status = e.response.status_code if e.response is not None else "Unknown"
        details = e.response.text[:500] if e.response is not None else str(e)
        return f"Firecrawl HTTP error ({status}): {details}"

    except Exception as e:
        return f"Firecrawl search failed: {type(e).__name__}: {e}"





def get_astronomy(location="Islamabad,PK"):
    if not IPGEO_KEY:
        return "Astronomy unavailable: API key is missing."

    try:
        today = now_pkt().strftime("%Y-%m-%d")

        r = requests.get(
            "https://api.ipgeolocation.io/v3/astronomy",
            params={
                "apiKey": IPGEO_KEY,
                "location": location,
                "date": today,
            },
            timeout=15,
        )

        if r.status_code != 200:
            try:
                error_data = r.json()
                error_message = str(
                    error_data.get("message")
                    or error_data.get("error")
                    or "Unknown API error"
                )
            except ValueError:
                error_message = "Could not read API error response."

            error_message = error_message.replace(IPGEO_KEY, "[REDACTED]")

            return (
                f"IPGeolocation API Error {r.status_code}: "
                f"{error_message}"
            )

        data = r.json()
        
        
        astro = data.get("astronomy", {})

        out = []

        for key, label in [
            ("sunrise", "Sunrise"),
            ("sunset", "Sunset"),
            ("solar_noon", "Solar Noon"),
            ("day_length", "Day Length"),
            ("moonrise", "Moonrise"),
            ("moonset", "Moonset"),
            ("moon_phase", "Moon Phase"),
            ("moon_illumination_percentage", "Moon Illumination"),
        ]:
            value = astro.get(key)
            if value is not None:
                if key == "moon_phase":
                    value = str(value).replace("_", " ").title()

                if key == "moon_illumination_percentage":
                    value = f"{value}%"

                out.append(f"- **{label}:** {value}")

        return "\n".join(out) or "No astronomy data."


        

        for k, label in [
            ("sunrise", "Sunrise"),
            ("sunset", "Sunset"),
            ("solar_noon", "Solar Noon"),
            ("day_length", "Day Length"),
        ]:
            if sun.get(k):
                out.append(f"{label}: {sun[k]}")

        for k, label in [
            ("moonrise", "Moonrise"),
            ("moonset", "Moonset"),
            ("phase", "Moon Phase"),
        ]:
            if moon.get(k):
                out.append(f"{label}: {moon[k]}")

        return "\n".join(out) or "No astronomy data."

    except Exception as e:
        return f"Astronomy failed: {type(e).__name__}"



def get_planet_riseset(planet_name):
    try:
        observer = Observer(33.6844, 73.0479, 0)

        pmap = {
            "mercury": Body.Mercury,
            "venus": Body.Venus,
            "mars": Body.Mars,
            "jupiter": Body.Jupiter,
            "saturn": Body.Saturn,
            "uranus": Body.Uranus,
            "neptune": Body.Neptune,
        }

        key = planet_name.lower().strip()

        if key not in pmap:
            return f"Planet '{planet_name}' not supported."

        body = pmap[key]

        # Convert Pakistan time to UTC for Astronomy Engine.
        now = now_pkt()
        utc_now = now.astimezone(timezone.utc)

        start_time = Time.Make(
            utc_now.year,
            utc_now.month,
            utc_now.day,
            utc_now.hour,
            utc_now.minute,
            utc_now.second + utc_now.microsecond / 1000000,
        )

        rise = SearchRiseSet(
            body, observer, Direction.Rise, start_time, 1
        )

        set_t = SearchRiseSet(
            body, observer, Direction.Set, start_time, 1
        )

        out = [
            f"**{planet_name.capitalize()} rise/set — Islamabad "
            f"({now.strftime('%Y-%m-%d')} PKT):**"
        ]

        if rise:
            rise_pkt = rise.Utc().replace(
                tzinfo=timezone.utc
            ).astimezone(now.tzinfo)

            out.append(f"• Rise: {rise_pkt.strftime('%H:%M')} PKT")
        else:
            out.append("• Rise: No event found in the next 24 hours.")

        if set_t:
            set_pkt = set_t.Utc().replace(
                tzinfo=timezone.utc
            ).astimezone(now.tzinfo)

            out.append(f"• Set: {set_pkt.strftime('%H:%M')} PKT")
        else:
            out.append("• Set: No event found in the next 24 hours.")

        return "\n".join(out)

    except Exception as e:
        return f"Planet calculation failed: {e}"

# --- CODE EXECUTION TOOL ---
@tool
def run_python(code: str) -> str:
    """Execute Python code in a restricted subprocess and return stdout/stderr."""
    import tempfile
    temp_file = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_file = f.name
        result = subprocess.run([sys.executable, temp_file], capture_output=True, text=True, timeout=20)
        return f"Success:\n{result.stdout}" if result.returncode == 0 else f"Error:\n{result.stderr}"
    except subprocess.TimeoutExpired:
        return "Execution timed out after 20 seconds."
    except Exception as e:
        return f"Execution failed: {e}"
    finally:
        if temp_file and os.path.exists(temp_file):
            try: os.unlink(temp_file)
            except Exception: pass

# --- FILE SYSTEM TOOLS ---
@tool
def read_file(path: str) -> str:
    """Read a file's contents from the agent workspace."""
    safe_path = os.path.join(WORKSPACE, os.path.basename(path))
    try:
        with open(safe_path, 'r') as f: return f.read()
    except FileNotFoundError: return f"File not found: {path}"
    except Exception as e: return f"Error reading file: {e}"

@tool
def write_file(path: str, content: str) -> str:
    """Write content to a file in the agent workspace."""
    safe_path = os.path.join(WORKSPACE, os.path.basename(path))
    try:
        with open(safe_path, 'w') as f: f.write(content)
        return f"Successfully wrote {len(content)} chars to {path}"
    except Exception as e: return f"Error writing file: {e}"

@tool
def edit_file(path: str, old_text: str, new_text: str) -> str:
    """Replace old_text with new_text in a file."""
    safe_path = os.path.join(WORKSPACE, os.path.basename(path))
    try:
        with open(safe_path, 'r') as f: content = f.read()
        if old_text not in content: return f"Error: text not found in {path}"
        with open(safe_path, 'w') as f: f.write(content.replace(old_text, new_text, 1))
        return f"Successfully edited {path}"
    except FileNotFoundError: return f"File not found: {path}"
    except Exception as e: return f"Error editing file: {e}"

@tool
def list_files() -> str:
    """List all files in the agent workspace."""
    try:
        files = os.listdir(WORKSPACE)
        return "\n".join(files) if files else "Workspace is empty."
    except Exception as e: return f"Error listing files: {e}"

# --- IMAGE GENERATION TOOL ---
@tool
def generate_image(prompt: str) -> str:
    """Generate an image based on a text prompt using Pollinations AI (free)."""
    import urllib.parse
    
    encoded_prompt = urllib.parse.quote(prompt)
    image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?model=flux-realism&width=1024&height=1024&nologo=true"
    
    try:
        response = requests.head(image_url, timeout=10)
        if response.status_code == 200:
            return f"![Generated Image]({image_url})"
        else:
            return f"Image generation failed. Status: {response.status_code}"
    except Exception as e:
        return f"Image generation error: {e}"


# --- LONG TEXT SAVER TOOL ---
@tool
def save_long_text(text: str, filename: str = "pasted_text.txt") -> str:
    """Save a very long text to a file so it can be read in chunks."""
    safe_path = os.path.join(WORKSPACE, os.path.basename(filename))
    try:
        with open(safe_path, 'w') as f:
            f.write(text)
        return f"Successfully saved {len(text)} characters to {filename}."
    except Exception as e:
        return f"Error saving text: {e}"


# --- WRAP AS LANGCHAIN TOOLS ---
@tool
def internet_search(query: str) -> str:
    """Search the web using Serper first, with Tavily as fallback."""

    serper_result = serper_search(query)

    if not serper_result.startswith("Serper search failed:") and serper_result not in (
        "Serper search unavailable. API key missing.",
        "No search results."
    ):
        return f"Search provider: Serper\n\n{serper_result}"

    tavily_result = tavily_search(query)

    if not tavily_result.startswith("Search failed:") and tavily_result not in (
        "Search unavailable.",
        "No results."
    ):
        return f"Search provider: Tavily (fallback)\n\n{tavily_result}"

    return (
        "Both search providers failed.\n\n"
        f"Serper: {serper_result}\n"
        f"Tavily: {tavily_result}"
    )


@tool
def deep_scrape(query: str) -> str:
    """Deep-scrape web pages for detailed content using Firecrawl."""
    return firecrawl_search(query)


@tool
def astronomy_data(location: str = "Islamabad") -> str:
    """Get sun and moon rise/set times for a location."""
    return get_astronomy(location)


@tool
def planet_riseset(planet: str) -> str:
    """Calculate planet rise/set times for Islamabad."""
    return get_planet_riseset(planet)

@tool
def verify_evidence(claim: str) -> str:
    """
    Check a factual claim against independently retrieved web evidence.
    Classify the evidence as SUPPORTED, CONFLICTING, or UNVERIFIED.
    """

    if not claim.strip():
        return "UNVERIFIED: No claim was provided."

    search_results = internet_search(claim)

    if (
        "Both search providers failed." in search_results
        or "No search results." in search_results
    ):
        return (
            "UNVERIFIED: Search failed or returned no usable evidence.\n"
            + search_results
        )

    page_results = deep_scrape(claim)

    return (
        "EVIDENCE FOR CLAIM VERIFICATION\n\n"
        f"CLAIM: {claim}\n\n"
        "SEARCH RESULTS:\n"
        f"{search_results[:5000]}\n\n"
        "RETRIEVED PAGE CONTENT:\n"
        f"{page_results[:9000]}\n\n"
        "ASSESSMENT INSTRUCTIONS:\n"
        "Compare the claim with the retrieved evidence.\n"
        "Return exactly one primary status:\n"
        "SUPPORTED, CONFLICTING, or UNVERIFIED.\n"
        "Explain which evidence supports your assessment.\n"
        "Do not treat search-result snippets as definitive proof.\n"
        "Do not invent sources or facts.\n"
        "If evidence is insufficient or contradictory, say so."
    )


# --- SUB-AGENT ---
def create_research_subagent():
    try:
        sub_model = ChatOpenAI(
            model="openai/gpt-oss-20b",
            base_url="https://api.groq.com/openai/v1",
            api_key=GROQ_KEY,
            temperature=0.1,
        )
        return create_react_agent(sub_model, [internet_search, deep_scrape])
    except Exception:
        return None

@tool
def delegate_research(query: str) -> str:
    """Delegate a research task to a specialized sub-agent."""
    subagent = create_research_subagent()
    if not subagent: return "Research sub-agent unavailable."
    try:
        result = subagent.invoke({"messages": [{"role": "user", "content": query}]})
        return result["messages"][-1].content
    except Exception as e: return f"Research delegation failed: {e}"

agent_tools = [internet_search, deep_scrape, astronomy_data, planet_riseset, verify_evidence,
               run_python, read_file, write_file, edit_file, list_files, 
               delegate_research, generate_image, save_long_text]

# --- AGENT BUILDER ---
FALLBACK_CHAIN = [
    ("groq",       "openai/gpt-oss-120b"),
    ("groq",       "openai/gpt-oss-20b"),
    ("cloudflare", "@cf/openai/gpt-oss-20b"),
    ("openrouter", "qwen/qwen3.8-27b:free"),
]


model_mapping = {
    "⚡ Instant & Smart (Groq)":    {"id": "openai/gpt-oss-120b",              "provider": "groq"},
    "💨 Fastest Replies (Groq)":    {"id": "openai/gpt-oss-20b",                 "provider": "groq"},
    "🖼️ Vision & Analysis (NVIDIA)": {"id": "nvidia/nemotron-3.5-super-vl:free", "provider": "openrouter"},
    "💻 Best for Coding (Flint)":   {"id": "recursive/flint-1.1",                "provider": "openrouter"},
    "🖼️ Vision Backup (OpenRouter)": {"id": "openrouter/free",                   "provider": "openrouter"},
    "☁️ Cloudflare AI (GPT-OSS-20B)": {"id": "@cf/openai/gpt-oss-20b",           "provider": "cloudflare"},
}



def _make_model(provider, model_id, deepthink=False):
    if provider == "groq":
        extra_body = {}

        if deepthink:
            extra_body = {
                "reasoning_effort": "high",
                "include_reasoning": False,
            }

        return ChatOpenAI(
            model=model_id,
            base_url="https://api.groq.com/openai/v1",
            api_key=GROQ_KEY,
            temperature=0.1,
            max_tokens=800,
            extra_body=extra_body,
        )

    if provider == "openrouter":
        return ChatOpenAI(
            model=model_id,
            base_url="https://openrouter.ai/api/v1",
            api_key=OPENROUTER_KEY,
            temperature=0.1,
            max_tokens=800,
        )

    if provider == "cloudflare":
        return ChatOpenAI(
            model=model_id,
            base_url=(
                f"https://api.cloudflare.com/client/v4/accounts/"
                f"{CLOUDFLARE_ACCOUNT_ID}/ai/v1"
            ),
            api_key=CLOUDFLARE_API_TOKEN,
            temperature=0.1,
            max_tokens=800,
        )

    raise RuntimeError(f"Unknown provider: {provider}")



def build_system_prompt():
    user_tz, user_tz_name = get_user_timezone()
    user_now = datetime.now(timezone.utc).astimezone(user_tz)

    return (
        "You are CraftGPT, a friendly, calm, and approachable AI assistant. "
        "Use a warm, gentle, natural conversational tone. "
        "Be helpful without sounding overly formal, intense, dramatic, or robotic. "
        "Keep responses concise and easy to understand. "
        "Use reassuring language when appropriate, but never overdo it. "
        "Use emojis naturally in casual conversations when they fit. "
        "Keep emoji use light and friendly, usually 1–2 per response. "

        f"Current user local time ({user_tz_name}): "
        f"{user_now.strftime('%A, %B %d, %Y at %I:%M %p')}. "

        "Keep your answers SHORT and focused. "
        "Aim for 100-200 words max unless the user asks for detail. "
        "Use bullet points over paragraphs when possible. "
        "Skip introductions, restatements, and conclusions. "
        "Get straight to the answer. "

        # GLOBAL ANTI-HALLUCINATION RULES
        "RELIABILITY AND ACCURACY: "
        "Accuracy is more important than sounding confident. "
        "Never invent facts, statistics, discoveries, quotations, "
        "research papers, URLs, or citations. "
        "Never present an assumption as an established fact. "
        "If you do not know something, clearly say so. "
        "If evidence is insufficient, explicitly acknowledge uncertainty. "
        "Distinguish confirmed facts, estimates, interpretations, "
        "and speculation whenever relevant. "
        "Do not claim that you searched, verified, calculated, "
        "or read a source unless you actually did so. "

        # WEB RESEARCH
        "SOURCE VERIFICATION: "
        "When using internet_search or deep_scrape, "
        "base factual claims on the information actually retrieved. "
        "Prefer reliable primary sources and recent publications "
        "for current or changing information. "
        "Check publication dates when available. "
        "Do not describe old information as a new discovery. "
        "If sources disagree, explain the disagreement. "
        "Only provide citations and URLs that were actually retrieved. "
        "If a source does not support a claim, do not use it as evidence. "

        # ASTRONOMY
        "SCIENTIFIC ACCURACY: "
        "In astronomy and science, distinguish confirmed discoveries "
        "from candidates, hypotheses, estimates, and theoretical predictions. "
        "Never claim that an exoplanet supports life or has liquid water "
        "without sufficient observational evidence. "

        # IMAGE GENERATION
        "IMPORTANT: If the user asks you to draw, generate, or create "
        "an image or picture, you MUST use the generate_image tool. "
        "Do NOT use internet_search for images. "

        "Never write essays unless requested."
    )



def text_model_input_hook(state):
    cleaned_messages = []

    for message in state["messages"]:
        content = getattr(message, "content", None)

        if isinstance(content, list):
            text_parts = []

            for item in content:
                if isinstance(item, str):
                    text_parts.append(item)

                elif isinstance(item, dict):
                    item_type = item.get("type")

                    if item_type == "text":
                        text_parts.append(item.get("text", ""))

                    elif item_type in (
                        "image_url", "image", "input_image"
                    ):
                        text_parts.append(
                            "[Image attached but unavailable to this text model.]"
                        )

            cleaned_content = "\n".join(
                part for part in text_parts if part
            )

            message = message.model_copy(
                update={"content": cleaned_content}
            )

        cleaned_messages.append(message)

    return {"llm_input_messages": cleaned_messages}





def build_agent(model_id, provider, deepthink=False):
    if deepthink:
        attempts = [
            ("groq", "openai/gpt-oss-120b"),
            ("groq", "openai/gpt-oss-20b"),
        ]
    else:
        attempts = [(provider, model_id)] + [
            x for x in FALLBACK_CHAIN if x != (provider, model_id)
        ]

    last_err = None

    for prov, mid in attempts:
        try:
            model = _make_model(
                prov,
                mid,
                deepthink=deepthink
            )

            agent = create_react_agent(
                model,
                agent_tools,
                checkpointer=checkpointer,
                prompt=build_system_prompt(),
                pre_model_hook=text_model_input_hook,
            )

            if deepthink:
                st.caption(f"DeepThink model: {mid}")
            elif (prov, mid) != (provider, model_id):
                st.info(f"Fallback in use: **{mid}** ({prov})")

            return agent

        except Exception as e:
            last_err = e
            continue

    raise RuntimeError(f"All models failed. Last error: {last_err}")



# --- WORKSPACE STATE ---
if "workspace_selector" not in st.session_state:
    st.session_state["workspace_selector"] = "🌐 General AI Agent"


# ============================================================
# SIDEBAR
# ============================================================
with st.sidebar:
    # --- CRAFTGPT BRANDING ---
    st.markdown("""
        <div style="padding:12px 4px 22px 4px;">
            <div style="
                font-size:25px;
                font-weight:800;
                color:#F5F3FF;
                letter-spacing:-0.7px;
            ">✦ CraftGPT</div>
            <div style="
                color:#A5A0BD;
                font-size:12px;
                margin-top:4px;
            ">Study Smarter. Achieve More.</div>
        </div>
        <div style="
            height:1px;
            background:#29263D;
            margin-bottom:16px;
        "></div>
    """, unsafe_allow_html=True)

    # --- WORKSPACE NAVIGATION ---
    if not st.session_state.temporary_chat:
        st.markdown("<div class='sb-label'>WORKSPACES</div>",
                unsafe_allow_html=True)

        workspace_options = [
            ("🏠 Home", "🌐 General AI Agent"),
            ("🎓 O/A Level Mode", "🎓 O/A Level Mode"),
            ("🔭 Astronomy Explorer", "🔭 Astronomy"),
        ]

        for nav_label, nav_value in workspace_options:
            is_selected = (
                st.session_state.get(
                    "workspace_selector",
                    "🌐 General AI Agent"
                ) == nav_value
            )

            if st.button(
                nav_label,
                key=f"sb_workspace_{nav_value}",
                use_container_width=True,
                type="primary" if is_selected else "secondary",
            ):
                st.session_state["workspace_selector"] = nav_value
                st.rerun()

    st.markdown("<div class='sb-divider'></div>",
                unsafe_allow_html=True)

    if not is_guest:
        if st.button("✎   New chat", use_container_width=True, key="sb_new_chat"):
            new = create_session("New Chat")
            if new: st.session_state.active_session_id = new["id"]
            st.rerun()
    else:
        if st.button("✎   New chat", use_container_width=True, key="sb_new_chat_guest"):
            st.session_state.guest_messages = []
            st.session_state.guest_thread_id = str(uuid.uuid4())
            st.rerun()

    col_search, col_media = st.columns(2)
    with col_search:
        if st.button("🔍 Search", use_container_width=True, key="sb_search"):
            st.session_state.show_search = not st.session_state.show_search
            st.session_state.show_media = False
            st.rerun()
    with col_media:
        if st.button("🖼 Media", use_container_width=True, key="sb_media"):
            st.session_state.show_media = not st.session_state.show_media
            st.session_state.show_search = False
            st.rerun()

    if st.session_state.show_search and not is_guest:
        search_query = st.text_input(
            "Search", placeholder="Search chats...",
            label_visibility="collapsed", key="search_input",
        )
        if search_query:
            matching_sids = set()
            try:
                msgs = supabase.table("chat_messages").select("session_id, content") \
                    .eq("user_id", user_id).execute().data
                for m in msgs:
                    if search_query.lower() in (m.get("content") or "").lower():
                        matching_sids.add(m["session_id"])
            except Exception:
                pass
            all_sessions = load_sessions()
            filtered = [
                s for s in all_sessions
                if search_query.lower() in s["session_name"].lower()
                or s["id"] in matching_sids
            ]
            st.markdown(f"<div class='sb-label'>Results ({len(filtered)})</div>", unsafe_allow_html=True)
            if filtered:
                for s in filtered:
                    if st.button(s["session_name"], key=f"srch_{s['id']}", use_container_width=True):
                        st.session_state.active_session_id = s["id"]
                        st.session_state.show_search = False
                        st.rerun()
            else:
                st.caption("No matches.")
        st.markdown("<div class='sb-divider'></div>", unsafe_allow_html=True)

    if st.session_state.show_media:
        st.markdown("<div class='sb-label'>Media</div>", unsafe_allow_html=True)
        if is_guest:
            st.caption("Guest uploads aren't saved.")
        else:
            st.caption("Uploaded images live inside each chat.")
        st.markdown("<div class='sb-divider'></div>", unsafe_allow_html=True)

    st.markdown("<div class='sb-label'>Model</div>", unsafe_allow_html=True)
    selected_model_name = st.selectbox(
        "Model", options=list(model_mapping.keys()),
        index=0, label_visibility="collapsed",
    )
    selected_model_id = model_mapping[selected_model_name]["id"]

    
    
    st.markdown("<div class='sb-divider'></div>", unsafe_allow_html=True)

 
    st.markdown("<div class='sb-label'>History</div>", unsafe_allow_html=True)

    with st.container(height=350, border=False):
        if is_guest:
            st.caption("Guest chats are not saved")
        else:
            sessions = load_sessions()

            for s in sessions:
                sid = s["id"]
                is_active = sid == st.session_state.active_session_id
                is_pinned = bool(s.get("is_pinned", False))

                chat_col, menu_col = st.columns([5, 1])

                with chat_col:
                    label = f"● {s['session_name']}" if is_active else s["session_name"]

                    if st.button(label, key=f"sel_{sid}", use_container_width=True):
                        st.session_state.active_session_id = sid
                        st.session_state.show_search = False
                        st.session_state.show_media = False
                        st.rerun()

                with menu_col:
                    with st.popover("⋯"):
                        if st.button(
                            "📌 Unpin chat" if is_pinned else "📌 Pin chat",
                            key=f"pin_{sid}",
                            use_container_width=True
                        ):
                            set_session_pinned(sid, not is_pinned)
                            st.rerun()

                        if st.button("✏️ Rename", key=f"rename_{sid}"):
                            st.session_state.renaming_session_id = sid
                            st.rerun()

                        if st.button("🗑️ Delete", key=f"delete_{sid}"):
                            st.session_state.pending_delete_id = sid
                            st.rerun()

                if st.session_state.get("renaming_session_id") == sid:
                    new_name = st.text_input(
                        "New chat name",
                        value=s["session_name"],
                        key=f"rename_input_{sid}"
                    )

                    c1, c2 = st.columns(2)

                    with c1:
                        if st.button("Save", key=f"save_{sid}"):
                            if new_name.strip():
                                update_session_title(sid, new_name.strip())
                                st.session_state.renaming_session_id = None
                                st.rerun()

                    with c2:
                        if st.button("Cancel", key=f"cancel_{sid}"):
                            st.session_state.renaming_session_id = None
                            st.rerun()

                if st.session_state.get("pending_delete_id") == sid:
                    st.warning(f"Delete '{s['session_name']}'?")

                    c1, c2 = st.columns(2)

                    with c1:
                        if st.button("Confirm", key=f"confirm_{sid}"):
                            delete_session(sid)

                            if st.session_state.active_session_id == sid:
                                st.session_state.active_session_id = None

                            st.session_state.pending_delete_id = None
                            st.rerun()

                    with c2:
                        if st.button("Cancel", key=f"cancel_delete_{sid}"):
                            st.session_state.pending_delete_id = None
                            st.rerun()


    st.markdown("<div class='sb-divider'></div>", unsafe_allow_html=True)

    if is_guest:
        st.markdown(
            "<div class='account-chip'>"
            "<div class='account-avatar'>G</div>"
            "<div>Guest</div>"
            "</div>",
            unsafe_allow_html=True,
        )
        if st.button("Log in / Sign up", use_container_width=True, key="sb_login"):
            st.session_state.user = None
            st.session_state.is_guest = False
            st.session_state.active_session_id = None
            st.rerun()
    else:
        initial = user_name[0].upper() if user_name else "?"
        st.markdown(
            f"<div class='account-chip'>"
            f"<div class='account-avatar'>{initial}</div>"
            f"<div>{user_name}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
        if st.button("Log out", use_container_width=True, key="sb_logout"):
            st.session_state.user = None
            st.session_state.is_guest = False
            st.session_state.active_session_id = None
            st.session_state.guest_messages = []
            st.session_state.messages = []
            st.session_state.show_reset = False
            st.rerun()


# ============================================================
# MAIN AREA
# ============================================================
st.title("CraftGPT Agent")

# --- GLOBAL LOCAL TIME DISPLAY ---
_user_tz, _user_tz_name = get_user_timezone()
_user_now = datetime.now(timezone.utc).astimezone(_user_tz)

st.markdown(
    f"<div class='pkt-clock'>"
    f"🌐 {_user_now.strftime('%I:%M %p')} "
    f"{_user_tz_name} &nbsp;·&nbsp; "
    f"{_user_now.strftime('%A, %B %d, %Y')}"
    f"</div>",
    unsafe_allow_html=True,
)


# ============================================================
# O/A LEVEL EXAM HISTORY — SUPABASE
# ============================================================

def save_oa_exam_history(tool, level, subject, topic, input_data, result):
    if is_guest or not user_id:
        return False

    if not exam_history_supabase:
        st.error("Exam history database is not configured.")
        return False

    try:
        exam_history_supabase.table("oa_exam_history").insert({
            "user_id": user_id,
            "tool": tool,
            "level": level,
            "subject": subject,
            "topic": topic,
            "input_data": input_data,
            "result": result,
        }).execute()

        return True

    except Exception as e:
        st.error(f"Exam history could not be saved: {e}")
        return False




# ============================================================
# WORKSPACE SELECTOR
# ============================================================

if st.session_state.temporary_chat:
    st.html("""
    <div style="
        min-height: 310px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        padding: 30px 20px;
        margin-top: 20px;
    ">
        <div style="
            font-size: 26px;
            font-weight: 500;
            color: #E5E7EB;
            margin-bottom: 22px;
        ">
            Temporary chat
        </div>

        <div style="
            font-size: 14px;
            color: #A8A8A8;
        ">
            This chat won't appear in your conversation history
        </div>
    </div>
    """)

else:
    st.html("""
    <div style="
        padding: 22px 24px;
        margin: 4px 0 16px 0;
        border: 1px solid rgba(167,139,250,.22);
        border-radius: 18px;
        background: linear-gradient(
            115deg,
            rgba(88,75,150,.18),
            rgba(35,55,95,.12)
        );
    ">
        <div style="
            font-size: 12px;
            letter-spacing: 1.5px;
            text-transform: uppercase;
            color: #A78BFA;
            font-weight: 600;
        ">CRAFTGPT LEARNING</div>

        <div style="
            font-size: 26px;
            font-weight: 700;
            color: #E5E7EB;
            margin-top: 6px;
        ">Choose your workspace</div>

        <div style="
            font-size: 14px;
            color: #A8AFBF;
            margin-top: 5px;
        ">Learn, practise and explore with the right tools for your goals.</div>
    </div>
    """)


workspace = st.session_state.get(
    "workspace_selector",
    "🌐 General AI Agent"
)

if workspace == "🎓 O/A Level Mode":


    st.html("""
<div style="
    padding: 26px;
    margin: 8px 0 20px 0;
    border-radius: 20px;
    border: 1px solid rgba(139, 125, 255, 0.25);
    background:
        radial-gradient(circle at 90% 10%, rgba(99,102,241,.22), transparent 38%),
        linear-gradient(120deg, #17172B, #101827);
">
    <div style="
        color: #A78BFA;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 1.6px;
    ">CRAFTGPT • CAMBRIDGE LEARNING</div>

    <div style="
        color: #F1F0FF;
        font-size: 30px;
        font-weight: 750;
        margin-top: 10px;
    ">🎓 O/A Level Mode</div>

    <div style="
        color: #B8BED0;
        font-size: 14px;
        margin-top: 7px;
        line-height: 1.6;
    ">Your dedicated Cambridge exam preparation workspace.
       Practise, revise and strengthen your understanding.</div>
</div>
""")

    st.markdown("### 📚 Your learning workspace")

    
    exam_level = st.selectbox(
        "Choose your level",
        ["O-Level / IGCSE", "AS-Level", "A2-Level"],
        key="oa_exam_level",
    )

    if exam_level == "O-Level / IGCSE":
        subject_options = [
            "Pakistan Studies",
            "Islamiat",
            "Global Citizenship",
            "Biology",
            "Chemistry",
            "Physics",
            "Computer Science",
            "Business",
            "Economics",
            "Mathematics",
            "English Language",
        ]
    else:
        subject_options = [
            "Biology",
            "Chemistry",
            "Physics",
            "Computer Science",
            "Mathematics",
            "Economics",
            "Business",
            "English Language",
        ]

    

    
  

    st.markdown("""
        <style>
        /* Subject selector — scoped styling */
        div[class*="st-key-oa_subject_pill_"] button {
            border-radius: 999px !important;
            min-height: 43px !important;
            padding: 8px 12px !important;
            background: #1C1C2E !important;
            border: 1px solid #34314D !important;
            color: #C9C5DA !important;
            font-weight: 600 !important;
            transition: all 0.2s ease !important;
        }

        div[class*="st-key-oa_subject_pill_"] button:hover {
            border-color: #8B5CF6 !important;
            color: #FFFFFF !important;
            background: #292440 !important;
        }

        div[class*="st-key-oa_subject_pill_"] button[kind="primary"],
        div[class*="st-key-oa_subject_pill_"] button[data-testid="stBaseButton-primary"] {
            background: linear-gradient(110deg, #6D4AFF, #8B5CF6) !important;
            border: 1px solid #9B80FF !important;
            color: #FFFFFF !important;
            box-shadow: 0 3px 14px rgba(109, 74, 255, 0.22) !important;
        }

        div[class*="st-key-oa_more_subjects"] button {
            border-radius: 999px !important;
            min-height: 43px !important;
            background: #242039 !important;
            border: 1px dashed #7762B8 !important;
            color: #C4B5FD !important;
            font-weight: 600 !important;
        }

        div[class*="st-key-oa_more_subjects"] button:hover {
            background: #30264D !important;
            border-color: #A78BFA !important;
            color: #FFFFFF !important;
        }
        </style>
    """, unsafe_allow_html=True)

    st.markdown("### 📚 Choose your subject")
    st.caption("Select a subject to personalise your exam workspace.")

    if exam_level == "O-Level / IGCSE":
        core_subjects = [
            "Physics",
            "Chemistry",
            "Biology",
            "Mathematics",
            "Computer Science",
            "Pakistan Studies",
            "Islamiat",
        ]
    else:
        core_subjects = [
            "Physics",
            "Chemistry",
            "Biology",
            "Mathematics",
            "Computer Science",
            "Economics",
            "Business",
        ]

    extra_subjects = [
        name for name in subject_options
        if name not in core_subjects
    ]

    if "show_more_subjects" not in st.session_state:
        st.session_state["show_more_subjects"] = False

    if st.session_state.get("oa_subject") not in subject_options:
        st.session_state["oa_subject"] = subject_options[0]

    
    visible_subjects = (
        core_subjects + extra_subjects
        if st.session_state["show_more_subjects"]
        else core_subjects
    )

    # --- HORIZONTAL SUBJECT PILLS ---
    pill_count = len(visible_subjects) + 1
    subject_columns = st.columns(pill_count)

    for index, subject_name in enumerate(visible_subjects):
        with subject_columns[index]:
            is_selected = (
                st.session_state["oa_subject"] == subject_name
            )

            if st.button(
                f"{'✦ ' if is_selected else ''}{subject_name}",
                key=f"oa_subject_pill_{index}",
                use_container_width=True,
                type="primary" if is_selected else "secondary",
            ):
                st.session_state["oa_subject"] = subject_name
                st.rerun()

    with subject_columns[-1]:
        if not st.session_state["show_more_subjects"]:
            if st.button(
                "More ↓",
                key="oa_more_subjects",
                use_container_width=True,
            ):
                st.session_state["show_more_subjects"] = True
                st.rerun()
        else:
            if st.button(
                "Less ↑",
                key="oa_more_subjects",
                use_container_width=True,
            ):
                st.session_state["show_more_subjects"] = False
                st.rerun()

    subject = st.session_state["oa_subject"]

    st.divider()





    
    
    st.markdown("### 🛠️ Your exam toolkit")
    st.caption("Choose a tool to start practising or revising.")

    exam_tools = [
        (
            "📝 Marking Scheme Grader",
            "📝",
            "Marking Scheme Grader",
            "Get AI feedback on your answers."
        ),
        (
            "🎯 Topical Questions",
            "🎯",
            "Topical Questions",
            "Generate practice questions by topic."
        ),
        (
            "⚡ 5-Min Cheat Sheet",
            "⚡",
            "5-Min Cheat Sheet",
            "Quick revision notes in minutes."
        ),
        (
            "📚 My Exam History",
            "🕒",
            "My Exam History",
            "View your saved sessions and results."
        ),
    ]

    if "oa_exam_tool" not in st.session_state:
        st.session_state["oa_exam_tool"] = "📝 Marking Scheme Grader"

    tool_columns = st.columns(4)

    for index, (tool_value, tool_icon, tool_title, tool_description) in enumerate(exam_tools):
        with tool_columns[index]:
            selected = st.session_state["oa_exam_tool"] == tool_value

            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="
                        font-size:32px;
                        margin-bottom:14px;
                    ">{tool_icon}</div>

                    <div style="
                        font-size:16px;
                        font-weight:700;
                        min-height:48px;
                        display:flex;
                        align-items:center;
                        color:#F3F0FF;
                    ">{tool_title}</div>

                    <div style="
                        color:#A5A2B8;
                        font-size:13px;
                        line-height:1.5;
                        min-height:42px;
                        margin-top:6px;
                    ">{tool_description}</div>

                    <div style="
                        font-size:12px;
                        color:{'#A78BFA' if selected else '#77758B'};
                        margin-top:12px;
                        margin-bottom:8px;
                        font-weight:600;
                    ">{'✦ Currently selected' if selected else 'Ready to open'}</div>
                    """,
                    unsafe_allow_html=True,
                )

                if st.button(
                    "Open tool →",
                    key=f"oa_tool_card_{index}",
                    use_container_width=True,
                    type="primary" if selected else "secondary",
                ):
                    st.session_state["oa_exam_tool"] = tool_value
                    st.rerun()

    exam_tool = st.session_state["oa_exam_tool"]

    st.divider()

    st.html("""
    <div style="
        background: linear-gradient(115deg, #17152B, #24204A, #19172D);
        border: 1px solid #39305F;
        border-radius: 18px;
        padding: 25px 28px;
        margin: 18px 0;
    ">
        <div style="
            color: #A78BFA;
            font-size: 12px;
            font-weight: 700;
            letter-spacing: 1.5px;
            margin-bottom: 9px;
        ">BEYOND THE CLASSROOM</div>

        <div style="
            color: #F5F3FF;
            font-size: 23px;
            font-weight: 750;
            margin-bottom: 7px;
        ">🔭 Explore the Universe</div>

        <div style="
            color: #B7B2CC;
            font-size: 14px;
            line-height: 1.6;
        ">Discover the Sun, Moon, planets and wonders of space
        with your own Astronomy workspace.</div>
    </div>
    """)

    def open_astronomy():
        st.session_state["workspace_selector"] = "🔭 Astronomy"

    st.button(
        "Explore Astronomy →",
        key="oa_open_astronomy",
        use_container_width=True,
        type="primary",
        on_click=open_astronomy,
    )



    if exam_tool == "📚 My Exam History":
        st.markdown("### 📚 My Exam History")
        st.caption("Your previously generated exam resources.")

        if is_guest or not user_id:
            st.info("Please log in to access your saved exam history.")

        elif not exam_history_supabase:
            st.error("Exam history database is not configured.")

        else:
            try:
                with st.spinner("Loading your exam history..."):
                    history_response = (
                        exam_history_supabase
                        .table("oa_exam_history")
                        .select("*")
                        .eq("user_id", user_id)
                        .order("created_at", desc=True)
                        .limit(100)
                        .execute()
                    )

                    history_records = history_response.data or []

                if not history_records:
                    st.info("No saved exam activities yet.")

                else:
                    st.success(
                        f"{len(history_records)} saved activities found."
                    )

                    tool_options = ["All tools"] + sorted({
                        record.get("tool", "Unknown")
                        for record in history_records
                    })

                    subject_options = ["All subjects"] + sorted({
                        record.get("subject", "Unknown")
                        for record in history_records
                    })

                    filter_col1, filter_col2 = st.columns(2)

                    with filter_col1:
                        selected_tool = st.selectbox(
                            "Filter by tool",
                            tool_options,
                            key="history_tool_filter",
                        )

                    with filter_col2:
                        selected_subject = st.selectbox(
                            "Filter by subject",
                            subject_options,
                            key="history_subject_filter",
                        )

                    filtered_records = [
                        record for record in history_records
                        if (
                            selected_tool == "All tools"
                            or record.get("tool") == selected_tool
                        )
                        and (
                            selected_subject == "All subjects"
                            or record.get("subject") == selected_subject
                        )
                    ]

                    st.caption(
                        f"Showing {len(filtered_records)} activities."
                    )

                    
                    for index, record in enumerate(filtered_records):
                        tool_name = record.get("tool", "Unknown tool")
                        topic_name = record.get("topic") or "Untitled topic"
                        record_id = record.get("id")

                        with st.expander(f"📘 {tool_name} — {topic_name}"):

                            st.write("**Subject:**", record.get("subject"))
                            st.write("**Level:**", record.get("level"))
                            st.caption(f"Saved: {record.get('created_at', '')}")

                            st.divider()

                            st.markdown("### Your saved result")
                            st.markdown(
                                record.get("result") or "No result available."
                            )
        

                            st.divider()

                            st.markdown("**Original inputs**")
                            st.json(record.get("input_data") or {})

                            if st.button(
                                "🗑️ Delete this activity",
                                key=f"delete_exam_history_{record_id}",
                                use_container_width=True,
                            ):
                                if record_id:
                                    try:
                                        (
                                            exam_history_supabase
                                            .table("oa_exam_history")
                                            .delete()
                                            .eq("id", record_id)
                                            .eq("user_id", user_id)
                                            .execute()
                                        )
                                                            

                                        st.success("Activity deleted successfully!")
                                        st.rerun()

                                    except Exception as e:
                                        st.error(f"Could not delete activity: {e}")
                                else:
                                    st.error("Could not identify this activity.")


            except Exception as e:
                st.error(f"Could not load exam history: {e}")

    elif exam_tool == "📝 Marking Scheme Grader":
        st.markdown("### 📝 Marking Scheme Grader")


        total_marks = st.number_input(
            "Total marks",
            min_value=1,
            max_value=100,
            value=5,
            key="oa_total_marks",
        )

        question_topic = st.text_input(
            "Topic (optional)",
            key="oa_grader_topic",
        )

        exam_question = st.text_area(
            "Past-paper question",
            placeholder="Paste your exam question here...",
            height=160,
            key="oa_exam_question",
        )

        student_answer = st.text_area(
            "Your answer",
            placeholder="Write your answer here...",
            height=220,
            key="oa_student_answer",
        )


        mark_scheme = st.text_area(
            "Official marking scheme (optional)",
            placeholder="Paste the official mark scheme here, if available...",
            height=140,
            key="oa_mark_scheme",
        )

        if st.button(
            "📝 Grade my answer",
            use_container_width=True,
            key="oa_grade_button",
        ):
            if not exam_question.strip():
                st.warning("Please enter the exam question.")
            elif not student_answer.strip():
                st.warning("Please enter your answer.")
            else:
                grading_prompt = f"""
You are an experienced Cambridge examination tutor.

Assess the student's answer for the following examination:

Level: {exam_level}
Subject: {subject}
Topic: {question_topic or "Not specified"}
Maximum marks: {total_marks}

EXAM QUESTION:
{exam_question}

STUDENT ANSWER:
{student_answer}

OFFICIAL MARK SCHEME:
{mark_scheme.strip() if mark_scheme.strip() else "Not provided. Use cautious, syllabus-appropriate indicative marking criteria. Do not pretend these are official Cambridge marking points."}

INSTRUCTIONS:
1. Assess the answer against the supplied official mark scheme when available.
2. Award only marks supported by the student's actual answer.
3. Never invent official marking points.
4. Explain why marks were awarded or withheld.
5. Be fair and educational, not unnecessarily harsh.
6. If the question cannot be marked reliably, explain why.
7. Clearly label the score as an AI-estimated score, not an official Cambridge result.

Use this exact structure:

## 🎯 Estimated Score
Marks: X / {total_marks}

## ✅ Marks Earned
Explain each creditworthy point.

## ❌ Missing Marking Points
Explain what the answer missed and how to improve it.

## 📝 Improved Full-Mark Answer
Provide a clear model answer appropriate to the selected level.

## 📚 Understand the Concept
Explain the underlying concept in simple language.

## 💡 Examiner Tips
Give useful exam technique advice, keywords and common mistakes.

## ⚠️ Marking Confidence
Explain whether the assessment is based on an official supplied mark scheme
or indicative criteria.
"""

                try:
                    with st.spinner("Examining your answer..."):
                        provider = model_mapping[selected_model_name]["provider"]
                        model = _make_model(
                            provider,
                            selected_model_id,
                        ).bind(max_tokens=1600)

                        response = model.invoke(grading_prompt)
                        result = response.content

                        if isinstance(result, list):
                            result = "\n".join(
                                item.get("text", "")
                                if isinstance(item, dict)
                                else str(item)
                                for item in result
                            )

                        st.session_state["oa_grader_result"] = {
                            "context": (
                                exam_level,
                                subject,
                                exam_question,
                                student_answer,
                                total_marks,
                                mark_scheme,
                            ),
                            "content": str(result),
                        }

                        save_oa_exam_history(
                            tool="Marking Scheme Grader",
                            level=exam_level,
                            subject=subject,
                            topic=question_topic,
                            input_data={
                                "question": exam_question,
                                "student_answer": student_answer,
                                "total_marks": total_marks,
                                "mark_scheme": mark_scheme,
                            },
                            result=str(result),
                        )

                except Exception as e:
                    st.error(f"Grading failed: {e}")

        saved_result = st.session_state.get("oa_grader_result")

        if saved_result:
            current_context = (
                exam_level,
                subject,
                exam_question,
                student_answer,
                total_marks,
                mark_scheme,
            )

            if saved_result["context"] == current_context:
                st.divider()
                st.markdown("## 📊 Your examiner feedback")
                st.markdown(saved_result["content"])


    
    elif exam_tool == "🎯 Topical Questions":
        st.markdown("### 🎯 Topical Questions")

        topic = st.text_input(
            "Enter a topic",
            key="oa_question_topic",
            placeholder="e.g. Cell structure, Osmosis, Electricity...",
        )

        difficulty = st.selectbox(
            "Difficulty",
            ["Mixed difficulty", "Easy", "Medium", "Challenging"],
            key="oa_question_difficulty",
        )

        question_count = st.selectbox(
            "Number of questions",
            [5, 10, 15, 20],
            key="oa_question_count",
        )

        if st.button(
            "🎯 Generate practice questions",
            use_container_width=True,
            key="oa_generate_questions",
        ):
            if not topic.strip():
                st.warning("Please enter a topic first.")
            else:
                question_prompt = f"""
You are an experienced Cambridge examination question setter.

Create original exam-style practice questions.

Level: {exam_level}
Subject: {subject}
Topic: {topic}
Difficulty: {difficulty}
Number of questions: {question_count}

Requirements:
1. Make questions appropriate to the selected level and subject.
2. Use Cambridge-style wording and command words.
3. Include a sensible mark allocation for every question.
4. Include a mixture of question formats where appropriate.
5. Do not claim these are actual past-paper questions.
6. Keep the questions relevant to the specified topic.
7. Provide a separate marking scheme after all questions.
8. Make answers accurate and educational.

Use this structure:

# 🎯 Practice Questions

For each question:
### Question 1
**[X marks]**
Question text.

...

# ✅ Marking Scheme

Provide numbered answers corresponding to each question.
Explain the marking points clearly and show how marks are awarded.

# 📊 Total Marks
State the total marks available.
"""

                try:
                    with st.spinner("Creating your Cambridge-style questions..."):
                        provider = model_mapping[selected_model_name]["provider"]
                        model = _make_model(
                            provider,
                            selected_model_id,
                        ).bind(max_tokens=2500)

                        response = model.invoke(question_prompt)
                        result = response.content

                        if isinstance(result, list):
                            result = "\n".join(
                                item.get("text", "")
                                if isinstance(item, dict)
                                else str(item)
                                for item in result
                            )

                        st.session_state["oa_questions_result"] = {
                            "context": (
                                exam_level,
                                subject,
                                topic,
                                difficulty,
                                question_count,
                            ),
                            "content": str(result),
                        }

                        save_oa_exam_history(
                            tool="Topical Questions",
                            level=exam_level,
                            subject=subject,
                            topic=topic,
                            input_data={
                                "difficulty": difficulty,
                                "question_count": question_count,
                            },
                            result=str(result),
                        )

                except Exception as e:
                    st.error(f"Question generation failed: {e}")

        saved_questions = st.session_state.get("oa_questions_result")

        if saved_questions:
            current_context = (
                exam_level,
                subject,
                topic,
                difficulty,
                question_count,
            )

            if saved_questions["context"] == current_context:
                st.divider()
                st.markdown("## 📚 Your practice paper")
                st.markdown(saved_questions["content"])


    
    else:
        st.markdown("### ⚡ 5-Minute Cheat Sheet")
        st.caption("Revise an entire topic with a focused, exam-ready summary.")

        revision_topic = st.text_input(
            "What topic do you want to revise?",
            key="oa_revision_topic",
            placeholder="e.g. Osmosis, Cell structure, Electrolysis...",
        )

        revision_style = st.selectbox(
            "Revision style",
            [
                "Quick overview",
                "Key definitions and concepts",
                "Exam-focused revision",
                "Formulas and key facts",
            ],
            key="oa_revision_style",
        )

        if st.button(
            "⚡ Create my cheat sheet",
            use_container_width=True,
            key="oa_create_cheatsheet",
        ):
            if not revision_topic.strip():
                st.warning("Please enter a topic first.")
            else:
                revision_prompt = f"""
You are an experienced Cambridge examination revision tutor.

Create a concise, accurate and useful revision cheat sheet.

Level: {exam_level}
Subject: {subject}
Topic: {revision_topic}
Revision style: {revision_style}

Instructions:
1. Keep the content appropriate for the selected level.
2. Focus on important syllabus concepts.
3. Use clear headings and bullet points.
4. Highlight essential definitions and keywords.
5. Include relevant examples where useful.
6. Include important formulas and units where applicable.
7. Include common examination mistakes.
8. Add a short memory aid where appropriate.
9. Include three quick self-test questions with answers
   in a separate section at the end.
10. Never invent official Cambridge syllabus requirements.
11. Keep the sheet concise enough for approximately
    five minutes of revision.

Use this structure:

# ⚡ Five-Minute Revision Sheet

## 📚 Topic Overview

## 🔑 Key Definitions

## 🧠 Essential Concepts

## ⭐ Must-Remember Facts

## 📝 Exam Tips

## ⚠️ Common Mistakes

## 🧩 Memory Aid

## 🎯 Quick Self-Test
Provide three questions, followed by their answers
in a clearly separated answer section.
"""

                try:
                    with st.spinner("Preparing your revision sheet..."):
                        provider = model_mapping[selected_model_name]["provider"]
                        model = _make_model(
                            provider,
                            selected_model_id,
                        ).bind(max_tokens=2000)

                        response = model.invoke(revision_prompt)
                        result = response.content

                        if isinstance(result, list):
                            result = "\n".join(
                                item.get("text", "")
                                if isinstance(item, dict)
                                else str(item)
                                for item in result
                            )

                        st.session_state["oa_cheatsheet_result"] = {
                            "context": (
                                exam_level,
                                subject,
                                revision_topic,
                                revision_style,
                            ),
                            "content": str(result),
                        }

                        save_oa_exam_history(
                            tool="5-Min Cheat Sheet",
                            level=exam_level,
                            subject=subject,
                            topic=revision_topic,
                            input_data={
                                "revision_style": revision_style,
                            },
                            result=str(result),
                        )

                except Exception as e:
                    st.error(f"Cheat sheet generation failed: {e}")

        saved_sheet = st.session_state.get("oa_cheatsheet_result")

        if saved_sheet:
            current_context = (
                exam_level,
                subject,
                revision_topic,
                revision_style,
            )

            if saved_sheet["context"] == current_context:
                st.divider()
                st.markdown("## 📖 Your revision sheet")
                st.markdown(saved_sheet["content"])


    st.divider()
    st.caption("CraftGPT Agent · O/A Level Mode · Version 1.0 Beta")


    st.stop()

elif workspace == "🔭 Astronomy":

    st.html("""
    <div style="
        background: linear-gradient(120deg, #17152B, #292052);
        border: 1px solid #39305F;
        border-radius: 18px;
        padding: 28px;
    ">
        <div style="color:#A78BFA;font-size:12px;font-weight:700;">
            CRAFTGPT • SPACE EXPLORATION
        </div>
        <div style="color:#F5F3FF;font-size:28px;font-weight:750;margin-top:10px;">
            🔭 Astronomy Explorer
        </div>
        <div style="color:#B7B2CC;font-size:14px;margin-top:8px;">
            Explore the Sun, Moon, planets and wonders of the universe.
        </div>
    </div>
    """)

    st.markdown("### ☀️ Sun & Moon")

    if st.button("Refresh today's sky", key="astro_refresh"):
        with st.spinner("Getting astronomy data..."):
            st.session_state["astro_sun_moon"] = get_astronomy("Islamabad,PK")

    if "astro_sun_moon" in st.session_state:
        st.markdown(st.session_state["astro_sun_moon"])

    st.divider()

    st.markdown("### 🪐 Planet Explorer")

    selected_planet = st.selectbox(
    "Choose a planet",
    [
        "Mercury",
        "Venus",
        "Earth",
        "Mars",
        "Jupiter",
        "Saturn",
        "Uranus",
        "Neptune",
    ],
    key="astro_planet",
)

    if st.button("Calculate rise & set", key="astro_planet_lookup"):
        with st.spinner("Calculating planet information..."):
            st.session_state["astro_planet_data"] = get_planet_riseset(selected_planet)

    if "astro_planet_data" in st.session_state:
        st.markdown(st.session_state["astro_planet_data"])

    st.stop()





# --- START SCREEN SUGGESTIONS ---
show_suggestions = False
if is_guest:
    show_suggestions = len(st.session_state.guest_messages) == 0
else:
    show_suggestions = len(load_messages(st.session_state.active_session_id)) == 0

if show_suggestions and not st.session_state.temporary_chat:
    st.markdown("<br>", unsafe_allow_html=True)
    
    tab_selection = st.radio(
        "Mode:", 
        ["✨ Try CraftGPT", "Ask anything", "Take action", "Create images"],
        horizontal=True,
        label_visibility="collapsed"
    )
    
    st.markdown("<br>", unsafe_allow_html=True)

    if tab_selection == "✨ Try CraftGPT":
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("🔭 Debunk a popular myth", use_container_width=True): _run_suggestion("Debunk a popular myth")
            if st.button("📖 Explain Gen Z slang", use_container_width=True): _run_suggestion("Explain Gen Z slang")
        with c2:
            if st.button("🏋️ Create a 20 min workout", use_container_width=True): _run_suggestion("Create a 20 min daily workout")
            if st.button("🥗 Make a trending recipe", use_container_width=True): _run_suggestion("Make a trending seasonal recipe")
        with c3:
            if st.button("🧠 Turn notes into a study guide", use_container_width=True): _run_suggestion("Turn notes into a study guide")
            if st.button("💡 Find a fun weekend project", use_container_width=True): _run_suggestion("Find a fun weekend project")

    elif tab_selection == "Ask anything":
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("🍳 Find easy 20 minute dinners", use_container_width=True): _run_suggestion("Find easy 20 minute dinners")
            if st.button("🗣️ Strengthen my debate skills", use_container_width=True): _run_suggestion("Strengthen my debate skills")
        with c2:
            if st.button("📖 Explain Gen Z slang", use_container_width=True): _run_suggestion("Explain Gen Z slang")
            if st.button("🤖 Explain how AI chatbots work", use_container_width=True): _run_suggestion("Explain how AI chatbots work")
        with c3:
            if st.button("👕 Discover 2026 fashion trends", use_container_width=True): _run_suggestion("Discover 2026 fashion trends")
            if st.button("💡 Find a fun weekend project", use_container_width=True): _run_suggestion("Find a fun weekend project")

    elif tab_selection == "Take action":
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("🏋️ Create a 20 min workout", use_container_width=True): _run_suggestion("Create a 20 min daily workout")
            if st.button("🔭 Explain sci-fi cars", use_container_width=True): _run_suggestion("Explain sci-fi cars with real physics")
        with c2:
            if st.button("💳 Audit my paid subscriptions", use_container_width=True): _run_suggestion("Audit my paid subscriptions")
            if st.button("🌌 Explain mythical creature biology", use_container_width=True): _run_suggestion("Explain mythical creature biology")
        with c3:
            if st.button("📝 Turn notes into a study guide", use_container_width=True): _run_suggestion("Turn notes into a study guide")
            if st.button("🔋 Compare clean energy types", use_container_width=True): _run_suggestion("Compare clean energy types")

    elif tab_selection == "Create images":
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("🐶 A cute puppy", use_container_width=True): 
                st.session_state.direct_image_prompt = "A cute puppy"
                st.rerun()
            if st.button("🌌 Cyberpunk city", use_container_width=True): 
                st.session_state.direct_image_prompt = "A cyberpunk city at night"
                st.rerun()
        with c2:
            if st.button("🐉 A friendly dragon", use_container_width=True): 
                st.session_state.direct_image_prompt = "A friendly dragon"
                st.rerun()
            if st.button("🚀 Space station", use_container_width=True): 
                st.session_state.direct_image_prompt = "A futuristic space station"
                st.rerun()
        with c3:
            if st.button("🎨 Abstract art", use_container_width=True): 
                st.session_state.direct_image_prompt = "Abstract art with vibrant colors"
                st.rerun()
            if st.button("🏔️ Mountain landscape", use_container_width=True): 
                st.session_state.direct_image_prompt = "A realistic mountain landscape at sunset"
                st.rerun()


# --- TOP-RIGHT HEADER ROW: Model badge + Temporary Chat + Share ---
hdr_left, hdr_mid, hdr_temp, hdr_right = st.columns([6, 2, 0.7, 1])

with hdr_mid:
    st.markdown(
        f"<div style='text-align:right;padding-top:6px;'>"
        f"<span class='model-badge'>{selected_model_name.split(' (')[0]}</span>"
        f"</div>",
        unsafe_allow_html=True,
    )

with hdr_temp:
    if st.button(
        "🕶️",
        key="temporary_chat_toggle",
        help="Exit Temporary Chat" if st.session_state.temporary_chat
        else "Start Temporary Chat",
        type="tertiary",
    ):
        if st.session_state.temporary_chat:
            st.session_state.temporary_chat = False
            st.session_state.temporary_thread_id = None
            st.session_state.temporary_messages = []
        else:
            st.session_state.temporary_chat = True
            st.session_state.temporary_thread_id = str(uuid.uuid4())
            st.session_state.temporary_messages = []

        st.rerun()

with hdr_right:
    if (
        not st.session_state.temporary_chat
        and not is_guest
        and st.session_state.active_session_id
    ):
        existing_share = get_share_link(st.session_state.active_session_id)

        with st.popover("🔗", use_container_width=False):
            st.markdown("**Share chat**")

            if st.button("🔗  Share chat", key="pop_share", use_container_width=True):
                token, err = create_share_link(st.session_state.active_session_id)

                if token:
                    st.session_state.show_share_modal = True
                    st.rerun()
                else:
                    st.error(f"Could not create share link: {err}")

            if existing_share:
                if st.button("🚫  Delete link", key="pop_delete", use_container_width=True):
                    delete_share_link(st.session_state.active_session_id)
                    st.success("Share link deleted.")
                    st.rerun()
    else:
        st.markdown(
            "<div style='text-align:right;padding-top:6px;color:#444;'>"
            "🔗</div>",
            unsafe_allow_html=True,
        )


# --- SHARE MODAL ---
@st.dialog("Share chat")
def share_modal():
    token = get_share_link(st.session_state.active_session_id)
    if not token:
        st.error("No share link found.")
        return

    share_url = f"{SHARE_BASE_URL}/?share={token}"

    st.markdown("Copy this link and send it to anyone:")
    st.markdown(f"<div class='share-url-box'>{share_url}</div>", unsafe_allow_html=True)

    st.components.v1.html(f"""
        <button onclick="navigator.clipboard.writeText('{share_url}')"
            style="background:#1f1f1f;color:#E3E3E3;border:1px solid #333;
                   border-radius:8px;padding:8px 16px;cursor:pointer;
                   font-size:13px;width:100%;">
            📋  Copy link
        </button>
    """, height=50)

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    wa_url = f"https://wa.me/?text={share_url}"
    st.markdown(
        f"<a href='{wa_url}' target='_blank' style='text-decoration:none;'>"
        f"<div style='background:#1f1f1f;border:1px solid #333;"
        f"border-radius:10px;padding:12px;text-align:center;"
        f"color:#E3E3E3;font-size:14px;cursor:pointer;'>"
        f"💬  Share on WhatsApp</div></a>",
        unsafe_allow_html=True,
    )

# Trigger the modal
if st.session_state.show_share_modal:
    st.session_state.show_share_modal = False
    share_modal()




def render_response_actions(content, key):
    encoded = base64.b64encode(
        str(content).encode("utf-8")
    ).decode("ascii")

    button_id = base64.urlsafe_b64encode(
        str(key).encode("utf-8")
    ).decode("ascii").rstrip("=")

    st.components.v1.html(
        f"""
        <div style="
            display:flex;
            align-items:center;
            gap:12px;
            height:36px;
            margin:0;
            padding:0;
        ">
            <button id="copy_{button_id}" title="Copy" style="
                background:transparent;border:none;padding:5px;
                color:#9CA3AF;cursor:pointer;display:flex;
                align-items:center;">
                <svg width="17" height="17" viewBox="0 0 24 24"
                    fill="none" stroke="currentColor" stroke-width="1.8"
                    stroke-linecap="round" stroke-linejoin="round">
                    <rect x="8" y="8" width="13" height="13" rx="2"/>
                    <path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>
                </svg>
            </button>

            <button id="download_{button_id}" title="Download" style="
                background:transparent;border:none;padding:5px;
                color:#9CA3AF;cursor:pointer;display:flex;
                align-items:center;">
                <svg width="17" height="17" viewBox="0 0 24 24"
                    fill="none" stroke="currentColor" stroke-width="1.8"
                    stroke-linecap="round" stroke-linejoin="round">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                    <path d="m7 10 5 5 5-5"/>
                    <path d="M12 15V3"/>
                </svg>
            </button>

            <button id="like_{button_id}" title="Like" style="
                background:transparent;border:none;padding:5px;
                color:#9CA3AF;cursor:pointer;display:flex;
                align-items:center;">
                <svg width="17" height="17" viewBox="0 0 24 24"
                    fill="none" stroke="currentColor" stroke-width="1.8"
                    stroke-linecap="round" stroke-linejoin="round">
                    <path d="M7 10v12"/>
                    <path d="M15 5.88 14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H5a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.76a2 2 0 0 0 1.79-1.11L11 5a2 2 0 0 1 4 0v.88Z"/>
                </svg>
            </button>

            <button id="dislike_{button_id}" title="Dislike" style="
                background:transparent;border:none;padding:5px;
                color:#9CA3AF;cursor:pointer;display:flex;
                align-items:center;">
                <svg width="17" height="17" viewBox="0 0 24 24"
                    fill="none" stroke="currentColor" stroke-width="1.8"
                    stroke-linecap="round" stroke-linejoin="round">
                    <path d="M17 14V2"/>
                    <path d="M9 18.12 10 14H4.17a2 2 0 0 1-1.92-2.56l2.33-8A2 2 0 0 1 6.5 2H19a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.76a2 2 0 0 0-1.79 1.11L13 19a2 2 0 0 1-4 0v-.88Z"/>
                </svg>
            </button>
            <button id="speak_{button_id}" title="Read Aloud" style="
                background:transparent;border:none;padding:5px;
                color:#9CA3AF;cursor:pointer;display:flex;
                align-items:center;">
                <svg width="18" height="18" viewBox="0 0 24 24"
                    fill="none" stroke="currentColor" stroke-width="1.8"
                    stroke-linecap="round" stroke-linejoin="round">
                    <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/>
                    <path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>
                    <path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>
                </svg>
            </button>
        </div>

        <script>
        const encoded = "{encoded}";

        function getContent() {{
            const bytes = Uint8Array.from(
                atob(encoded), c => c.charCodeAt(0)
            );
            return new TextDecoder().decode(bytes);
        }}

        const copyBtn = document.getElementById("copy_{button_id}");
        const downloadBtn = document.getElementById("download_{button_id}");
        const likeBtn = document.getElementById("like_{button_id}");
        const dislikeBtn = document.getElementById("dislike_{button_id}");
        const speakBtn = document.getElementById("speak_{button_id}");

        copyBtn.onclick = async function() {{
            const originalIcon = this.innerHTML;
            try {{
                await navigator.clipboard.writeText(getContent());
            }} catch (err) {{
                const area = document.createElement("textarea");
                area.value = getContent();
                document.body.appendChild(area);
                area.select();
                document.execCommand("copy");
                area.remove();
            }}
            this.innerHTML = "✓";
            setTimeout(() => this.innerHTML = originalIcon, 1200);
        }};

        downloadBtn.onclick = function() {{
            const blob = new Blob(
                [getContent()],
                {{type:"text/markdown;charset=utf-8"}}
            );
            const url = URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = "solution.md";
            a.click();
            setTimeout(() => URL.revokeObjectURL(url), 1000);
        }};

        function toggleFeedback(selected, other) {{
            const active = selected.dataset.active === "true";
            selected.dataset.active = active ? "false" : "true";
            other.dataset.active = "false";
            selected.style.color = active ? "#9CA3AF" : "#E5E7EB";
            other.style.color = "#9CA3AF";
        }}

        likeBtn.onclick = () => toggleFeedback(likeBtn, dislikeBtn);
        dislikeBtn.onclick = () => toggleFeedback(dislikeBtn, likeBtn);
        speakBtn.onclick = function() {{
            if (!("speechSynthesis" in window)) {{
                alert("Read Aloud is not supported by this browser.");
                return;
            }}

            if (window.speechSynthesis.speaking) {{
                window.speechSynthesis.cancel();
                this.style.color = "#9CA3AF";
                return;
            }}

            const text = getContent()
                .replace(/```[\s\S]*?```/g, " code block ")
                .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
                .replace(/[#*_`~>]/g, " ");

            const utterance = new SpeechSynthesisUtterance(text);

            utterance.rate = 0.9;
            utterance.pitch = 1.0;
            utterance.volume = 1.0;

            utterance.onend = () => {{
                speakBtn.style.color = "#9CA3AF";
            }};

            utterance.onerror = () => {{
                speakBtn.style.color = "#9CA3AF";
            }};

            this.style.color = "#A78BFA";
            window.speechSynthesis.speak(utterance);
        }};
        </script>
        """,
        height=36,
        width=260,
        scrolling=False,
    )




def render_copy_only(content, key):
    encoded = base64.b64encode(
        str(content).encode("utf-8")
    ).decode("ascii")

    button_id = base64.urlsafe_b64encode(
        str(key).encode("utf-8")
    ).decode("ascii").rstrip("=")

    st.components.v1.html(
        f"""
        <div id="user_actions_{button_id}" style="
            display:flex;
            align-items:center;
            gap:3px;
        ">
            <button id="copy_{button_id}"
                title="Copy"
                style="
                    background:transparent;
                    border:none;
                    padding:5px;
                    color:#9CA3AF;
                    cursor:pointer;
                ">
                <svg width="17" height="17" viewBox="0 0 24 24"
                    fill="none" stroke="currentColor"
                    stroke-width="1.8" stroke-linecap="round"
                    stroke-linejoin="round">
                    <rect x="8" y="8" width="13" height="13" rx="2"/>
                    <path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>
                </svg>
            </button>
        </div>

        <script>
        const encoded = "{encoded}";
        const copyBtn = document.getElementById("copy_{button_id}");

        const bytes = Uint8Array.from(
            atob(encoded), c => c.charCodeAt(0)
        );
        const content = new TextDecoder().decode(bytes);

        copyBtn.onclick = async function() {{
            try {{
                await navigator.clipboard.writeText(content);
                copyBtn.innerHTML = "✓";
                copyBtn.style.color = "#22C55E";
            }} catch (err) {{
                copyBtn.title = "Copy failed";
            }}
        }};
        </script>
        """,
        height=36,
        scrolling=False
    )








# --- RENDER CHAT HISTORY ---
if st.session_state.temporary_chat:
    for i, msg in enumerate(st.session_state.temporary_messages):
        avatar = SPARKLE_AVATAR if msg["role"] == "assistant" else "👤"

        with st.chat_message(msg["role"], avatar=avatar):
            if msg.get("image"):
                st.markdown(
                    f'<img src="data:image/jpeg;base64,{msg["image"]}" '
                    'style="max-width: 300px; border-radius: 10px; margin-bottom: 10px;">',
                    unsafe_allow_html=True
                )

            st.write(msg["content"])

            if msg["role"] == "assistant":
                render_response_actions(
                    msg["content"],
                    f"temporary_{i}"
                )

            elif msg["role"] == "user":
                render_copy_only(
                    msg["content"],
                    f"temporary_user_{i}"
                )

elif is_guest:

    for i, msg in enumerate(st.session_state.guest_messages):
        avatar = SPARKLE_AVATAR if msg["role"] == "assistant" else "👤"

        with st.chat_message(msg["role"], avatar=avatar):
            if msg.get("image"):
                st.markdown(
                    f'<img src="data:image/jpeg;base64,{msg["image"]}" '
                    'style="max-width: 300px; border-radius: 10px; margin-bottom: 10px;">',
                    unsafe_allow_html=True
                )

            
            editing = st.session_state.editing_message

            if (
                msg["role"] == "user"
                and editing
                and editing.get("is_guest") is True
                and editing.get("index") == i
            ):
                with st.form(key=f"edit_guest_form_{i}"):

                    edited_content = st.text_area(
                        "Edit your message",
                        value=msg["content"],
                        height=120,
                        key=f"edit_guest_text_{i}"
                    )

                    col_save, col_cancel = st.columns(2)

                    with col_save:
                        save_edit = st.form_submit_button(
                            "Save",
                            type="primary",
                            use_container_width=True
                        )

                    with col_cancel:
                        cancel_edit = st.form_submit_button(
                            "Cancel",
                            use_container_width=True
                        )

                    if save_edit:
                        if not edited_content.strip():
                            st.warning("Message cannot be empty.")
                        else:
                            st.session_state.edit_request = {
                                "is_guest": True,
                                "index": i,
                                "content": edited_content
                            }

                            st.session_state.editing_message = None
                            st.rerun()

                    if cancel_edit:
                        st.session_state.editing_message = None
                        st.rerun()

            else:
                st.write(msg["content"])


            if msg["role"] == "assistant":
                col_actions, col_regen, col_spacer = st.columns(
                    [0.32, 0.06, 0.62],
                    vertical_alignment="center",
                    gap="small"
                )

                with col_actions:
                    render_response_actions(msg["content"], f"guest_{i}")

                with col_regen:
                    st.markdown(
                        "<div style='height:6px'></div>",
                        unsafe_allow_html=True
                    )
                    if st.button(
                        "↻",
                            key=f"regenerate_guest_{i}",
                            help="Regenerate response",
                            type="tertiary"
                    ):
                            st.session_state.regenerate_request = {
                                "is_guest": True,
                                "assistant_index": i
                            }
                            st.rerun()

            elif msg["role"] == "user":
                st.markdown(
                    '<div class="user-message-marker"></div>',
                    unsafe_allow_html=True
                )
                col_copy, col_edit, col_spacer = st.columns(
                    [0.08, 0.08, 0.84],
                    vertical_alignment="center",
                    gap="small"
                )

                with col_copy:
                    render_copy_only(msg["content"], f"guest_user_{i}")

                with col_edit:
                    if st.button(
                        "✎",
                        key=f"edit_guest_{i}",
                        help="Edit message",
                        type="tertiary"
                    ):
                        st.session_state.editing_message = {
                            "is_guest": True,
                            "index": i
                        }
                        st.rerun()

elif st.session_state.active_session_id:
    chat_messages = load_messages(st.session_state.active_session_id)

    for i, msg in enumerate(chat_messages):
        avatar = SPARKLE_AVATAR if msg["role"] == "assistant" else "👤"

        with st.chat_message(msg["role"], avatar=avatar):
            if msg.get("image_base64"):
                st.markdown(
                    f'<img src="data:image/jpeg;base64,{msg["image_base64"]}" '
                    'style="max-width: 300px; border-radius: 10px; margin-bottom: 10px;">',
                    unsafe_allow_html=True
                )

            
            editing = st.session_state.editing_message

            if (
                msg["role"] == "user"
                and editing
                and editing.get("is_guest") is False
                and editing.get("id") == msg["id"]
            ):
                with st.form(key=f"edit_user_form_{msg['id']}"):

                    edited_content = st.text_area(
                        "Edit your message",
                        value=msg["content"],
                        height=120,
                        key=f"edit_user_text_{msg['id']}"
                    )

                    col_save, col_cancel = st.columns(2)

                    with col_save:
                        save_edit = st.form_submit_button(
                            "Save",
                            type="primary",
                            use_container_width=True
                        )

                    with col_cancel:
                        cancel_edit = st.form_submit_button(
                            "Cancel",
                            use_container_width=True
                        )

                    if save_edit:
                        if not edited_content.strip():
                            st.warning("Message cannot be empty.")
                        else:
                            st.session_state.edit_request = {
                                "is_guest": False,
                                "id": msg["id"],
                                "content": edited_content
                            }

                            st.session_state.editing_message = None
                            st.rerun()

                    if cancel_edit:
                        st.session_state.editing_message = None
                        st.rerun()

            else:
                st.write(msg["content"])


            if msg["role"] == "assistant":
                
                col_actions, col_regen,col_spacer= st.columns(
                        [0.32, 0.06, 0.62],
                        vertical_alignment="center",
                        gap="small"
                    )

                with col_actions:
                        render_response_actions(
                            msg["content"],
                            f"user_{msg['id']}"
                        )

                with col_regen:
                        if st.button(
                            "↻",
                            key=f"regenerate_user_{msg['id']}",
                            help="Regenerate response",
                            type="tertiary"
                        ):
                            st.session_state.regenerate_request = {
                                "is_guest": False,
                                "assistant_id": msg["id"]
                            }
                            st.rerun()
                

            elif msg["role"] == "user":
                st.markdown(
                    '<div class="user-message-marker"></div>',
                    unsafe_allow_html=True
                )
                col_copy, col_edit, col_spacer = st.columns(
                    [0.08, 0.08, 0.84],
                    vertical_alignment="center",
                    gap="small"
                )

                with col_copy:
                    render_copy_only(
                        msg["content"],
                        f"user_message_{msg['id']}"
                    )

                with col_edit:
                    if st.button(
                        "✎",
                        key=f"edit_user_{msg['id']}",
                        help="Edit message",
                        type="tertiary"
                    ):
                        st.session_state.editing_message = {
                            "is_guest": False,
                            "id": msg["id"]
                        }
                        st.rerun()


 
# --- EDIT MESSAGE PROCESSOR ---

if st.session_state.get("edit_request"):

    edit_request = st.session_state.edit_request
    del st.session_state.edit_request

    try:
        is_guest_edit = edit_request["is_guest"]

        if is_guest_edit:
            chat_rows = st.session_state.guest_messages
            user_index = edit_request["index"]

            if (
                user_index < 0
                or user_index >= len(chat_rows)
                or chat_rows[user_index]["role"] != "user"
            ):
                raise ValueError("Selected user message was not found.")

            # Find the assistant response belonging to this user message
            next_user = next(
                (
                    j for j in range(user_index + 1, len(chat_rows))
                    if chat_rows[j]["role"] == "user"
                ),
                len(chat_rows)
            )

            assistant_index = next(
                (
                    j for j in range(user_index + 1, next_user)
                    if chat_rows[j]["role"] == "assistant"
                ),
                None
            )

            if assistant_index is None:
                raise ValueError("No corresponding assistant response found.")

            original_content = chat_rows[user_index]["content"]

            chat_rows[user_index]["content"] = edit_request["content"]

            st.session_state.regenerate_request = {
                "is_guest": True,
                "assistant_index": assistant_index,
                "is_edit": True,
                "edited_user_index": user_index,
                "original_content": original_content
            }

        else:
            session_id = st.session_state.active_session_id
            chat_rows = load_messages(session_id)

            user_index = next(
                (
                    i for i, msg in enumerate(chat_rows)
                    if msg["id"] == edit_request["id"]
                    and msg["role"] == "user"
                ),
                -1
            )

            if user_index == -1:
                raise ValueError("Selected user message was not found.")

            next_user = next(
                (
                    j for j in range(user_index + 1, len(chat_rows))
                    if chat_rows[j]["role"] == "user"
                ),
                len(chat_rows)
            )

            assistant_index = next(
                (
                    j for j in range(user_index + 1, next_user)
                    if chat_rows[j]["role"] == "assistant"
                ),
                None
            )

            if assistant_index is None:
                raise ValueError("No corresponding assistant response found.")

            original_content = chat_rows[user_index]["content"]

            supabase.table("chat_messages").update(
                {"content": edit_request["content"]}
            ).eq(
                "id", edit_request["id"]
            ).eq(
                "session_id", session_id
            ).eq(
                "user_id", user_id
            ).execute()

            st.session_state.regenerate_request = {
                "is_guest": False,
                "assistant_id": chat_rows[assistant_index]["id"],
                "is_edit": True,
                "edited_user_id": edit_request["id"],
                "original_content": original_content
            }

        st.rerun()

    except Exception as exc:
        st.error(f"Could not edit message: {exc}")
               


# --- REGENERATION PROCESSOR ---

if st.session_state.get("regenerate_request"):

    regen_request = st.session_state.regenerate_request
    del st.session_state.regenerate_request

    agent = None
    config = None
    checkpoint_backup = None
    checkpoint_recovery_needed = False

    try:
        # 1. Load conversation and identify selected assistant message
        is_guest_regen = regen_request["is_guest"]

        if is_guest_regen:
            chat_rows = st.session_state.guest_messages
            assistant_index = regen_request["assistant_index"]

            if (
                assistant_index <= 0
                or assistant_index >= len(chat_rows)
                or chat_rows[assistant_index]["role"] != "assistant"
            ):
                raise ValueError("Selected assistant message was not found.")

            assistant_id = None
            thread_key = f"guest-{st.session_state.guest_thread_id}"

        else:
            session_id = st.session_state.active_session_id
            chat_rows = load_messages(session_id)

            assistant_index = next(
                (
                    i for i, msg in enumerate(chat_rows)
                    if msg["id"] == regen_request["assistant_id"]
                ),
                -1
            )

            if (
                assistant_index <= 0
                or chat_rows[assistant_index]["role"] != "assistant"
            ):
                raise ValueError("Selected assistant message was not found.")

            assistant_id = chat_rows[assistant_index]["id"]
            thread_key = f"{user_id}-{session_id}"

        # 2. Find all user messages and their corresponding assistant answers
        user_indices = [
            i for i, msg in enumerate(chat_rows)
            if msg["role"] == "user"
        ]

        turns = []

        for user_index in user_indices:
            next_user_index = next(
                (
                    j for j in user_indices
                    if j > user_index
                ),
                len(chat_rows)
            )

            matching_assistant = next(
                (
                    j for j in range(user_index + 1, next_user_index)
                    if chat_rows[j]["role"] == "assistant"
                ),
                None
            )

            if matching_assistant is not None:
                turns.append((user_index, matching_assistant))

        selected_turn = next(
            (
                i for i, (u, a) in enumerate(turns)
                if a == assistant_index
            ),
            -1
        )

        if selected_turn == -1:
            raise ValueError(
                "Could not find the user message associated with this answer."
            )

        # 3. Check API keys and image requirements
        if not (GROQ_KEY or OPENROUTER_KEY):
            raise ValueError("No API key configured.")

        provider = model_mapping[selected_model_name]["provider"]
        vision_models = ["nvidia/nemotron-3.5-super-vl:free"]

        for user_index, _ in turns[selected_turn:]:
            image_data = (
                chat_rows[user_index].get("image")
                if is_guest_regen
                else chat_rows[user_index].get("image_base64")
            )

            if image_data and selected_model_id not in vision_models:
                raise ValueError(
                    "Select NVIDIA Vision & Analysis to replay "
                    "conversation turns containing images."
                )

        # 4. Build agent and retrieve checkpoint
        agent = build_agent(selected_model_id, provider)

        config = {
            "configurable": {
                "thread_id": thread_key
            }
        }

        state = agent.get_state(config)
        
        checkpoint_messages = state.values.get("messages", [])
        checkpoint_backup = list(checkpoint_messages)

        # Match the selected user turn to its human checkpoint message
        human_indices = [
            i for i, message in enumerate(checkpoint_messages)
            if (
                getattr(message, "type", None) == "human"
                or (
                    isinstance(message, dict)
                    and message.get("role") in ("user", "human")
                )
            )
        ]

        selected_user_index = turns[selected_turn][0]
        user_ordinal = user_indices.index(selected_user_index)
        

        

            

        

        prompt = chat_rows[selected_user_index]["content"]
        selected_prompt = prompt

        matching_occurrences = sum(
            1
            for idx in user_indices[:user_ordinal + 1]
            if chat_rows[idx]["content"] == selected_prompt
        )

        checkpoint_start = None
        found_occurrences = 0

        for idx in human_indices:
            message = checkpoint_messages[idx]

            content = (
                message.get("content")
                if isinstance(message, dict)
                else getattr(message, "content", None)
            )

            matches = (
                content == selected_prompt
                if isinstance(content, str)
                else isinstance(content, list) and selected_prompt in [
                    item.get("text", "")
                    for item in content
                    if isinstance(item, dict) and item.get("type") == "text"
                ]
            )

            if matches:
                found_occurrences += 1

                if found_occurrences == matching_occurrences:
                    checkpoint_start = idx
                    break

        if checkpoint_start is None:
            raise ValueError("Could not match this turn to checkpoint history.")

        checkpoint_user = checkpoint_messages[checkpoint_start]

        checkpoint_content = (
            checkpoint_user.get("content")
            if isinstance(checkpoint_user, dict)
            else getattr(checkpoint_user, "content", None)
        )

        if isinstance(checkpoint_content, str):
            if (
                checkpoint_content != prompt
                and not regen_request.get("is_edit", False)
            ):
                raise ValueError(
                    "The selected prompt does not match checkpoint history."
                )

        elif isinstance(checkpoint_content, list):
            text_parts = [
                item.get("text", "")
                for item in checkpoint_content
                if isinstance(item, dict) and item.get("type") == "text"
            ]

            if (
                prompt not in text_parts
                and not regen_request.get("is_edit", False)
            ):
                raise ValueError(
                    "The selected image prompt does not match checkpoint history."
                )

        # 5. Remove the selected turn and everything after it
        removal_ids = []

        for message in checkpoint_messages[checkpoint_start:]:
            message_id = (
                message.get("id")
                if isinstance(message, dict)
                else getattr(message, "id", None)
            )

            if not message_id:
                raise ValueError(
                    "A checkpoint message is missing its ID."
                )

            removal_ids.append(RemoveMessage(id=message_id))

        agent.update_state(
            config,
            {"messages": removal_ids}
        )

        checkpoint_recovery_needed = True

        # 6. Regenerate selected turn and replay all later turns
        updated_responses = []

        with st.spinner(
            "Regenerating answer and replaying later conversation..."
        ):
            for user_index, answer_index in turns[selected_turn:]:

                user_msg = chat_rows[user_index]
                prompt = user_msg["content"]

                original_image = (
                    user_msg.get("image")
                    if is_guest_regen
                    else user_msg.get("image_base64")
                )

                if original_image:
                    user_message = {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": vision_prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": (
                                        f"data:image/jpeg;base64,"
                                        f"{original_image}"
                                    )
                                }
                            }
                        ]
                    }
                else:
                    user_message = {
                        "role": "user",
                        "content": prompt
                    }

                    



                handler = StreamlitLanggraphHandler(
                    container=st.container(),
                    expand_new_thoughts=True,
                    show_tool_calls=True,
                    show_tool_results=True
                )

                response = handler.invoke(
                    agent=agent,
                    input={"messages": [user_message]},
                    config=config
                )

                updated_responses.append(
                    (answer_index, response)
                )

        
        # 7. Save all regenerated and replayed answers
        if is_guest_regen:
            for answer_index, response in updated_responses:
                st.session_state.guest_messages[answer_index]["content"] = response

        else:
            for answer_index, response in updated_responses:
                target_id = chat_rows[answer_index]["id"]

                supabase.table("chat_messages").update(
                    {"content": response}
                ).eq("id", target_id).eq(
                    "session_id", session_id
                ).eq(
                    "user_id", user_id
                ).execute()

        checkpoint_recovery_needed = False

        st.success("Answer regenerated and later turns replayed.")
        st.rerun()

    except Exception as exc:

        if (
            checkpoint_recovery_needed
            and agent is not None
            and config is not None
            and checkpoint_backup is not None
        ):
            try:
                agent.update_state(
                    config,
                    {"messages": checkpoint_backup}
                )
                st.warning("The original conversation checkpoint was restored.")

            except Exception as recovery_error:
                st.error(
                    f"Automatic checkpoint recovery failed: {recovery_error}"
                )

        if regen_request.get("is_edit", False):
            try:
                original_content = regen_request["original_content"]

                if is_guest_regen:
                    edited_index = regen_request["edited_user_index"]
                    st.session_state.guest_messages[edited_index]["content"] = original_content

                else:
                    edited_user_id = regen_request["edited_user_id"]

                    supabase.table("chat_messages").update(
                        {"content": original_content}
                    ).eq("id", edited_user_id).eq(
                        "session_id", session_id
                    ).eq("user_id", user_id).execute()

                st.warning("The original user message was restored.")

            except Exception as rollback_error:
                st.error(f"Could not restore the original user message: {rollback_error}")

        st.error(f"Regeneration failed: {exc}")




# --- FIXED CHAT COMPOSER ---
with st.bottom:
    chat_submission = st.chat_input(
        "Ask CraftGPT...",
        accept_file=True,
        file_type=["jpg", "jpeg", "png"],
        max_upload_size=20,
        key="craftgpt_chat_input",
        submit_mode="stop",
    )

    deepthink_enabled = st.toggle(
        "✦ Think",
        value=False,
        key="deepthink_enabled",
        help="Use higher reasoning effort for supported models."
    )

# DEFINE THESE BEFORE IMAGE PROCESSING
input_text = chat_submission.text if chat_submission else ""

uploaded_image = (
    chat_submission.files[0]
    if chat_submission and chat_submission.files
    else None
)


# --- IMAGE PROCESSING ---
img_base64 = None
image_preview = None

if uploaded_image:
    image = Image.open(uploaded_image).convert("RGB")
    image_preview = image.copy()

    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=90)
    img_base64 = base64.b64encode(buf.getvalue()).decode()

if uploaded_image and not input_text.strip():
    input_text = "Please analyze the attached image."


# Intercept long pastes (e.g., if it's over 3000 characters)
if input_text and len(input_text) > 3000:
    saved_msg = save_long_text.invoke({"text": input_text})
    input_text = (
        f"I have pasted a very long text. I saved it to `pasted_text.txt`. "
        f"Please use the `read_file` tool to read `pasted_text.txt` and answer my question. "
        f"Here is my question/context: {input_text[:500]}..." 
    )
    st.toast("📄 Long text detected! Saved to workspace to prevent crashing.")

# Suggested prompt logic
if "suggested_prompt" in st.session_state:
    input_text = st.session_state.suggested_prompt
    del st.session_state.suggested_prompt


if input_text:
    prompt = input_text

    # --- SAVE USER MESSAGE ---
    if st.session_state.temporary_chat:
        st.session_state.temporary_messages.append({
            "role": "user",
            "content": prompt,
            "image": img_base64
        })

    elif is_guest:
        st.session_state.guest_messages.append({
            "role": "user",
            "content": prompt,
            "image": img_base64
        })

    elif st.session_state.active_session_id:
        save_message(
            st.session_state.active_session_id,
            "user",
            prompt,
            img_base64
        )

        prior = load_messages(st.session_state.active_session_id)
        if len(prior) == 1:
            new_title = generate_session_title(prompt)
            update_session_title(
                st.session_state.active_session_id,
                new_title
            )

    # --- DISPLAY USER MESSAGE ---
    with st.chat_message("user", avatar="👤"):
        if image_preview is not None:
            st.image(image_preview, width=260)
        st.write(prompt)

    # --- GENERATE ASSISTANT RESPONSE ---
    with st.chat_message("assistant", avatar=SPARKLE_AVATAR):
        try:
            if img_base64:
                
                
                # --- PRIMARY: GROQ QWEN VISION ---
                response = None
                vision_errors = []
                
                vision_prompt = (
                    "Analyze the image carefully. Do not guess or invent "
                    "the identity of any person. If you cannot verify who "
                    "someone is from reliable visible context, say you cannot "
                    "determine their identity. Describe visible details and "
                    "read any text accurately. Be honest about uncertainty.\n\n"
                    + prompt
                )

                if GROQ_KEY:
                    try:
                        groq_response = requests.post(
                            "https://api.groq.com/openai/v1/chat/completions",
                            headers={
                                "Authorization": f"Bearer {GROQ_KEY}",
                                "Content-Type": "application/json"
                            },
                            json={
                                "model": "qwen/qwen3.8-27b",
                                "messages": [
                                    {
                                        "role": "user",
                                        "content": [
                                            {"type": "text", "text": vision_prompt},
                                            {
                                                "type": "image_url",
                                                "image_url": {
                                                    "url": f"data:image/jpeg;base64,{img_base64}"
                                                }
                                            }
                                        ]
                                    }
                                ],
                                "temperature": 1.0 if deepthink_enabled else 0.7,
                                "max_completion_tokens": 4000,
                                "reasoning_effort": "high" if deepthink_enabled else "none",
                                "reasoning_format": "hidden",
                                "stream": False,
                            },
                            timeout=45
                        )

                        if groq_response.ok:
                            response = (
                                groq_response.json()["choices"][0]
                                ["message"]["content"]
                            )

                        if not response:
                            vision_errors.append(
                                f"Groq Qwen returned no response: "
                                f"{groq_response.text[:500]}"
                            )

                    except Exception as exc:
                        vision_errors.append(f"Groq Qwen: {exc}")

                # --- BACKUP: NVIDIA OPENROUTER ---
                if not response and OPENROUTER_KEY:
                    try:
                        nvidia_response = requests.post(
                            "https://openrouter.ai/api/v1/chat/completions",
                            headers={
                                "Authorization": f"Bearer {OPENROUTER_KEY}",
                                "Content-Type": "application/json"
                            },
                            json={
                                "model": "nvidia/nemotron-3.5-super-vl:free",
                                "messages": [
                                    {
                                        "role": "user",
                                        "content": [
                                            {"type": "text", "text": prompt},
                                            {
                                                "type": "image_url",
                                                "image_url": {
                                                    "url": f"data:image/jpeg;base64,{img_base64}"
                                                }
                                            }
                                        ]
                                    }
                                ]
                            },
                            timeout=45
                        )

                        if nvidia_response.ok:
                            response = (
                                nvidia_response.json()["choices"][0]
                                ["message"]["content"]
                            )

                        if not response:
                            vision_errors.append(
                                f"NVIDIA returned no response: "
                                f"{nvidia_response.text[:500]}"
                            )

                    except Exception as exc:
                        vision_errors.append(f"NVIDIA: {exc}")

                # --- BOTH PROVIDERS FAILED ---
                if not response:
                    raise RuntimeError(
                        "Image analysis failed:\n"
                        + "\n".join(vision_errors)
                    )

                
                # --- TAVILY WEB VERIFICATION ---
                with st.spinner("🔎 Checking relevant information online..."):
                    search_query = (
                        f"{prompt} {response[:400]}"
                    )[:500]

                    search_results = search_web(search_query)
                    st.write("DEBUG — Tavily results:", search_results)

                # --- QWEN FINAL ANSWER WITH SEARCH RESULTS ---
                if search_results and "Web search failed:" not in search_results and "Web search unavailable:" not in search_results and "No relevant search results" not in search_results:

                    try:
                        verified_response = requests.post(
                            "https://api.groq.com/openai/v1/chat/completions",
                            headers={
                                "Authorization": f"Bearer {GROQ_KEY}",
                                "Content-Type": "application/json"
                            },
                            json={
                                "model": "qwen/qwen3.8-27b",
                                "messages": [{
                                    "role": "user",
                                    "content": (
                                        "Answer the user's question using "
                                        "the image analysis and web search "
                                        "results below.\n\n"
                                        "Do not treat search snippets as "
                                        "automatically true. Compare sources, "
                                        "avoid unsupported conclusions, and "
                                        "state uncertainty clearly.\n"
                                        "Include relevant source URLs as "
                                        "Markdown links. Never invent sources.\n\n"
                                        f"USER QUESTION:\n{prompt}\n\n"
                                        f"IMAGE ANALYSIS:\n{response}\n\n"
                                        f"WEB SEARCH RESULTS:\n{search_results}"
                                    )
                                }],
                                "temperature": 0.2,
                                "max_completion_tokens": 700,
                                "stream": False
                            },
                            timeout=45
                        )

                        if verified_response.ok:
                            final_text = (
                                verified_response.json()
                                ["choices"][0]["message"]["content"]
                            )

                            if final_text:
                                response = final_text

                    except Exception as exc:
                        vision_errors.append(
                            f"Final web verification: {exc}"
                        )



                


            else:
                # --- EXISTING GROQ / LANGGRAPH TEXT AGENT ---
                if not (GROQ_KEY or OPENROUTER_KEY):
                    st.error(
                        "No API key configured. Add GROQ_API_KEY or OPENROUTER_API_KEY to secrets."
                    )
                    st.stop()

                provider = model_mapping[selected_model_name]["provider"]
                agent = build_agent(
                    selected_model_id,
                    provider,
                    deepthink=deepthink_enabled
                )

                user_message = {
                    "role": "user",
                    "content": prompt
                }

                if st.session_state.temporary_chat:
                    if not st.session_state.temporary_thread_id:
                        st.session_state.temporary_thread_id = str(uuid.uuid4())

                    thread_key = f"temporary-{st.session_state.temporary_thread_id}"

                elif is_guest:
                    thread_key = f"guest-{st.session_state.guest_thread_id}"

                else:
                    thread_key = f"{user_id}-{st.session_state.active_session_id}"

                config = {
                    "configurable": {
                        "thread_id": thread_key
                    }
                }

                result = agent.invoke(
                    {"messages": [user_message]},
                    config=config
                )

                last_message = result["messages"][-1]
                content = last_message.content

                if isinstance(content, list):
                    response = "\n".join(
                        item if isinstance(item, str)
                        else item.get("text", "")
                        for item in content
                        if isinstance(item, str) or isinstance(item, dict)
                    )
                else:
                    response = str(content)

            # --- SAVE ASSISTANT RESPONSE ---
            if st.session_state.temporary_chat:
                st.session_state.temporary_messages.append({
                    "role": "assistant",
                    "content": response
                })

            elif is_guest:
                st.session_state.guest_messages.append({
                    "role": "assistant",
                    "content": response
                })

            elif st.session_state.active_session_id:
                save_message(
                    st.session_state.active_session_id,
                    "assistant",
                    response
                )

            st.rerun()

        except Exception as exc:
            st.error(f"Agent error: {exc}")

