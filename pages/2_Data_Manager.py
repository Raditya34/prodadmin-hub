import streamlit as st
import pandas as pd
from datetime import date
from database.connection import SessionLocal, init_db
from database.models import ProductionLog
from services.auth import require_login

st.set_page_config(page_title="Data Manager - ProdAdmin Hub", page_icon="🗄️", layout="wide")

# Pastikan tabel database sudah terbentuk
init_db()
require_login()

st.title("🗄️ Production Data Manager (CRUD)")
st.markdown("Kelola, tambah, perbarui, dan hapus catatan data produksi harian secara terpusat.")

tab1, tab2, tab3 = st.tabs([
    "📋 Kelola & Edit Data (CRUD)",
    "➕ Input Laporan Harian",
    "📥 Import dari Excel / CSV"
])

# ==========================================
# TAB 1: READ, FILTER, UPDATE & DELETE
# ==========================================
with tab1:
    db = SessionLocal()
    records = db.query(ProductionLog).order_by(ProductionLog.tanggal.desc(), ProductionLog.id.desc()).all()

    if not records:
        st.info("Belum ada data produksi di database. Silakan tambahkan lewat tab **Input Laporan Harian** atau **Import dari Excel / CSV**.")
    else:
        # Ubah data database menjadi DataFrame
        data_list = [{
            "ID": r.id,
            "Tanggal": r.tanggal,
            "Shift": r.shift,
            "Line / Mesin": r.line_mesin,
            "Nama Produk": r.nama_produk,
            "Target": r.target,
            "Output OK": r.output_ok,
            "Reject": r.reject,
            "Downtime (Menit)": r.downtime_menit,
            "Catatan": r.catatan or ""
        } for r in records]
        df = pd.DataFrame(data_list)

        # Filter Pencarian Cepat
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            filter_shift = st.multiselect("Filter Shift:", options=df["Shift"].unique(), default=df["Shift"].unique())
        with col_f2:
            search_produk = st.text_input("Cari Nama Produk / Line:", placeholder="Ketik kata kunci...")

        df_filtered = df[df["Shift"].isin(filter_shift)]
        if search_produk:
            mask = (
                df_filtered["Nama Produk"].str.contains(search_produk, case=False, na=False) |
                df_filtered["Line / Mesin"].str.contains(search_produk, case=False, na=False)
            )
            df_filtered = df_filtered[mask]

        st.markdown("💡 *Klik dua kali pada sel di bawah untuk mengedit data secara langsung (kecuali kolom ID), lalu klik **Simpan Perubahan**.*")

        # Tabel Interaktif untuk Edit (Update)
        edited_df = st.data_editor(
            df_filtered,
            use_container_width=True,
            hide_index=True,
            disabled=["ID"]
        )

        col_btn1, col_btn2 = st.columns([1, 3])
        with col_btn1:
            if st.button("💾 Simpan Perubahan Edit", type="primary"):
                for _, row in edited_df.iterrows():
                    item = db.query(ProductionLog).filter(ProductionLog.id == row["ID"]).first()
                    if item:
                        item.tanggal = row["Tanggal"]
                        item.shift = row["Shift"]
                        item.line_mesin = row["Line / Mesin"]
                        item.nama_produk = row["Nama Produk"]
                        item.target = int(row["Target"])
                        item.output_ok = int(row["Output OK"])
                        item.reject = int(row["Reject"])
                        item.downtime_menit = int(row["Downtime (Menit)"])
                        item.catatan = row["Catatan"]
                db.commit()
                st.success("✅ Perubahan berhasil disimpan ke database!")
                st.rerun()

        st.divider()

        # Bagian Hapus Data (Delete)
        with st.expander("🗑️ Hapus Data Produksi"):
            id_to_delete = st.selectbox("Pilih ID data yang akan dihapus:", df["ID"].tolist())
            if st.session_state.get("role") == "admin":
                st.warning("⚠️ Hati-hati! Data yang dihapus tidak dapat dikembalikan.")
                if st.button("Hapus Permanen", type="secondary"):
                    item_del = db.query(ProductionLog).filter(ProductionLog.id == id_to_delete).first()
                    if item_del:
                        db.delete(item_del)
                        db.commit()
                        st.warning(f"Data dengan ID {id_to_delete} telah dihapus.")
                        st.rerun()
            if st.button("Hapus Permanen", type="secondary"):
                item_del = db.query(ProductionLog).filter(ProductionLog.id == id_to_delete).first()
                if item_del:
                    db.delete(item_del)
                    db.commit()
                    st.warning(f"Data dengan ID {id_to_delete} telah dihapus.")
                    st.rerun()
    db.close()

# ==========================================
# TAB 2: CREATE (INPUT MANUAL)
# ==========================================
with tab2:
    st.subheader("Form Input Data Produksi")
    with st.form("form_input_produksi", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        tgl = c1.date_input("Tanggal Produksi", value=date.today())
        shift = c2.selectbox("Shift", ["Shift 1", "Shift 2", "Shift 3"])
        line = c3.text_input("Line / Mesin", placeholder="Contoh: Line A")

        c4, c5, c6, c7 = st.columns(4)
        produk = c4.text_input("Nama Produk", placeholder="Contoh: Part X-100")
        target = c5.number_input("Target (Unit)", min_value=0, step=10, value=500)
        output_ok = c6.number_input("Output OK (Unit)", min_value=0, step=10, value=480)
        reject = c7.number_input("Reject (Unit)", min_value=0, step=1, value=5)

        c8, c9 = st.columns([1, 2])
        downtime = c8.number_input("Downtime (Menit)", min_value=0, step=5, value=0)
        catatan = c9.text_input("Catatan Kendala (Opsional)", placeholder="Contoh: Ganti mold 15 menit")

        submitted = st.form_submit_button("Simpan ke Database", type="primary")
        if submitted:
            if not line or not produk:
                st.error("Kolom **Line / Mesin** dan **Nama Produk** wajib diisi!")
            else:
                db = SessionLocal()
                new_log = ProductionLog(
                    tanggal=tgl,
                    shift=shift,
                    line_mesin=line,
                    nama_produk=produk,
                    target=target,
                    output_ok=output_ok,
                    reject=reject,
                    downtime_menit=downtime,
                    catatan=catatan
                )
                new_log.created_by = st.session_state["username"]
                db.add(new_log)
                db.commit()
                db.close()
                st.success("✅ Data produksi berhasil ditambahkan!")

# ==========================================
# TAB 3: BULK IMPORT DARI EXCEL / CSV
# ==========================================
with tab3:
    st.subheader("Import Massal dari Excel / CSV ke Database")
    st.markdown("Unduh template di bawah ini agar nama kolom sesuai dengan struktur database:")

    # Buat template CSV otomatis untuk didownload user
    template_df = pd.DataFrame([{
        "tanggal": str(date.today()),
        "shift": "Shift 1",
        "line_mesin": "Line A",
        "nama_produk": "Produk Contoh",
        "target": 1000,
        "output_ok": 980,
        "reject": 10,
        "downtime_menit": 15,
        "catatan": "Lancar"
    }])
    st.download_button(
        label="⬇️ Download Template Import (.csv)",
        data=template_df.to_csv(index=False).encode("utf-8"),
        file_name="template_import_produksi.csv",
        mime="text/csv"
    )

    import_file = st.file_uploader("Upload file Excel/CSV sesuai template", type=["xlsx", "csv"])
    if import_file:
        try:
            df_imp = pd.read_csv(import_file) if import_file.name.endswith(".csv") else pd.read_excel(import_file)
            st.dataframe(df_imp.head(10), use_container_width=True)

            if st.button("🚀 Masukkan Semua Baris ke Database", type="primary"):
                db = SessionLocal()
                count = 0
                for _, row in df_imp.iterrows():
                    log = ProductionLog(
                        tanggal=pd.to_datetime(row["tanggal"]).date(),
                        shift=str(row["shift"]),
                        line_mesin=str(row["line_mesin"]),
                        nama_produk=str(row["nama_produk"]),
                        target=int(row.get("target", 0)),
                        output_ok=int(row.get("output_ok", 0)),
                        reject=int(row.get("reject", 0)),
                        downtime_menit=int(row.get("downtime_menit", 0)),
                        catatan=str(row.get("catatan", ""))
                    )
                    db.add(log)
                    count += 1
                db.commit()
                db.close()
                st.success(f"🎉 Berhasil mengimpor **{count} baris** data ke database!")
        except Exception as e:
            st.error(f"Gagal mengimpor file. Pastikan nama kolom sesuai template. Detail error: {e}")