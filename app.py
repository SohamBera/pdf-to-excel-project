import os
from flask import Flask, render_template, request, redirect, flash, send_file
from werkzeug.utils import secure_filename

from pdf_parser import parse_pdf
from mapper import map_pdf_to_excel
from excel_writer import write_to_excel
from web_scraper import fetch_all_pending_pdfs

app = Flask(__name__)
app.secret_key = "supersecretkey"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
DATA_DIR = os.path.join(BASE_DIR, "data")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Find Excel file
EXCEL_FILE = None
for f in os.listdir(DATA_DIR):
    if f.lower().endswith(".xlsx") and not f.startswith("~$"):
        EXCEL_FILE = os.path.join(DATA_DIR, f)
        break

if not EXCEL_FILE:
    raise FileNotFoundError("No Excel file found in data folder")

# Manchtech credentials
MANCHTECH_USERNAME = "subhasisghosh@starcement.co.in"
MANCHTECH_PASSWORD = "Subh@1993"


def process_single_pdf(pdf_path):
    """
    Process a single PDF file: parse → map → write to Excel
    Returns True if successful, False otherwise
    """
    try:
        print(f"\n Processing: {os.path.basename(pdf_path)}")
        
        # Step 1: Parse PDF
        parsed_data = parse_pdf(pdf_path)
        if not parsed_data:
            print(f"   PDF parsing failed or returned empty data")
            return False
        
        print(f"   Parsed PDF data")
        
        # Step 2: Map to Excel format
        excel_row = map_pdf_to_excel(parsed_data)
        print(f"   Mapped data to Excel format")
        
        # Step 3: Write to Excel
        write_to_excel(EXCEL_FILE, excel_row)
        print(f"   Written to Excel")
        
        return True
        
    except Exception as e:
        print(f"   Error processing PDF: {str(e)}")
        return False


@app.route("/", methods=["GET", "POST"])
def index():
    extracted_data = None

    if request.method == "POST":
        file = request.files.get("pdf")

        if not file or file.filename == "":
            flash("Please upload a PDF")
            return redirect("/")

        if not file.filename.lower().endswith(".pdf"):
            flash("Only PDF files allowed")
            return redirect("/")

        pdf_path = os.path.join(UPLOAD_FOLDER, secure_filename(file.filename))
        file.save(pdf_path)

        try:
            # Process the uploaded PDF
            success = process_single_pdf(pdf_path)
            
            if success:
                # Also return data for display
                parsed_data = parse_pdf(pdf_path)
                excel_row = map_pdf_to_excel(parsed_data)
                extracted_data = excel_row
                flash(" Data extracted, displayed & saved to Excel")
            else:
                flash(" Error processing PDF")

        except Exception as e:
            flash(f" Error: {str(e)}")

    return render_template(
        "index.html",
        extracted_data=extracted_data
    )


@app.route("/download")
def download_excel():
    return send_file(
        EXCEL_FILE,
        as_attachment=True,
        download_name=os.path.basename(EXCEL_FILE)
    )


@app.route("/process_all", methods=["POST"])
def process_all_pdfs():
    """
    Fetch all pending PDFs from manchtech.com and process them
    """
    try:
        flash("⏳ Starting automated PDF processing from manchtech.com...")
        
        print("=" * 60)
        print("STARTING AUTOMATED PDF PROCESSING")
        print("=" * 60)
        
        # Step 1: Fetch all pending PDFs from website
        pdf_files = fetch_all_pending_pdfs(
            MANCHTECH_USERNAME,
            MANCHTECH_PASSWORD,
            UPLOAD_FOLDER
        )
        
        if not pdf_files:
            flash("ℹ️ No pending PDFs found on manchtech.com")
            return redirect("/")
        
        # Step 2: Process each downloaded PDF
        success_count = 0
        error_count = 0
        
        print(f"\n📊 Processing {len(pdf_files)} downloaded PDFs...")
        
        for idx, pdf_path in enumerate(pdf_files, 1):
            print(f"\n{'='*60}")
            print(f"Processing PDF {idx}/{len(pdf_files)}")
            print(f"{'='*60}")
            
            # ✅ ADD THIS: Actually process the PDF
            success = process_single_pdf(pdf_path)
            
            if success:
                success_count += 1
            else:
                error_count += 1
        
        # Final summary
        print("\n" + "=" * 60)
        print(f"PROCESSING COMPLETE")
        print(f"✅ Successfully processed: {success_count}")
        print(f"❌ Failed: {error_count}")
        print("=" * 60)
        
        if success_count > 0:
            flash(f"✅ Successfully processed {success_count} PDFs and updated Excel! " + 
                  (f"({error_count} failed)" if error_count > 0 else ""))
        else:
            flash(f"❌ Failed to process all PDFs. Check console for details.")
        
        return redirect("/")
        
    except Exception as e:
        error_msg = f"Error during automated processing: {str(e)}"
        print(f"\n❌ {error_msg}")
        flash(f"❌ {error_msg}")
        return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)