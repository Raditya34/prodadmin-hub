import streamlit as st
import pandas as pd
import plotly.express as px
from database.connection import SessionLocal, init_db
from database.models import ProductionLog
from services.reporter import generate_excel_report
from services.auth import require_login

st.set_page_config(page_title="Analytics Dashboard - ProdAdmin Hub", page_icon="📈", layout="wide")
init_db()
require_login()

st.title("📈 Production Analytics & Report Generator")
st.markdown("Pantau kinerja produksi, tren output, tingkat *reject*, dan unduh laporan manajemen.")

# Ambil data dari database
db = SessionLocal()
records = db.query(ProductionLog).order_by(ProductionLog.tanggal.asc()).all()
db.close()

if not records:
    st.warning("Belum ada data di database. Silakan masukkan data terlebih dahulu di halaman **Data Manager**.")
    st.stop()

# Konversi ke DataFrame
df = pd.DataFrame([{
    "Tanggal": pd.to_datetime(r.tanggal),
    "Shift": r.shift,
    "Line / Mesin": r.line_mesin,
    "Nama Produk": r.nama_produk,
    "Target": r.target,
    "Output OK": r.output_ok,
    "Reject": r.reject,
    "Downtime (Menit)": r.downtime_menit,
    "Catatan": r.catatan or ""
} for r in records])

# ==========================================
# FILTER RENTANG TANGGAL & LINE
# ==========================================
with st.expander("🔍 Filter Data Analisis", expanded=True):
    col_f1, col_f2, col_f3 = st.columns(3)
    min_date, max_date = df["Tanggal"].min().date(), df["Tanggal"].max().date()
    
    with col_f1:
        date_range = st.date_input("Rentang Tanggal:", value=(min_date, max_date))
    with col_f2:
        selected_lines = st.multiselect("Pilih Line / Mesin:", options=df["Line / Mesin"].unique(), default=df["Line / Mesin"].unique())
    with col_f3:
        selected_shifts = st.multiselect("Pilih Shift:", options=df["Shift"].unique(), default=df["Shift"].unique())

# Terapkan filter
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_d, end_d = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
    df_filtered = df[(df["Tanggal"] >= start_d) & (df["Tanggal"] <= end_d)]
else:
    df_filtered = df.copy()

df_filtered = df_filtered[
    (df_filtered["Line / Mesin"].isin(selected_lines)) &
    (df_filtered["Shift"].isin(selected_shifts))
]

if df_filtered.empty:
    st.info("Tidak ada data yang cocok dengan filter yang dipilih.")
    st.stop()

st.divider()

# ==========================================
# KARTU KPI UTAMA
# ==========================================
total_target = df_filtered["Target"].sum()
total_ok = df_filtered["Output OK"].sum()
total_reject = df_filtered["Reject"].sum()
total_downtime = df_filtered["Downtime (Menit)"].sum()

achievement_rate = (total_ok / total_target * 100) if total_target > 0 else 0
reject_rate = (total_reject / (total_ok + total_reject) * 100) if (total_ok + total_reject) > 0 else 0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Output OK", f"{total_ok:,} Unit", f"{achievement_rate:.1f}% dari Target")
k2.metric("Total Target", f"{total_target:,} Unit")
k3.metric("Total Reject", f"{total_reject:,} Unit", f"{reject_rate:.2f}% Reject Rate", delta_color="inverse")
k4.metric("Total Downtime", f"{total_downtime:,} Menit", f"{total_downtime/60:.1f} Jam", delta_color="inverse")

st.divider()

# ==========================================
# VISUALISASI GRAFIK PLOTLY
# ==========================================
col_chart1, col_chart2 = st.columns(2)

with col_chart1:
    st.subheader("📊 Tren Target vs Output Harian")
    daily_trend = df_filtered.groupby("Tanggal", as_index=False)[["Target", "Output OK"]].sum()
    fig_trend = px.line(
        daily_trend,
        x="Tanggal",
        y=["Target", "Output OK"],
        markers=True,
        color_discrete_map={"Target": "#94a3b8", "Output OK": "#10b981"}
    )
    st.plotly_chart(fig_trend, use_container_width=True)

with col_chart2:
    st.subheader("⚙️ Perbandingan Output & Reject per Line")
    line_perf = df_filtered.groupby("Line / Mesin", as_index=False)[["Output OK", "Reject"]].sum()
    fig_line = px.bar(
        line_perf,
        x="Line / Mesin",
        y=["Output OK", "Reject"],
        barmode="group",
        color_discrete_map={"Output OK": "#3b82f6", "Reject": "#ef4444"}
    )
    st.plotly_chart(fig_line, use_container_width=True)

col_chart3, col_chart4 = st.columns(2)

with col_chart3:
    st.subheader("⏱️ Distribusi Downtime per Mesin (Menit)")
    downtime_df = df_filtered.groupby("Line / Mesin", as_index=False)["Downtime (Menit)"].sum()
    fig_dt = px.pie(downtime_df, names="Line / Mesin", values="Downtime (Menit)", hole=0.4)
    st.plotly_chart(fig_dt, use_container_width=True)

with col_chart4:
    st.subheader("📦 Kontribusi Output per Produk")
    prod_df = df_filtered.groupby("Nama Produk", as_index=False)["Output OK"].sum()
    fig_prod = px.bar(prod_df, x="Output OK", y="Nama Produk", orientation="h", color="Output OK")
    st.plotly_chart(fig_prod, use_container_width=True)

st.divider()

# ==========================================
# EXPORT LAPORAN OTOMATIS
# ==========================================
st.subheader("📑 Export Laporan Otomatis")
col_exp1, col_exp2 = st.columns([1, 3])

# Format ulang tanggal ke string agar rapi saat diekspor
df_export = df_filtered.copy()
df_export["Tanggal"] = df_export["Tanggal"].dt.strftime("%Y-%m-%d")

excel_bytes = generate_excel_report(df_export)
with col_exp1:
    st.download_button(
        label="📥 Download Laporan Excel (.xlsx)",
        data=excel_bytes,
        file_name="Laporan_Produksi_ProdAdmin.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary"
    )
with col_exp2:
    st.caption("File Excel otomatis berisi 2 sheet: **Ringkasan KPI per Line** (lengkap dengan persentase pencapaian & reject rate) serta **Detail Produksi**.")