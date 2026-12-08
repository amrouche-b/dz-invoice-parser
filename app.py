import streamlit as st
import pandas as pd
import tempfile
import os
from extract_invoice import extract_invoice
import base64


st.set_page_config(
    page_title="DZ Invoice Extractor | أداة استخراج الفواتير",
    page_icon="🧾",
    layout="wide",
    initial_sidebar_state="expanded"
)


with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/2830/2830284.png", width=80) # أيقونة
    st.title("DZ Invoice Extractor")
    st.markdown("""
    **أهلاً بك في أداتك المحاسبية الذكية.**
    
    هذه الأداة موجهة للمحاسبين والمؤسسات في الجزائر. تهدف إلى:
    - ✅ توفير ساعات من الإدخال اليدوي.
    - ✅ استخراج البيانات بدقة (NIF, TVA, TTC).
    - ✅ تصدير النتائج إلى Excel بضغطة واحدة.
    
    **كيف تستخدمها؟**
    1. ارفع فاتورتك (PDF).
    2. اضغط على زر "استخراج البيانات".
    3. قم بتحميل ملف الـ Excel.
    """)
    st.divider()
    st.caption("  \n\nللتواصل: [  mouhammed.amrouche.dev@gmail.com]")


st.title("🧾 استخراج بيانات الفواتير الجزائرية")
st.markdown("ارفع فاتورتك بصيغة PDF (فرنسية أو عربية) وقم بتحويلها إلى جدول Excel منظم في ثوانٍ.")


with st.expander("💡 ليس لديك فاتورة للتجربة؟ حمل نموذجاً تجريبياً من هنا"):
    st.write("يمكنك تحميل هذه الفاتورة التجريبية وتجربة رفعها في الأداة:")
    with open("invoices/modele-facture-algerie-fr.pdf", "rb") as f:
        st.download_button(
            label="📥 تحميل فاتورة تجريبية (PDF)",
            data=f,
            file_name="facture_demo.pdf",
            mime="application/pdf"
        )


uploaded_files = st.file_uploader(
    "اختر ملفات الفواتير (PDF)",
    type=["pdf"],
    accept_multiple_files=True
)

if uploaded_files:
    if st.button(" استخراج البيانات", type="primary", use_container_width=True):
        all_results = []
        progress_bar = st.progress(0)
        status_text = st.empty()

        for i, uploaded_file in enumerate(uploaded_files):
            status_text.text(f"جاري معالجة: {uploaded_file.name} ({i+1}/{len(uploaded_files)})")
            
            # حفظ الملف مؤقتاً لقراءته
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(uploaded_file.read())
                tmp_path = tmp.name

            try:
                result = extract_invoice(tmp_path)
                result["file"] = uploaded_file.name
                all_results.append(result)
            except Exception as e:
                st.error(f"حدث خطأ في الملف {uploaded_file.name}: {e}")
            finally:
                os.unlink(tmp_path)

            progress_bar.progress((i + 1) / len(uploaded_files))

        status_text.text(" اكتملت العملية بنجاح!")

        if all_results:
            df = pd.DataFrame(all_results)

            df = df.rename(columns={
                "file": "اسم الملف",
                "invoice_number": "رقم الفاتورة",
                "date": "التاريخ",
                "nif": "الرقم الجبائي (NIF)",
                "total_ht": "المبلغ قبل الضريبة (HT)",
                "tva_19": "الضريبة (TVA 19%)",
                "total_ttc": "المجموع (TTC)",
                "droit_timbre": "رسم الطابع",
                "net_a_payer": "الصافي للدفع"
            })

            st.subheader("📊 البيانات المستخرجة")
            st.dataframe(df, use_container_width=True)

            st.markdown("### ملخص المعالجة")
            col1, col2, col3 = st.columns(3)
            col1.metric("الملفات المعالجة", len(df))
            col2.metric("الرقم الجبائي (موجود)", df["الرقم الجبائي (NIF)"].notna().sum())
            col3.metric("المجموع TTC (موجود)", df["المجموع (TTC)"].notna().sum())

            
            output_path = "extracted_invoices.xlsx"
            df.to_excel(output_path, index=False)

            with open(output_path, "rb") as f:
                st.download_button(
                    label="📥 تحميل النتائج كملف Excel",
                    data=f,
                    file_name="factures_extraction.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="primary",
                    use_container_width=True
                )
            os.unlink(output_path)
