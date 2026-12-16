import pandas as pd
import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io
import os

# Arahkan ke lokasi tesseract.exe di Windows (sesuaikan jika folder instalasi berbeda)
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if os.path.exists(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

def get_excel_sheets(uploaded_file):
    """Mengambil daftar nama sheet jika file adalah Excel."""
    if uploaded_file.name.lower().endswith(('.xlsx', '.xls')):
        excel_file = pd.ExcelFile(uploaded_file)
        return excel_file.sheet_names
    return None

def load_data(uploaded_file, sheet_name=None):
    """Membaca file CSV atau Excel menjadi DataFrame Pandas."""
    filename = uploaded_file.name.lower()
    
    if filename.endswith('.csv'):
        try:
            df = pd.read_csv(uploaded_file)
            if df.shape[1] == 1:
                uploaded_file.seek(0)
                df = pd.read_csv(uploaded_file, sep=';')
            return df
        except Exception as e:
            raise ValueError(f"Gagal membaca CSV: {e}")
            
    elif filename.endswith(('.xlsx', '.xls')):
        return pd.read_excel(uploaded_file, sheet_name=sheet_name)
    
    else:
        raise ValueError("Format file tabular tidak didukung.")

def analyze_structure(df):
    """Menganalisis struktur kolom, tipe data, dan data kosong."""
    summary = pd.DataFrame({
        "Nama Kolom": df.columns,
        "Tipe Data": df.dtypes.astype(str).values,
        "Data Terisi": df.notnull().sum().values,
        "Data Kosong (Null)": df.isnull().sum().values,
        "Persentase Kosong (%)": (df.isnull().mean() * 100).round(2).values,
        "Contoh Nilai": [df[col].dropna().iloc[0] if not df[col].dropna().empty else "-" for col in df.columns]
    })
    return summary

def extract_text_from_pdf(uploaded_file):
    """Mengekstrak teks per halaman dari dokumen PDF."""
    pdf_bytes = uploaded_file.read()
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    
    extracted_pages = []
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        text = page.get_text("text")
        extracted_pages.append({
            "halaman": page_num + 1,
            "teks": text.strip()
        })
    return extracted_pages

def extract_text_from_image(uploaded_file):
    """Mengekstrak teks dari gambar/scan menggunakan Tesseract OCR."""
    if not os.path.exists(TESSERACT_PATH):
        raise FileNotFoundError(
            "Tesseract OCR belum terinstal di 'C:\\Program Files\\Tesseract-OCR\\tesseract.exe'. "
            "Silakan instal Tesseract OCR untuk Windows terlebih dahulu."
        )
    image = Image.open(uploaded_file)
    text = pytesseract.image_to_string(image)
    return text.strip(), image