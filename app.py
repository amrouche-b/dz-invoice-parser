import streamlit as st
import pandas as pd
import tempfile
import os
from extract_invoice import extract_invoice

# ===== 1. Page Configuration & Theme =====
st.set_page_config(
    page_title="DZ Invoice Extractor",
    page_icon="logo.png",
    layout="wide",
    initial_sidebar_state="expanded"
)

# إجبار التطبيق على الوضع الداكن ليتناسب مع التصميم
st._config.set_option('theme.base', 'dark')

# ===== 2. Custom CSS =====
custom_css = """
<style>
    /* إخفاء عناصر Streamlit العلوية */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header[data-testid="stHeader"] {background: rgba(0,0,0,0);}
    
    /* تخصيص الأزرار لتكون خضراء داكنة ونصها أبيض */
    .stButton>button {
        background-color: #004d40;
        color: white !important;
        border-radius: 8px;
        border: none;
        font-weight: bold;
        transition: 0.3s;
    }
    .stButton>button:hover {
        background-color: #00695c; 
        color: white !important;
    }
    
    /* خط فاصل للقائمة الجانبية */
    [data-testid="stSidebar"] {
        border-right: 1px solid #444;
    }
    
    /* تنسيق الجدول */
    [data-testid="stDataFrame"] td {
        font-family: monospace;
    }
</style>
"""
st.markdown(custom_css, unsafe_allow_html=True)

# ===== 3. Session State =====
if "is_pro" not in st.session_state:
    st.session_state.is_pro = False


# ===== 4. Sidebar =====
with st.sidebar:
    st.title("DZ Invoice Extractor")
    st.markdown("**Solution professionnelle pour cabinets comptables.**")
    st.divider()
    
    # التحقق من الحالة
    if not st.session_state.is_pro:
        st.markdown("### Version Gratuite / Démo")
        st.info("Limite : 2 factures par traitement.")
        
        with st.expander("Activer la version PRO"):
            st.write("Débloquez 100 factures et l'export PC Compta.")
            access_code = st.text_input("Code d'accès :", type="password")
            if st.button("Activer", use_container_width=True):
                if access_code == "DEMO":
                    st.session_state.is_pro = False # يبقى في النسخة المجانية
                    st.success("Mode Démo activé (Limité à 2 factures).")
                    st.rerun()
                elif access_code in ["PRO2026", "CLIENT123"]:
                    st.session_state.is_pro = True # يفتح النسخة الكاملة
                    st.success("Version PRO activée !")
                    st.rerun()
                else:
                    st.error("Code incorrect.")
    else:
        st.success("Version PRO Activée")
        if st.button("Désactiver PRO", use_container_width=True):
            st.session_state.is_pro = False
            st.rerun()
            
    st.divider()
    st.caption("Développé par : Mohammed Amrouche\n\nContact : mouhammed.amrouche.dev@gmail.com")

# ===== 5. Main Page =====
st.title("Extraction de Données de Factures")
st.markdown("Convertissez vos factures PDF en tableaux Excel en quelques secondes.")

# Section Télécharger Facture Démo
with st.expander("Télécharger un modèle de facture d'exemple"):
    try:
        # تأكد من أن المسار مطابق لمسار الملف على جهازك
        with open("modele-facture-algerie-fr.pdf", "rb") as f:
            st.download_button(
                label="Télécharger la facture d'exemple (PDF)",
                data=f,
                file_name="facture_demo.pdf",
                mime="application/pdf"
            )
    except FileNotFoundError:
        st.warning("Le fichier d'exemple est introuvable.")

uploaded_files = st.file_uploader(
    "Sélectionnez les fichiers (PDF)", 
    type=["pdf"], 
    accept_multiple_files=True
)

if uploaded_files:
    if not st.session_state.is_pro and len(uploaded_files) > 2:
        st.warning("La version gratuite est limitée à 2 fichiers. Activez la version PRO via le menu de gauche.")
    else:
        if st.button("Lancer l'extraction", use_container_width=True):
            all_results = []
            progress_bar = st.progress(0)
            status_text = st.empty()

            for i, uploaded_file in enumerate(uploaded_files):
                status_text.text(f"Analyse : {uploaded_file.name} ({i+1}/{len(uploaded_files)})")
                
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                    tmp.write(uploaded_file.read())
                    tmp_path = tmp.name

                try:
                    result = extract_invoice(tmp_path)
                    result["file"] = uploaded_file.name
                    all_results.append(result)
                except Exception as e:
                    st.error(f"Erreur : {uploaded_file.name} - {e}")
                finally:
                    os.unlink(tmp_path)

                progress_bar.progress((i + 1) / len(uploaded_files))

            status_text.success("Extraction terminée avec succès.")

            if all_results:
                df = pd.DataFrame(all_results)
                
                # إضافة عمود ترقيم يبدأ من 1
                df.insert(0, '#', range(1, len(df) + 1))

                df_display = df.rename(columns={
                    "file": "Nom du fichier", 
                    "invoice_number": "N° Facture", 
                    "date": "Date",
                    "nif": "NIF", 
                    "total_ht": "Total HT", 
                    "tva_19": "TVA 19%",
                    "total_ttc": "Total TTC", 
                    "net_a_payer": "Net à Payer",
                    "droit_timbre": "Droit de Timbre", 
                    "validation_msg": "Vérification"
                })

                st.subheader("Résultats de l'extraction")
                
                # تلوين الخلايا
                def highlight_issues(row):
                    styles = [''] * len(row)
                    if pd.isna(row["NIF"]): 
                        styles[row.index.get_loc("NIF")] = 'background-color: #ffcccc; color: #cc0000;'
                    if pd.isna(row["Total TTC"]): 
                        styles[row.index.get_loc("Total TTC")] = 'background-color: #ffcccc; color: #cc0000;'
                    if row["Vérification"] != "OK": 
                        styles[row.index.get_loc("Vérification")] = 'background-color: #ffe4b5; color: #d2691e; font-weight: bold;'
                    return styles

                # تنسيق الأرقام في الجدول
                format_dict = {
                    "Total HT": "{:,.2f}", 
                    "TVA 19%": "{:,.2f}", 
                    "Total TTC": "{:,.2f}", 
                    "Net à Payer": "{:,.2f}", 
                    "Droit de Timbre": "{:,.2f}"
                }

                df_display_final = df_display.drop(columns=["is_valid"], errors='ignore')

                st.dataframe(
                    df_display_final.style.apply(highlight_issues, axis=1).format(format_dict, na_rep="-"),
                    use_container_width=True,
                    hide_index=True
                )

                # Totaux
                st.markdown("### Totaux extraits")
                col1, col2, col3 = st.columns(3)
                col1.metric("Total HT Global", f"{df['total_ht'].sum():,.2f} DA")
                col2.metric("Total TVA Global", f"{df['tva_19'].sum():,.2f} DA")
                col3.metric("Total TTC Global", f"{df['total_ttc'].sum():,.2f} DA")

                st.divider()

                # ===== 6. Export Excel Standard =====
                output_path = "factures_extraites.xlsx"
                with pd.ExcelWriter(output_path, engine='xlsxwriter') as writer:
                    df_display_final.to_excel(writer, index=False, sheet_name='Factures')
                    workbook = writer.book
                    worksheet = writer.sheets['Factures']
                    money_format = workbook.add_format({'num_format': '#,##0.00'})
                    # تعديل عرض الأعمدة بناء على الترقيم الجديد
                    worksheet.set_column('G:K', 18, money_format)

                with open(output_path, "rb") as f:
                    st.download_button(
                        label="Télécharger les résultats (Excel)",
                        data=f,
                        file_name="factures.xlsx",
                        use_container_width=True
                    )
                os.unlink(output_path)

                # ===== 7. Export PC Compta (Pro Uniquement) =====
                if st.session_state.is_pro:
                    st.markdown("### Export pour PC Compta (PRO)")
                    df_pccompta = pd.DataFrame({
                        "Date": df["date"],
                        "N° Facture": df["invoice_number"],
                        "Compte": "401000",
                        "Libellé": "Facture " + df["invoice_number"].astype(str),
                        "Débit": df["net_a_payer"],
                        "Crédit": 0.0
                    })
                    
                    output_pccompta = "import_pccompta.xlsx"
                    with pd.ExcelWriter(output_pccompta, engine='xlsxwriter') as writer:
                        df_pccompta.to_excel(writer, index=False, sheet_name='Import')
                        workbook = writer.book
                        worksheet = writer.sheets['Import']
                        money_format = workbook.add_format({'num_format': '#,##0.00'})
                        worksheet.set_column('E:F', 15, money_format)
                    
                    with open(output_pccompta, "rb") as f:
                        st.download_button(
                            label="Télécharger pour PC Compta (Excel)",
                            data=f,
                            file_name="import_pccompta.xlsx",
                            use_container_width=True
                        )
                    os.unlink(output_pccompta)
                else:
                    st.info("L'export pour PC Compta est réservé à la version PRO.")
