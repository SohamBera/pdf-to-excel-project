# excel_writer.py

from openpyxl import Workbook, load_workbook
import os
from collections import defaultdict
import re  

HEADER_ROW = 2
DATA_START_ROW = 3


PDF_TO_EXCEL_MAP = {
    "Sub Zone": "Customer group 3\nSub-Zone",
    "SAP Dealer code to be mapped Search Term 2": "Search Term 2",
}
PDF_TO_EXCEL_MAP.update({
    "Street 3": "Street3",
    "Customer group 3 Sub-Zone": "Customer group 3\nSub-Zone",
    "Bank Key (IFSC CODE)": "Bank Key  (IFSC CODE)",  # note double space matches Excel header
})



def normalize(text):
    if not text:
        return ""
    return (
        str(text)
        .replace("\r", " ")
        .replace("\n", " ")
        .replace("\xa0", " ")
        .replace("–", "-")
        .replace("—", "-")
        .strip()
    )

EXCEL_HEADERS = [
    "Serial Number","Number","Grouping","Title","Name 1","Date of birth","Date of anniversery",
    "Search Term 1","Search Term 2","c_o_name","Street","Street 1","Street 2","Street 3",
    "City Postal Code","postcode1","postcode","cpostcode","City1","DISTRICT","Country Key",
    "Region (State, Province, County)","Transportation zone to or from which the goods are delivered",
    "Mobile_Number_01 - MOBILE NUMBER","First fax no.: dialling code+number - whats app no",
    "address valid from","address valid To","PAN","Bank Key  (IFSC CODE)","Bank account number",
    "Bank Control Key (MICR No.)","Beneficiary Name","Name of authorized Signatory","Company Code",
    "Reconciliation Account in General Ledger","Sales Organization","Distribution Channel","Division",
    "Sales District","Customer Group (Customer Type)","Sales office","SUB CLASS/Sales group",
    "Customer Price Group","Customer classification for pricing procedure determination","Price List Type",
    "Customer Statistics Group","Delivery Priority","Order Combination Indicator",
    "Delivering Plant (Own or External)","Shipping Conditions","Incoterms (Part 1) EXW/FOR",
    "Incoterms Location 1","Incoterms Location 2","Terms of payment key","Currency(INR)",
    "Credit control area","Account Assignment Group for this customer","Partner Function",
    "Customer number of business partner","Customer group 1","Zone",
    "Customer group 3\nSub-Zone",
    "Customer group 4 Area/SubArea","Customer group 5 Cluster","Manual Invoice Maintenance",
    "Lattitude","Longitude","Religion"
]

def find_first_empty_row(sheet, key_column_index):
    for row in range(DATA_START_ROW, sheet.max_row + 2):
        cell_value = sheet.cell(row=row, column=key_column_index).value
        if cell_value is None or str(cell_value).strip() == "":
            return row
    return sheet.max_row + 1


PDF_TO_EXCEL_MAP.update({
    "SAP Dealer code to be mapped Search\nTerm 2": "Search Term 2",
    "SAP Dealer code to be mapped Search Term\n2": "Search Term 2",
    "SAP Dealer code to be\nmapped Search Term 2": "Search Term 2",
})

def write_to_excel(excel_path: str, row_data: dict):

    if not os.path.exists(excel_path):
        wb = Workbook()
        sheet = wb.active
        for col, header in enumerate(EXCEL_HEADERS, start=1):
            sheet.cell(row=HEADER_ROW, column=col, value=header)
        wb.save(excel_path)
        wb.close()

    wb = load_workbook(excel_path)
    sheet = wb.active

    headers = defaultdict(list)
    for col in range(1, sheet.max_column + 1):
        raw = sheet.cell(row=HEADER_ROW, column=col).value
        key = normalize(raw)
        if key:
            headers[key].append(col)

    KEY_HEADER = "Grouping"
    if KEY_HEADER not in headers:
        raise ValueError(f"Key header '{KEY_HEADER}' not found")

    next_row = find_first_empty_row(sheet, headers[KEY_HEADER][0])

    written_columns = set()

   
    for pdf_field, value in row_data.items():
        if value is None or str(value).strip() == "":
            continue

        excel_header = PDF_TO_EXCEL_MAP.get(pdf_field, pdf_field)
        header_key = normalize(excel_header)

        
        if header_key == "DISTRICT":
            continue

        
        if header_key == "Search Term 2":
            value = str(row_data.get("Search Term 2") or row_data.get("SAP Dealer code to be mapped Search Term 2") or "").strip()

       
        if header_key == "Partner Function":
            value = str(row_data.get("Partner Function") or row_data.get("SAP Dealer code to be mapped Search Term 2") or "").strip()

        if header_key not in headers:
            continue

        col = headers[header_key][0]

        if col in written_columns:
            continue

        sheet.cell(row=next_row, column=col).value = value
        written_columns.add(col)

   
    district_col = headers.get("DISTRICT", [None])[0]

    district_value = (
        row_data.get("DISTRICT")
        or row_data.get("District")
        or row_data.get("Customer Address District")
    )

    if not district_value:
        address_text = " ".join([
            row_data.get("Street", ""),
            row_data.get("Street 1", ""),
            row_data.get("Street 2", ""),
            row_data.get("Street 3", ""),
        ]).upper()
        match = re.search(r'DIST\s*[-:]\s*([A-Z ]+)', address_text)
        if match:
            district_value = match.group(1).title().strip()

    if district_col:
        sheet.cell(row=next_row, column=district_col).value = (
            district_value.strip() if district_value else ""
        )

   
    dep_cols = headers.get(
        "Departure country (country from which the goods are sent)", []
    )
    tax_cat_cols = headers.get(
        "Tax category (sales tax, federal sales tax,...) (0-Registered, 1-Unregistered)", []
    )
    tax_class_cols = headers.get(
        "Tax classification for customer", []
    )

    TAX_BLOCKS = [
        ("IN", "JOSG", "1"),
        ("IN", "JOCG", "1"),
        ("IN", "JOIG", "1"),
        ("IN", "JOUG", "1"),
    ]

    for idx in range(len(dep_cols)):
        dc, tc, cl = TAX_BLOCKS[idx % len(TAX_BLOCKS)]
        sheet.cell(next_row, dep_cols[idx]).value = dc
        sheet.cell(next_row, tax_cat_cols[idx]).value = tc
        sheet.cell(next_row, tax_class_cols[idx]).value = cl

    wb.save(excel_path)
    wb.close()
