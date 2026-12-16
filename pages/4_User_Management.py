import streamlit as st
import pandas as pd
from services.auth import require_login, hash_password
from database.connection import SessionLocal
from database.models import User

st.set_page_config(page_title="User Management - ProdAdmin Hub", page_icon="👥", layout="wide")
require_login()

# Batasi hanya untuk role 'admin'
if st.session_state.get("role") != "admin":
    st.error("⛔ Akses Ditolak: Halaman ini hanya dapat diakses oleh pengguna dengan role **Admin**.")
    st.stop()

st.title("👥 User & Access Management")
st.markdown("Kelola akun pengguna, role akses (`admin` atau `operator`), dan reset password.")

db = SessionLocal()
users = db.query(User).all()

col1, col2 = st.columns([1.3, 1])

with col1:
    st.subheader("Daftar Pengguna Terdaftar")
    user_data = [{
        "ID": u.id,
        "Username": u.username,
        "Nama Lengkap": u.full_name,
        "Role": u.role.upper(),
        "Dibuat Pada": u.created_at.strftime("%Y-%m-%d %H:%M")
    } for u in users]
    st.dataframe(pd.DataFrame(user_data), use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("🗑️ Hapus Pengguna")
    deletable_users = [u.username for u in users if u.username != st.session_state["username"]]
    if deletable_users:
        del_user = st.selectbox("Pilih username yang akan dihapus:", deletable_users)
        if st.button("Hapus Akun", type="secondary"):
            target_u = db.query(User).filter(User.username == del_user).first()
            if target_u:
                db.delete(target_u)
                db.commit()
                st.success(f"Akun `{del_user}` berhasil dihapus.")
                st.rerun()
    else:
        st.caption("Tidak ada akun lain yang dapat dihapus.")

with col2:
    st.subheader("➕ Tambah Pengguna Baru")
    with st.form("form_add_user", clear_on_submit=True):
        new_username = st.text_input("Username (tanpa spasi)")
        new_fullname = st.text_input("Nama Lengkap")
        new_password = st.text_input("Password", type="password")
        new_role = st.selectbox("Role Akses", ["operator", "admin"], help="Admin: akses penuh & kelola user. Operator: input & analisis data.")

        if st.form_submit_button("Buat Akun", type="primary"):
            if not new_username or not new_fullname or not new_password:
                st.error("Semua kolom wajib diisi!")
            elif db.query(User).filter(User.username == new_username.strip()).first():
                st.error("Username sudah digunakan, pilih username lain.")
            else:
                user_obj = User(
                    username=new_username.strip(),
                    full_name=new_fullname.strip(),
                    password_hash=hash_password(new_password),
                    role=new_role
                )
                db.add(user_obj)
                db.commit()
                st.success(f"✅ Akun `{new_username}` berhasil dibuat!")
                st.rerun()

db.close()