import os
import streamlit as st
import pandas as pd
from google import genai
from dotenv import load_dotenv
from services.auth import require_login
from database.connection import SessionLocal
from database.models import ProductionLog
from services.extractor import (
    get_excel_sheets,
    load_data,
    extract_text_from_pdf,
    extract_text_from_image
)

load_dotenv()

st.set_page_config(page_title="AI Assistant - ProdAdmin Hub", page_icon="🤖", layout="wide")
require_login()

st.title("🤖 AI Production Data Assistant")
st.markdown("Asisten cerdas untuk menganalisis data produksi di database maupun membedah isi dokumen/laporan.")

# Ambil API Key dari .env / Streamlit Secrets, atau input manual di sidebar
api_key = os.getenv("GEMINI_API_KEY", "")
if not api_key:
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        api_key = ""

with st.sidebar:
    st.divider()
    st.subheader("🔑 Konfigurasi AI")
    if not api_key:
        api_key = st.text_input("Masukkan Gemini API Key:", type="password", help="Dapatkan gratis di aistudio.google.com")
    else:
        st.success("Gemini API Key aktif ✅")

if not api_key:
    st.warning("⚠️ Masukkan **Gemini API Key** di sidebar sebelah kiri (atau simpan di Secrets dengan nama `GEMINI_API_KEY`) untuk mulai menggunakan asisten AI.")
    st.stop()

# Inisialisasi client Gemini
client = genai.Client(api_key=api_key)

# ==========================================
# PILIH SUMBER KONTEKS DATA
# ==========================================
mode = st.radio(
    "Pilih sumber data yang ingin dianalisis AI:",
    ["🗄️ Data Produksi di Database", "📂 Upload File / Dokumen Baru"],
    horizontal=True
)

context_data = ""

if mode == "🗄️ Data Produksi di Database":
    db = SessionLocal()
    records = db.query(ProductionLog).order_by(ProductionLog.tanggal.desc()).limit(200).all()
    db.close()

    if not records:
        st.info("Database masih kosong. Tambahkan data di **Data Manager** terlebih dahulu.")
        st.stop()

    df_db = pd.DataFrame([{
        "Tanggal": str(r.tanggal),
        "Shift": r.shift,
        "Line": r.line_mesin,
        "Produk": r.nama_produk,
        "Target": r.target,
        "Output_OK": r.output_ok,
        "Reject": r.reject,
        "Downtime_Menit": r.downtime_menit,
        "Catatan": r.catatan or "-"
    } for r in records])

    with st.expander(f"👀 Lihat Data Database yang Dikirim ke AI ({len(df_db)} baris terbaru)"):
        st.dataframe(df_db, use_container_width=True)

    context_data = f"Berikut adalah data catatan produksi terbaru dalam format CSV:\n\n{df_db.to_csv(index=False)}"

else:
    uploaded_file = st.file_uploader(
        "Unggah file untuk dianalisis AI (Excel, CSV, PDF, atau Gambar/Scan)",
        type=["xlsx", "xls", "csv", "pdf", "png", "jpg", "jpeg"]
    )
    if uploaded_file:
        fname = uploaded_file.name.lower()
        try:
            if fname.endswith(('.xlsx', '.xls', '.csv')):
                sheets = get_excel_sheets(uploaded_file)
                sheet = st.selectbox("Pilih Sheet:", sheets) if sheets else None
                df_file = load_data(uploaded_file, sheet_name=sheet)
                st.dataframe(df_file.head(15), use_container_width=True)
                # Batasi maksimal 250 baris pertama agar efisien
                context_data = f"Isi file tabular ({uploaded_file.name}):\n\n{df_file.head(250).to_csv(index=False)}"

            elif fname.endswith('.pdf'):
                pages = extract_text_from_pdf(uploaded_file)
                combined_pdf = "\n".join([f"[Hal {p['halaman']}] {p['teks']}" for p in pages])
                context_data = f"Isi dokumen PDF ({uploaded_file.name}):\n\n{combined_pdf[:15000]}"
                st.success(f"PDF berhasil dibaca ({len(pages)} halaman).")

            elif fname.endswith(('.png', '.jpg', '.jpeg')):
                ocr_text, img = extract_text_from_image(uploaded_file)
                st.image(img, width=300)
                context_data = f"Hasil pembacaan OCR dari gambar ({uploaded_file.name}):\n\n{ocr_text}"
                st.success("Teks pada gambar berhasil diekstrak.")
        except Exception as e:
            st.error(f"Gagal memproses file: {e}")
            st.stop()
    else:
        st.info("👆 Unggah file terlebih dahulu untuk mulai bertanya.")
        st.stop()

st.divider()

# ==========================================
# ANTARMUKA CHAT DENGAN AI
# ==========================================
st.subheader("💬 Diskusi & Analisis")

# Tombol prompt cepat (Quick Prompts)
col_q1, col_q2, col_q3 = st.columns(3)
quick_prompt = None
if col_q1.button("📊 Ringkas Performa & Anomali", use_container_width=True):
    quick_prompt = "Berikan ringkasan performa utama, angka total penting, serta temuan anomali atau masalah yang paling menonjol dari data ini."
if col_q2.button("⚠️ Analisis Penyebab Reject & Downtime", use_container_width=True):
    quick_prompt = "Identifikasi penyebab utama reject dan downtime berdasarkan angka serta kolom catatan, lalu berikan rekomendasi perbaikannya."
if col_q3.button("📝 Buat Draf Laporan Briefing", use_container_width=True):
    quick_prompt = "Buatkan draf laporan singkat yang rapi untuk bahan briefing evaluasi produksi kepada manajemen."

# Simpan riwayat chat di session_state
if "ai_messages" not in st.session_state:
    st.session_state.ai_messages = []

for msg in st.session_state.ai_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_prompt = st.chat_input("Tanyakan apa saja tentang data di atas...")
final_prompt = quick_prompt or user_prompt

if final_prompt:
    st.session_state.ai_messages.append({"role": "user", "content": final_prompt})
    with st.chat_message("user"):
        st.markdown(final_prompt)

    with st.chat_message("assistant"):
        with st.spinner("AI sedang menganalisis data..."):
            try:
                system_instruction = (
                    "Anda adalah Asisten Ahli Analisis Produksi & Manufaktur untuk aplikasi ProdAdmin Hub. "
                    "Jawab pertanyaan pengguna secara akurat, ringkas, dan terstruktur dalam Bahasa Indonesia "
                    "berdasarkan data konteks yang diberikan. Sertakan angka spesifik jika tersedia."
                )
                full_prompt = f"{system_instruction}\n\n--- DATA KONTEKS ---\n{context_data}\n\n--- PERTANYAAN USER ---\n{final_prompt}"
                
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=full_prompt,
                )
                answer = response.text
                st.markdown(answer)
                st.session_state.ai_messages.append({"role": "assistant", "content": answer})
            except Exception as e:
                st.error(f"Gagal menghubungi Gemini AI: {e}")

if st.session_state.ai_messages:
    if st.button("🗑️ Bersihkan Riwayat Chat"):
        st.session_state.ai_messages = []
        st.rerun()