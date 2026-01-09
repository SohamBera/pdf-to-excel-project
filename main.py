import os
from pdf_parser import parse_pdf
from mapper import map_pdf_to_excel
from excel_writer import write_to_excel




def main():
    
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))


    PDF_DIR = os.path.join(BASE_DIR, "data", "pdfs")


    pdf_files = [f for f in os.listdir(PDF_DIR) if f.lower().endswith(".pdf")]


    if not pdf_files:
        raise FileNotFoundError("No PDF file found in data/pdfs folder.")


    PDF_PATH = os.path.join(PDF_DIR, pdf_files[0])


    
    DATA_DIR = os.path.join(BASE_DIR, "data")


    excel_files = [
        f for f in os.listdir(DATA_DIR)
        if f.lower().endswith(".xlsx") and not f.startswith("~$")
    ]


    if not excel_files:
        raise FileNotFoundError("No Excel file found in data folder.")
    EXCEL_PATH = os.path.join(DATA_DIR, excel_files[0])


    
    parsed_pdf_data = parse_pdf(PDF_PATH)


    if not parsed_pdf_data:
        raise ValueError("PDF parsing failed or returned empty data.")


    
    excel_row_data = map_pdf_to_excel(parsed_pdf_data)


   
    write_to_excel(EXCEL_PATH, excel_row_data)


    print("✅ PDF data successfully written to Excel_Bapi.xlsx")




if __name__ == "__main__":
    main()