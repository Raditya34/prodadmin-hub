import hashlib
import os
import streamlit as st
from database.connection import SessionLocal, init_db
from database.models import User

def hash_password(password: str) -> str:
    """Mengenkripsi password menggunakan SHA-256 dengan random salt."""
    salt = os.urandom(16).hex()
    pwd_hash = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return f"{salt}${pwd_hash}"

def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Memverifikasi kecocokan password input dengan hash di database."""
    try:
        salt, pwd_hash = stored_hash.split("$")
        check_hash = hashlib.sha256((salt + plain_password).encode("utf-8")).hexdigest()
        return check_hash == pwd_hash
    except ValueError:
        return False

def ensure_default_admin():
    """Membuat akun default (admin / admin123) jika belum ada user sama sekali."""
    init_db()
    db = SessionLocal()
    if db.query(User).count() == 0:
        default_admin = User(
            username="admin",
            full_name="Administrator Produksi",
            password_hash=hash_password("admin123"),
            role="admin"
        )
        db.add(default_admin)
        db.commit()
    db.close()

def require_login():
    """Menampilkan form login jika user belum masuk, serta tombol logout di sidebar."""
    ensure_default_admin()

    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False

    if not st.session_state["authenticated"]:
        st.title("🔐 Login — ProdAdmin Hub")
        st.markdown("Silakan masuk menggunakan akun Anda untuk mengakses sistem produksi.")

        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Masuk", type="primary")

            if submit:
                db = SessionLocal()
                user = db.query(User).filter(User.username == username.strip()).first()
                db.close()

                if user and verify_password(password, user.password_hash):
                    st.session_state["authenticated"] = True
                    st.session_state["username"] = user.username
                    st.session_state["full_name"] = user.full_name
                    st.session_state["role"] = user.role
                    st.rerun()
                else:
                    st.error("❌ Username atau password salah!")

        st.info("💡 **Akun Default Awal:** Username `admin` | Password `admin123` (Segera ganti setelah login).")
        st.stop()  # Hentikan render halaman di bawahnya jika belum login

    # Jika sudah login, tampilkan info akun & tombol Logout di sidebar
    with st.sidebar:
        st.divider()
        st.markdown(f"👤 **{st.session_state['full_name']}**")
        st.caption(f"Username: `{st.session_state['username']}` | Role: **{st.session_state['role'].upper()}**")
        if st.button("🚪 Logout", use_container_width=True):
            for key in ["authenticated", "username", "full_name", "role"]:
                st.session_state.pop(key, None)
            st.rerun()