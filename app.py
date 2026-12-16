import streamlit as st
from sqlalchemy import func
from database.connection import SessionLocal, init_db
from database.models import ProductionLog
from services.auth import require_login

st.set_page_config(
    
    page_title="ProdAdmin Hub",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded"
) 
require_login()

init_db()

# Ambil ringkasan total dari database
db = SessionLocal()
total_records = db.query(func.count(ProductionLog.id)).scalar() or 0
total_output = db.query(func.sum(ProductionLog.output_ok)).scalar() or 0
total_target = db.query(func.sum(ProductionLog.target)).scalar() or 0
total_reject = db.query(func.sum(ProductionLog.reject)).scalar() or 0
total_downtime = db.query(func.sum(ProductionLog.downtime_menit)).scalar() or 0
db.close()

achievement = (total_output / total_target * 100) if total_target > 0 else 0
reject_rate = (total_reject / (total_output + total_reject) * 100) if (total_output + total_reject) > 0 else 0

with st.sidebar:
    st.title("🏭 ProdAdmin Hub")
    st.caption("Versi 3.5 - Analytics & Reporting")
    st.divider()
    st.markdown("**Status Sistem:** 🟢 Online (Lokal)")
    st.markdown(f"**Database:** 🟢 Terhubung ({total_records} log)")

st.title("Dashboard Utama Admin Produksi")
st.markdown("Ringkasan akumulasi performa produksi dari seluruh catatan database.")

st.divider()

st.subheader("📊 Ringkasan Akumulasi Produksi")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(label="Total Output OK", value=f"{total_output:,} Unit", delta=f"{achievement:.1f}% dari Target")
with col2:
    st.metric(label="Total Target", value=f"{total_target:,} Unit")
with col3:
    st.metric(label="Tingkat Reject", value=f"{reject_rate:.2f}%", delta=f"{total_reject:,} Unit", delta_color="inverse")
with col4:
    st.metric(label="Total Downtime", value=f"{total_downtime:,} Menit", delta=f"{total_downtime/60:.1f} Jam", delta_color="inverse")

st.divider()
st.markdown("""
### 🧭 Panduan Modul Tersedia
* **📂 File Analyzer:** Ekstraksi & audit file Excel multi-sheet, CSV, PDF, serta scan gambar (OCR).
* **🗄️ Data Manager:** Tambah laporan produksi harian, edit tabel langsung, hapus data, dan *bulk import* CSV/Excel.
* **📈 Analytics:** Visualisasi grafik tren harian, performa per mesin, dan *export* laporan Excel otomatis.
""")