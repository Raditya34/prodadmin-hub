import pandas as pd
import io

def generate_excel_report(df):
    """Membuat file Excel multi-sheet berisi ringkasan KPI dan data detail."""
    output = io.BytesIO()
    
    # Buat tabel ringkasan per Line / Mesin
    summary_line = df.groupby("Line / Mesin", as_index=False).agg(
        Total_Target=("Target", "sum"),
        Total_Output_OK=("Output OK", "sum"),
        Total_Reject=("Reject", "sum"),
        Total_Downtime_Menit=("Downtime (Menit)", "sum")
    )
    summary_line["Pencapaian (%)"] = (
        (summary_line["Total_Output_OK"] / summary_line["Total_Target"]) * 100
    ).fillna(0).round(2)
    summary_line["Reject Rate (%)"] = (
        (summary_line["Total_Reject"] / (summary_line["Total_Output_OK"] + summary_line["Total_Reject"])) * 100
    ).fillna(0).round(2)

    # Tulis ke file Excel dalam memori menggunakan openpyxl
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_line.to_excel(writer, sheet_name="Ringkasan_KPI_Line", index=False)
        df.to_excel(writer, sheet_name="Detail_Produksi", index=False)

    return output.getvalue()