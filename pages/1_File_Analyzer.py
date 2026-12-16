import streamlit as st
import pandas as pd
from services.extractor import (
    get_excel_sheets,
    load_data,
    analyze_structure,
    extract_text_from_pdf,
    extract_text_from_image
)
from services.auth import require_login

st.set_page_config(page_title="File Analyzer - ProdAdmin Hub", page_icon="📂", layout="wide")
require_login()

st.title("📂 File Analyzer & Multi-Format Extractor")
st.markdown("Unggah laporan produksi (**Excel, CSV, PDF, atau Gambar/Scan**) untuk ekstraksi dan analisis data.")

uploaded_file = st.file_uploader(
    "Pilih file dokumen atau laporan",
    type=["xlsx", "xls", "csv", "pdf", "png", "jpg", "jpeg"]
)

if uploaded_file is not None:
    filename = uploaded_file.name.lower()
    st.divider()

    try:
        # ==========================================
        # JALUR 1: FILE TABULAR (EXCEL & CSV)
        # ==========================================
        if filename.endswith(('.xlsx', '.xls', '.csv')):
            sheets = get_excel_sheets(uploaded_file)
            selected_sheet = None

            if sheets:
                st.success(f"File Excel terdeteksi dengan **{len(sheets)} sheet**.")
                selected_sheet = st.selectbox("Pilih Sheet yang ingin dianalisis:", sheets)

            df = load_data(uploaded_file, sheet_name=selected_sheet)

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Total Baris", f"{df.shape[0]:,}")
            col2.metric("Total Kolom", f"{df.shape[1]:,}")
            col3.metric("Total Sel Kosong", f"{df.isnull().sum().sum():,}")
            col4.metric("Baris Duplikat", f"{df.duplicated().sum():,}")

            tab1, tab2, tab3 = st.tabs(["📋 Preview Data", "🔍 Analisis Struktur Kolom", "🧹 Pembersihan & Export"])

            with tab1:
                jumlah_baris = st.slider("Jumlah baris ditampilkan:", min_value=5, max_value=100, value=20)
                st.dataframe(df.head(jumlah_baris), use_container_width=True)

            with tab2:
                st.dataframe(analyze_structure(df), use_container_width=True)
                numeric_cols = df.select_dtypes(include=['number']).columns
                if len(numeric_cols) > 0:
                    st.subheader("Ringkasan Statistik Kolom Angka")
                    st.dataframe(df[numeric_cols].describe().round(2), use_container_width=True)

            with tab3:
                df_cleaned = df.copy()
                if st.checkbox("Hapus baris duplikat otomatis"):
                    df_cleaned = df_cleaned.drop_duplicates()
                if st.checkbox("Hapus baris yang seluruh kolomnya kosong"):
                    df_cleaned = df_cleaned.dropna(how='all')

                st.write(f"Jumlah baris setelah pembersihan: **{len(df_cleaned):,}** baris.")
                csv_data = df_cleaned.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="⬇️ Download Data Bersih (CSV)",
                    data=csv_data,
                    file_name=f"cleaned_{uploaded_file.name.split('.')[0]}.csv",
                    mime="text/csv"
                )

        # ==========================================
        # JALUR 2: DOKUMEN PDF
        # ==========================================
        elif filename.endswith('.pdf'):
            pages_data = extract_text_from_pdf(uploaded_file)
            st.success(f"Dokumen PDF berhasil dibaca (**{len(pages_data)} halaman**).")

            full_text = ""
            for item in pages_data:
                with st.expander(f"📄 Halaman {item['halaman']}", expanded=(item['halaman'] == 1)):
                    if item['teks']:
                        st.text_area(
                            label=f"Teks Halaman {item['halaman']}",
                            value=item['teks'],
                            height=250,
                            key=f"pdf_page_{item['halaman']}"
                        )
                        full_text += f"--- HALAMAN {item['halaman']} ---\n{item['teks']}\n\n"
                    else:
                        st.warning("Halaman ini tidak memiliki teks digital (kemungkinan PDF hasil scan gambar).")

            if full_text:
                st.download_button(
                    label="⬇️ Download Semua Teks PDF (.txt)",
                    data=full_text.encode('utf-8'),
                    file_name=f"extracted_{uploaded_file.name.split('.')[0]}.txt",
                    mime="text/plain"
                )

        # ==========================================
        # JALUR 3: GAMBAR / SCAN (OCR)
        # ==========================================
        elif filename.endswith(('.png', '.jpg', '.jpeg')):
            with st.spinner("Sedang memindai teks dari gambar menggunakan OCR..."):
                extracted_text, image = extract_text_from_image(uploaded_file)

            col_img, col_txt = st.columns(2)
            with col_img:
                st.subheader("🖼️ Gambar Asli")
                st.image(image, use_container_width=True)

            with col_txt:
                st.subheader("📝 Hasil Ekstraksi Teks (OCR)")
                edited_text = st.text_area(
                    "Anda dapat mengoreksi hasil pembacaan OCR di bawah ini:",
                    value=extracted_text,
                    height=350
                )
                st.download_button(
                    label="⬇️ Download Hasil OCR (.txt)",
                    data=edited_text.encode('utf-8'),
                    file_name=f"ocr_{uploaded_file.name.split('.')[0]}.txt",
                    mime="text/plain"
                )

    except Exception as e:
        st.error(f"Terjadi kesalahan: {e}")
else:
    st.info("👆 Silakan unggah file Excel, CSV, PDF, atau Gambar (PNG/JPG) di atas.")