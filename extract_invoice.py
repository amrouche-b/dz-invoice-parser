import pdfplumber
import re
import logging

logging.getLogger("pdfminer").setLevel(logging.ERROR)

def clean_number(value):
    if not value:
        return None
    value = value.replace(" ", "").replace(",", "")
    try:
        return float(value)
    except ValueError:
        return None

def extract_invoice(pdf_path):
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
        "is_valid": True,
        "validation_msg": "OK"
    }

    with pdfplumber.open(pdf_path) as pdf:
        text = pdf.pages[0].extract_text() or ""

        # 1. رقم الفاتورة
        m = re.search(r'(?:Facture\s*n[°o]|N[°o]\s*FA-)\s*[:\s]*([\d/]+(?:-\d+)?)', text, re.IGNORECASE)
        if not m: m = re.search(r'(\d{4}/\d+)\s+ةروتافلا', text)
        if m: data["invoice_number"] = m.group(1).strip()

        # 2. التاريخ
        m = re.search(r'(?:Date|خ يراتلا)\s*[:\s]*(\d{2}/\d{2}/\d{4})', text)
        if not m: m = re.search(r'(\d{2}/\d{2}/\d{4})', text)
        if m: data["date"] = m.group(1)

        # 3. NIF
        m = re.search(r'NIF\)?\s*[:\s]*(\d{15})', text)
        if not m: m = re.search(r'(\d{15})\s*\)NIF', text)
        if m: data["nif"] = m.group(1)

        # 4. Total HT
        m = re.search(r'Total HT\s*[:\s]*([\d\s.,]+)', text)
        if not m: m = re.search(r'([\d.,]+)\s*DA\s*HT', text)
        if m: data["total_ht"] = clean_number(m.group(1))

        # 5. TVA 19%
        m = re.search(r'TVA\s*19\s*%\s*[:\s]*([\d\s.,]+)', text)
        if not m: m = re.search(r'([\d.,]+)\s*DA\s*TVA\s*19', text)
        if m: data["tva_19"] = clean_number(m.group(1))

        # 6. Total TTC
        m = re.search(r'Total TTC\s*[:\s]*([\d\s.,]+)', text)
        if not m: m = re.search(r'([\d.,]+)\s*DA\s*TTC', text)
        if m: data["total_ttc"] = clean_number(m.group(1))

        # 7. Droit de Timbre
        m = re.search(r'Droit de timbre\s*\([^)]*\)\s*[:\s]*([\d\s.,]+)', text)
        if not m: m = re.search(r'([\d.,]+)\s*DA\s*\)ادقن\(\s*عباطلا', text)
        if m: data["droit_timbre"] = clean_number(m.group(1))

        # 8. Net à payer
        m = re.search(r'(?:Net à payer|NET À PAYER)\s*[:\s]*([\d\s.,]+)', text)
        if not m: m = re.search(r'([\d.,]+)\s*DA\s*عفدلل', text)
        if m: data["net_a_payer"] = clean_number(m.group(1))

        # Validation (التحقق من الحسابات)
        if data["total_ht"] is not None and data["tva_19"] is not None and data["total_ttc"] is not None:
            calculated_ttc = data["total_ht"] + data["tva_19"]
            if abs(calculated_ttc - data["total_ttc"]) > 1.0:
                data["is_valid"] = False
                data["validation_msg"] = f"Erreur: HT+TVA ({calculated_ttc:,.2f}) != TTC"

    return data
