import pdfplumber
import re
import logging


logging.getLogger("pdfminer").setLevel(logging.ERROR)


def clean_number(value):
    """تحويل الأرقام من تنسيق جزائري (1 234,56) إلى float"""
    if not value:
        return None
    
    value = value.replace(" ", "").replace(",", "")
    try:
        return float(value)
    except ValueError:
        return None


def extract_invoice(pdf_path):
    """استخراج الحقول الأساسية من فاتورة PDF"""
    data = {
        "file": pdf_path,
        "invoice_number": None,
        "date": None,
        "nif": None,
        "total_ht": None,
        "tva_19": None,
        "total_ttc": None,
        "droit_timbre": None,
        "net_a_payer": None,
    }

    with pdfplumber.open(pdf_path) as pdf:
        text = pdf.pages[0].extract_text() or ""

    
        
        m = re.search(r'(?:Facture\s*n[°o]|N[°o]\s*FA-)\s*[:\s]*([\d/]+(?:-\d+)?)', text, re.IGNORECASE)
        if m:
            data["invoice_number"] = m.group(1).strip()
        else:
            
            m = re.search(r'(\d{4}/\d+)\s+ةروتافلا', text)
            if m:
                data["invoice_number"] = m.group(1)

        
        
        m = re.search(r'(?:Date|خ يراتلا)\s*[:\s]*(\d{2}/\d{2}/\d{4})', text)
        if m:
            data["date"] = m.group(1)
        else:
            
            m = re.search(r'(\d{2}/\d{2}/\d{4})', text)
            if m:
                data["date"] = m.group(1)

        
        m = re.search(r'NIF\)?\s*[:\s]*(\d{15})', text)
        if m:
            data["nif"] = m.group(1)
        else:
            
            m = re.search(r'(\d{15})\s*\)NIF', text)
            if m:
                data["nif"] = m.group(1)

        
        m = re.search(r'Total HT\s*[:\s]*([\d\s.,]+)\s*(?:DA)?', text)
        if m:
            data["total_ht"] = clean_number(m.group(1))
        else:
            
            m = re.search(r'([\d.,]+)\s*DA\s*HT\s*عومجملا', text)
            if m:
                data["total_ht"] = clean_number(m.group(1))

        
                # ===== 5. TVA 19% (الضريبة) - تم إصلاحه بناءً على النص العربي المعكوس =====
        m = re.search(r'TVA\s*19\s*%\s*[:\s]*([\d\s.,]+)\s*(?:DA)?', text)
        if m:
            data["tva_19"] = clean_number(m.group(1))
        else:
            # احتياطي للفاتورة العربية: "7,980.00 DATVA 19 %"
            # يبحث عن الرقم متبوعاً بـ DA ثم TVA 19 مباشرة
            m = re.search(r'([\d.,]+)\s*DA\s*TVA\s*19', text)
            if m:
                data["tva_19"] = clean_number(m.group(1))
            else:
                # احتياطي ثانٍ (في حال كان هناك مسافات غريبة)
                m = re.search(r'([\d.,]+)\s*DA\s*TVA', text)
                if m:
                    data["tva_19"] = clean_number(m.group(1))

        
        m = re.search(r'Total TTC\s*[:\s]*([\d\s.,]+)\s*(?:DA)?', text)
        if m:
            data["total_ttc"] = clean_number(m.group(1))
        else:
            
            m = re.search(r'([\d.,]+)\s*DA\s*TTC\s*عومجملا', text)
            if m:
                data["total_ttc"] = clean_number(m.group(1))

        m = re.search(r'Droit de timbre\s*\([^)]*\)\s*[:\s]*([\d\s.,]+)\s*(?:DA)?', text)
        if m:
            data["droit_timbre"] = clean_number(m.group(1))
        else:
            m = re.search(r'([\d.,]+)\s*DA\s*\)ادقن\(\s*عباطلا', text)
            if m:
                data["droit_timbre"] = clean_number(m.group(1))

        m = re.search(r'(?:Net à payer|NET À PAYER|NET A PAYER)\s*[:\s]*([\d\s.,]+)\s*(?:DA)?', text)
        if m:
            data["net_a_payer"] = clean_number(m.group(1))
        else:
            m = re.search(r'([\d.,]+)\s*DA\s*عفدلل', text)
            if m:
                data["net_a_payer"] = clean_number(m.group(1))

    if data["net_a_payer"] is None and data["total_ttc"] is not None:
        timbre = data["droit_timbre"] if data["droit_timbre"] else 0.0
        data["net_a_payer"] = round(data["total_ttc"] + timbre, 2)

    return data