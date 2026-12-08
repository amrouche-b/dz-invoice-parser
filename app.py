import streamlit as st
import pandas as pd
import tempfile
import os
from extract_invoice import extract_invoice  # نستورد الدالة من الملف السابق

st.set_page_config(
    page_title="Invoice Parser DZ",
    page_icon="📄",
    layout="wide"
)

st.title("📄 Invoice Parser DZ")
st.markdown("### Extract data from Algerian invoices (PDF → Excel)")
st.markdown("Upload one or more PDF invoices, and download the extracted data as Excel.")

uploaded_files = st.file_uploader(
    "Choose PDF invoice files",
    type=["pdf"],
    accept_multiple_files=True
)

if uploaded_files:
    if st.button("Extract Data", type="primary"):
        all_results = []
        progress_bar = st.progress(0)
        status_text = st.empty()

        for i, uploaded_file in enumerate(uploaded_files):
            status_text.text(f"Processing: {uploaded_file.name} ({i+1}/{len(uploaded_files)})")

            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(uploaded_file.read())
                tmp_path = tmp.name

            try:
                result = extract_invoice(tmp_path)
                result["file"] = uploaded_file.name  
                all_results.append(result)
            except Exception as e:
                st.error(f"Error processing {uploaded_file.name}: {e}")
            finally:
                os.unlink(tmp_path)  

            progress_bar.progress((i + 1) / len(uploaded_files))

        status_text.text("Done!")

        if all_results:
            df = pd.DataFrame(all_results)

            
            st.subheader("Extracted Data")
            st.dataframe(df, use_container_width=True)

            
            col1, col2, col3 = st.columns(3)
            col1.metric("Files Processed", len(df))
            col2.metric("NIF Found", df["nif"].notna().sum())
            col3.metric("Total TTC Found", df["total_ttc"].notna().sum())

            
            output_path = "extracted_invoices.xlsx"
            df.to_excel(output_path, index=False)

            with open(output_path, "rb") as f:
                st.download_button(
                    label="📥 Download Excel",
                    data=f,
                    file_name="extracted_invoices.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="primary"
                )

            
            os.unlink(output_path)