# mapper.py

import re
from config import FIXED_VALUES, STATE_CODE_MAP, today_date


def _only_digits(value: str) -> str:
    if not value:
        return ""
    return re.sub(r"\D", "", str(value))


def _left_numeric(value: str) -> str:
    if not value:
        return ""
    m = re.match(r"(\d+)", str(value).strip())
    return m.group(1) if m else ""


def _incoterm_location(value: str) -> str:
    if not value:
        return ""
    if "-" in value:
        return value.split("-", 1)[1].strip()
    return value.strip()


def _state_to_code(state_name: str):
    if not state_name:
        return 99
    return STATE_CODE_MAP.get(state_name.strip().upper(), 99)


def _clean_text(value: str) -> str:
    if not value:
        return ""
    v = str(value).strip()
    BAD_PREFIXES = (
        "mobile", "date", "counter", "details",
        "maximum", "minimum", "whatsapp"
    )
    if v.lower().startswith(BAD_PREFIXES):
        return ""
    return v


def _extract_search_term_2(parsed: dict) -> str:
    """
    Robust extraction:
    - standalone numeric line
    - SAP Dealer Code
    - any 8–12 digit number
    """
    priority_keys = [
        "sap_dealer_code",
        "search_term_2",
        "dealer_code"
    ]
    for k in priority_keys:
        v = parsed.get(k)
        if v:
            m = re.search(r"\b\d{8,12}\b", str(v))
            if m:
                return m.group(0)
    for val in parsed.values():
        if not val:
            continue
        m = re.search(r"\b\d{8,12}\b", str(val))
        if m:
            return m.group(0)
    return ""


def _get_first(*values):
    for v in values:
        if v:
            return v
    return ""


def map_pdf_to_excel(parsed: dict) -> dict:

    region = (parsed.get("region") or "").strip().upper()

    
    address1 = _clean_text(parsed.get("address_1"))
    address2 = _clean_text(parsed.get("address_2"))

    address3 = _clean_text(parsed.get("address_3"))
    if re.fullmatch(r"address\s*3", address3, re.IGNORECASE):
        address3 = ""

    address4 = _clean_text(parsed.get("address_4"))
    if re.fullmatch(r"address\s*4", address4, re.IGNORECASE):
        address4 = ""

    city = _clean_text(parsed.get("customer_address_city"))
    district = _clean_text(parsed.get("customer_address_district"))

   
    if not city:
        fallback_city = _clean_text(parsed.get("city"))
        if fallback_city.lower() not in ("name", "city"):
            city = fallback_city

    if not district:
        fallback_district = _clean_text(parsed.get("district"))
        if fallback_district.lower() not in ("name", "district"):
            district = fallback_district
   

    if region == "NE":
        street = address1
        street1 = address2
        street2 = city
        street3 = district

    elif region == "ROE":
        street = address1
        street1 = address2
        street2 = address3
        street3 = address4

    else:
        street = address1
        street1 = address2
        street2 = city
        street3 = district

    tzone_validation = (parsed.get("tzone_validation") or "").upper()
    if tzone_validation == "YES":
        tzone = _only_digits(parsed.get("transport_zone_code"))
    else:
        tzone = _left_numeric(parsed.get("tzone_master_value")) or _only_digits(
            parsed.get("transport_zone_code")
        )

    search_term_2 = _extract_search_term_2(parsed)

    mobile = _only_digits(
        parsed.get("mobile")
        or parsed.get("mobile_number")
        or parsed.get("customer_mobile")
    )

    latitude = parsed.get("latitude") or parsed.get("lattitude")
    longitude = parsed.get("longitude")

    return {
        "Serial Number": "",
        "Number": "",
        "Grouping": FIXED_VALUES["GROUPING"],
        "Title": "",

        "Name 1": _clean_text(parsed.get("name_of_customer")),
        "Date of birth": _clean_text(parsed.get("date_of_birth")),
        "Date of anniversery": _clean_text(parsed.get("date_of_anniversary")),

        "Search Term 1": _clean_text(parsed.get("internal_control_code")),
        "Search Term 2": search_term_2,

        "c_o_name": _clean_text(parsed.get("pan_holder_name")),

        "Street": street,
        "Street 1": street1,
        "Street 2": street2,
        "Street 3": street3,

        "City Postal Code": parsed.get("pin", ""),
        "postcode1": parsed.get("pin", ""),
        "postcode": parsed.get("pin", ""),
        "cpostcode": "",

        "City1": city,
        "DISTRICT": district,

        "Country Key": FIXED_VALUES["COUNTRY_KEY"],
        "Region (State, Province, County)": _state_to_code(parsed.get("state")),

        "Transportation zone to or from which the goods are delivered": tzone,

        "Mobile_Number_01 - MOBILE NUMBER": mobile,
        "First fax no.: dialling code+number - whats app no": _only_digits(parsed.get("whatsapp_no")),

        "address valid from": today_date(),
        "address valid To": FIXED_VALUES["ADDRESS_VALID_TO"],

        "PAN": (
            parsed.get("PAN")
            or parsed.get("pan")
            or parsed.get("pan_number")
            or ""
        ),

        "Bank Key (IFSC CODE)": parsed.get("ifsc", ""),
        "Bank account number": parsed.get("account_number", ""),
        "Bank Control Key (MICR No.)": "",

        "Beneficiary Name": parsed.get("account_holder_name", ""),
        "Name of authorized Signatory": parsed.get("account_holder_name", ""),

        "Company Code": FIXED_VALUES["COMPANY_CODE"],
        "Reconciliation Account in General Ledger": FIXED_VALUES["RECON_ACCOUNT"],

        "Sales Organization": FIXED_VALUES["SALES_ORG"],
        "Distribution Channel": FIXED_VALUES["DIST_CHANNEL"],
        "Division": FIXED_VALUES["DIVISION"],

        "Sales District": "",
        "Customer Group (Customer Type)": FIXED_VALUES["CUSTOMER_GROUP"],

        "Sales office": _only_digits(parsed.get("sales_office")),
        "SUB CLASS/Sales group": _left_numeric(parsed.get("sales_group")),

        "Customer Price Group": "1",
        "Customer classification for pricing procedure determination": "1",

        "Delivery Priority": FIXED_VALUES["DELIVERY_PRIORITY"],
        "Shipping Conditions": FIXED_VALUES["SHIPPING_CONDITION"],

        "Incoterms (Part 1) EXW/FOR": parsed.get("incoterm_code", ""),
        "Incoterms Location 1": _incoterm_location(parsed.get("incoterm_full")),
        "Incoterms Location 2": "",

        "Terms of payment key": FIXED_VALUES["TERMS_PAYMENT"],
        "Currency(INR)": FIXED_VALUES["CURRENCY"],
        "Credit control area": FIXED_VALUES["CREDIT_CONTROL_AREA"],
        "Account Assignment Group for this customer": FIXED_VALUES["ACCOUNT_ASSIGNMENT_GROUP"],

        "Partner Function": search_term_2,

        "Customer number of business partner": "",
        "Customer group 1": parsed.get("region"),
        "Zone": parsed.get("zone"),
        "Customer group 3 Sub-Zone": parsed.get("sub_zone"),

        "Customer group 4 Area/SubArea": "",
        "Customer group 5 Cluster": "",

        "Manual Invoice Maintenance": "",
        "Lattitude": latitude,
        "Longitude": longitude,
        "Religion": "",
    }
