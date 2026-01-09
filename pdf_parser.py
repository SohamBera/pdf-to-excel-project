# pdf_parser.py

import pdfplumber
import re


PAN_REGEX = re.compile(r'\b([A-Z]{5}[0-9]{4}[A-Z])\b')


def extract_pan_details(text: str):
    """
    Extract PAN number and PAN holder name from PDF text
    """
    result = {
        "PAN": "",
        "PAN Holder Name": ""
    }

    text_upper = text.upper()

    pan_match = PAN_REGEX.search(text_upper)
    if pan_match:
        result["PAN"] = pan_match.group(1)

    name_match = re.search(
        r'PAN HOLDER NAME\s+([A-Z\s]+)',
        text_upper
    )
    if name_match:
        result["PAN Holder Name"] = name_match.group(1).strip()

    return result


def extract_pdf_text(pdf_path: str) -> str:
    full_text = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                full_text.append(text)
    return "\n".join(full_text)


def extract_sap_search_term_2(text: str) -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()]

    for i, line in enumerate(lines):
        joined = " ".join(lines[i:i+3]).lower()
        if "sap dealer code" in joined and "search term" in joined and "2" in joined:
            match = re.search(r"\b\d{6,12}\b", lines[i])
            if match:
                return match.group(0)
            for j in range(i + 1, min(i + 3, len(lines))):
                if re.fullmatch(r"\d{6,12}", lines[j]):
                    return lines[j]
    return ""


def _find_value_multiline(label: str, text: str, pattern_after_label=None, default="") -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    label_lower = label.lower()

    for i, line in enumerate(lines):
        if label_lower in line.lower():

            if pattern_after_label:
                match = re.search(pattern_after_label, line, re.IGNORECASE)
                if match:
                    return match.group(1).strip()

            for j in range(i + 1, min(i + 3, len(lines))):
                next_line = lines[j].strip()

                if re.search(
                    r"(internal control|SAP|Search Term|Mobile|Address|Date|PAN|Bank|IFSC|Account)",
                    next_line,
                    re.IGNORECASE,
                ):
                    continue

                m = re.search(r"[A-Z0-9]{3,}", next_line, re.IGNORECASE)
                if m:
                    return m.group(0).strip()

    return default


def extract_customer_address_block(text: str) -> str:
    match = re.search(
        r"Customer Address(.*?)(GSTIN Details|PAN Details|Bank Details|Aadhaar Details|$)",
        text,
        re.S | re.I
    )
    return match.group(1).strip() if match else ""


def _extract_city_district_from_customer_address(text: str):
    block = extract_customer_address_block(text)
    city = ""
    district = ""

    city_match = re.search(r"\bCity\s+([A-Za-z ]+)", block)
    district_match = re.search(r"\bDistrict\s+([A-Za-z ]+)", block)

    if city_match:
        city = city_match.group(1).strip()
    if district_match:
        district = district_match.group(1).strip()

    return city, district


def parse_pdf(pdf_path: str) -> dict:
    text = extract_pdf_text(pdf_path)

    city, district = _extract_city_district_from_customer_address(text)

    data = {
        "name_of_customer": _find_value_multiline("Name of Customer", text,
                                                   r"Name of Customer\s+([A-Z0-9 &.-]+)").upper(),
        "date_of_birth": _find_value_multiline("Date of Birth", text,
                                               r"Date of Birth\s+(\d{2}[./-]\d{2}[./-]\d{4})"),
        "date_of_anniversary": _find_value_multiline("Date of Anniversary", text,
                                                     r"Date of Anniversary\s+(\d{2}[./-]\d{2}[./-]\d{4})"),

        "internal_control_code": _find_value_multiline(
            "Internal control code",
            text,
            r"Internal control code\s*[:\-]?\s*([A-Z0-9]+)"
        ),

        "SAP Dealer code to be mapped Search Term 2": extract_sap_search_term_2(text),

        "region": _find_value_multiline("Region", text, r"Region\s+([A-Z0-9]+)"),
        "zone": _find_value_multiline("Zone", text, r"Zone\s+([A-Z0-9]+)"),
        "sub_zone": _find_value_multiline("Sub Zone", text, r"Sub Zone\s+([A-Z0-9]+)"),

        "mobile_number": _find_value_multiline("Mobile Number", text, r"Mobile Number\s+(\d{10})"),
        "whatsapp_no": _find_value_multiline("Whatsapp No", text, r"Whatsapp No\.?\s*(\d{10})"),

        "address_1": _find_value_multiline("Address 1", text, r"Address 1\s+(.+)"),
        "address_2": _find_value_multiline("Address 2", text, r"Address 2\s+(.+)"),
        "address_3": _find_value_multiline("Address 3", text, r"Address 3\s+(.+)"),
        "address_4": _find_value_multiline("Address 4", text, r"Address 4\s+(.+)"),

        "customer_address_city": city,
        "customer_address_district": district,

        "city": _find_value_multiline("City", text, r"City\s+([A-Za-z ]+)"),
        "district": _find_value_multiline("District", text, r"District\s+([A-Za-z ]+)"),
        "state": _find_value_multiline("State", text, r"State\s+([A-Za-z ]+)"),
        "pin": _find_value_multiline("PIN", text, r"PIN\s+(\d{6})"),

        "pan": _find_value_multiline("PAN", text, r"PAN\s+([A-Z]{5}\d{4}[A-Z])"),
        "pan_holder_name": _find_value_multiline("PAN Holder Name", text, r"PAN Holder Name\s+(.+)"),

        "ifsc": _find_value_multiline("IFSC Number", text, r"IFSC Number\s+([A-Z]{4}0[A-Z0-9]{6})"),
        "account_number": _find_value_multiline("Account Number", text, r"Account Number\s+(\d+)"),
        "account_holder_name": _find_value_multiline("Name of Account Holder", text,
                                                     r"Name of Account Holder\s+(.+)"),

        "sales_office": _find_value_multiline("Sales Office", text, r"Sales Office\s+(\d+)"),
        "sales_group": _find_value_multiline("Sales Group", text, r"Sales Group\s+(\d+)"),

        "incoterm_code": _find_value_multiline("Incoterns Code", text, r"Incoterns Code\s+([A-Z]+)"),
        "incoterm_full": _find_value_multiline("Incoterns", text, r"Incoterns\s+([A-Z ]+-\s+[A-Z ]+)"),

        "transport_zone_code": _find_value_multiline("Transportation Zone Code", text, r"Transportation Zone Code\s+(\d+)"),
        "tzone_validation": _find_value_multiline("vet the T zone", text, r"(Yes|No)"),
        "tzone_master_value": _find_value_multiline("T Zone Master", text, r"(\d{10})\s*-\s*[A-Z ]+"),
    }

  
    data.update(extract_pan_details(text))

    return data
