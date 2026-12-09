import streamlit as st
import pandas as pd
import tempfile
import os
from extract_invoice import extract_invoice

# ===== 1. Page Configuration =====
st.set_page_config(
    page_title="DZ Invoice Extractor",
    page_icon="logo.png", # إذا كان لديك لوجو، ضعه في المجلد. أو استخدم "F" كحرف أول
    layout="wide",
    initial_sidebar_state="expanded"
)

# ===== 2. Hide Streamlit Branding =====
hide_streamlit_style = """
            <style>
            #MainMenu {visibility: hidden;}
            footer {visibility: hidden;}
            .stDeployButton {display:none;}
            /* إخفاء شريط Streamlit العلوي دون إخفاء زر القائمة الجانبية */
            header[data-testid="stHeader"] {
                background: rgba(0,0,0,0);
            }
            </style>
            """
st.markdown(hide_streamlit_style, unsafe_allow_html=True)
# ===== 3. Sidebar =====
with st.sidebar:
    st.title("DZ Invoice Extractor")
    st.markdown("""
    **Bienvenue sur votre outil d'extraction de factures.**
    
    Cet outil est conçu pour les cabinets comptables en Algérie. Il permet de :
    - Gagner du temps sur la saisie manuelle.
    - Extraire les données avec précision (NIF, TVA, TTC).
    - Exporter les résultats vers Excel.
    
    **Comment l'utiliser :**
    1. Chargez vos factures (PDF).
    2. Cliquez sur "Extraire les données".
    3. Téléchargez votre fichier Excel.
    """)
    st.divider()
    st.caption("Développé par : Mohammed Amrouche\n\nContact : mouhammed.amrouche.dev@gmail.com")

# ===== 4. Main Page =====
st.title("Extraction de Données de Factures")
st.markdown("Chargez vos factures au format PDF (français ou arabe) et convertissez-les en un tableau Excel structuré en quelques secondes.")

# Demo Invoice Section
with st.expander("Télécharger un modèle de facture d'exemple"):
    st.write("Si vous n'avez pas de facture sous la main, vous pouvez télécharger ce modèle pour tester l'outil :")
    try:
        with open("modele-facture-algerie-fr.pdf", "rb") as f:
            st.download_button(
                label="Télécharger la facture d'exemple (PDF)",
                data=f,
                file_name="facture_demo.pdf",
                mime="application/pdf"
            )
    except FileNotFoundError:
        st.warning("Le fichier d'exemple est introuvable.")

# File Uploader
uploaded_files = st.file_uploader(
    "Sélectionnez les fichiers de factures (PDF)",
    type=["pdf"],
    accept_multiple_files=True
)

if uploaded_files:
    if st.button("Extraire les données", type="primary", use_container_width=True):
        all_results = []
        progress_bar = st.progress(0)
        status_text = st.empty()

        for i, uploaded_file in enumerate(uploaded_files):
            status_text.text(f"Traitement en cours : {uploaded_file.name} ({i+1}/{len(uploaded_files)})")
            
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(uploaded_file.read())
                tmp_path = tmp.name

            try:
                result = extract_invoice(tmp_path)
                result["file"] = uploaded_file.name
                all_results.append(result)
            except Exception as e:
                st.error(f"Erreur lors du traitement du fichier {uploaded_file.name} : {e}")
            finally:
                os.unlink(tmp_path)

            progress_bar.progress((i + 1) / len(uploaded_files))

        status_text.text("Opération terminée avec succès.")

        if all_results:
            df = pd.DataFrame(all_results)

            # Renommer les colonnes
            df_display = df.rename(columns={
                "file": "Nom du fichier",
                "invoice_number": "N° Facture",
                "date": "Date",
                "nif": "NIF",
                "total_ht": "Total HT",
                "tva_19": "TVA 19%",
                "total_ttc": "Total TTC",
                "droit_timbre": "Droit de Timbre",
                "net_a_payer": "Net à Payer"
            })

            st.subheader("Données extraites")
            
            def highlight_missing(val):
                color = 'background-color: #ffcccc; color: #cc0000;' if pd.isna(val) or val is None else ''
                return color

            st.dataframe(
                df_display.style.map(highlight_missing, subset=["NIF", "Total TTC"]),
                use_container_width=True
            )

            # Résumé des totaux
            st.markdown("### Totaux extraits")
            col1, col2, col3 = st.columns(3)
            
            total_ht_sum = df["total_ht"].sum()
            total_tva_sum = df["tva_19"].sum()
            total_ttc_sum = df["total_ttc"].sum()
            
            col1.metric("Total HT Global", f"{total_ht_sum:,.2f} DA")
            col2.metric("Total TVA Global", f"{total_tva_sum:,.2f} DA")
            col3.metric("Total TTC Global", f"{total_ttc_sum:,.2f} DA")

            # Export Excel
            output_path = "factures_extraites.xlsx"
            
            with pd.ExcelWriter(output_path, engine='xlsxwriter') as writer:
                df_display.to_excel(writer, index=False, sheet_name='Factures')
                
                workbook = writer.book
                worksheet = writer.sheets['Factures']
                
                money_format = workbook.add_format({'num_format': '#,##0.00'})
                worksheet.set_column('E:I', 18, money_format)
                worksheet.set_column('A:D', 20)

            with open(output_path, "rb") as f:
                st.download_button(
                    label="Télécharger les résultats (Excel)",
                    data=f,
                    file_name="factures_extraites.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="primary",
                    use_container_width=True
                )
            os.unlink(output_path)
