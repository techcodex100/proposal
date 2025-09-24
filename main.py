from fastapi import FastAPI, UploadFile, File
import pdfplumber

app = FastAPI(title="PDF Field Extractor")


def extract_fields_from_pdf(file_obj):
    text_lines = []
    full_text = ""
    with pdfplumber.open(file_obj) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                full_text += page_text + "\n"
                text_lines.extend(page_text.splitlines())

    # --- Header Info ---
    header = {}
    for line in text_lines:
        if line.startswith("Website"):
            header["Website"] = line.replace("Website", "").strip()
        if line.startswith("Company"):
            header["Company"] = line.replace("Company", "").strip()
        if line.startswith("Email"):
            header["Email"] = line.replace("Email", "").strip()
        if line.startswith("Organization"):
            header["Organization"] = line.replace("Organization", "").strip()
        if line.startswith("Address"):
            header["Address"] = line.replace("Address", "").strip()
        if line.startswith("GST"):
            header["GST"] = line.replace("GST", "").strip()
        if line.startswith("Contract No"):
            header["Contract No"] = line.replace("Contract No", "").strip()
        if line.startswith("Date"):
            header["Date"] = line.replace("Date", "").strip()

    # --- Parties Info ---
    parties = {}
    for line in text_lines:
        # skip Seller's Bank (will go in shipment)
        if line.startswith("Seller’s Bank") or line.startswith("Seller's Bank"):
            continue
        if line.startswith("Seller"):
            parties["Seller"] = line.replace("Seller", "").strip()
        if line.startswith("Consignee"):
            parties["Consignee"] = line.replace("Consignee", "").strip()
        if line.startswith("Notify Party 1"):
            parties["Notify Party 1"] = line.replace("Notify Party 1", "").strip()
        if line.startswith("Notify Party 2"):
            parties["Notify Party 2"] = line.replace("Notify Party 2", "").strip()

    # --- Products Info ---
    products = []
    for line in text_lines:
        # You can adjust this for multiple products
        if "Raw Sugar" in line:
            parts = line.split()
            if len(parts) >= 4:
                products.append({
                    "Product": "Raw Sugar",
                    "Quantity": parts[1],
                    "Price (CIF, Colombo)": parts[2],
                    "Amount (CIF)": parts[3]
                })

    # --- Shipment Info ---
    shipment = {}
    for line in text_lines:
        if line.startswith("Packing"):
            shipment["Packing"] = line.replace("Packing", "").strip()
        if line.startswith("Loading Port"):
            shipment["Loading Port"] = line.replace("Loading Port", "").strip()
        if line.startswith("Destination Port"):
            shipment["Destination Port"] = line.replace("Destination Port", "").strip()
        if line.startswith("Shipment"):
            shipment["Shipment"] = line.replace("Shipment", "").strip()
        if line.startswith("Seller’s Bank") or line.startswith("Seller's Bank"):
            shipment["Seller’s Bank"] = (
                line.replace("Seller’s Bank", "")
                .replace("Seller's Bank", "")
                .strip()
            )
        if line.startswith("Account No"):
            shipment["Account No"] = line.replace("Account No", "").strip()
        if line.startswith("Documents"):
            shipment["Documents"] = line.replace("Documents", "").strip()
        if line.startswith("Payment Terms"):
            shipment["Payment Terms"] = line.replace("Payment Terms", "").strip()

    # --- Arbitration ---
    arbitration = None
    if "Arbitration" in full_text:
        arbitration_start = full_text.find("Arbitration")
        arbitration_text = full_text[arbitration_start:].split("\n")
        if len(arbitration_text) > 1:
            arbitration = arbitration_text[1].strip()

    # --- Terms & Conditions ---
    terms = []
    for line in text_lines:
        if line.strip().startswith("1)") or line.strip().startswith("2)") or line.strip().startswith("3)"):
            terms.append(line.strip())

    return {
        "header": header,
        "parties": parties,
        "products": products,
        "shipment": shipment,
        "arbitration": arbitration,
        "terms_and_conditions": terms
    }


@app.post("/extract-proposal/")
async def extract_pdf(file: UploadFile = File(...)):
    extracted_fields = extract_fields_from_pdf(file.file)
    return {
        "status": "success",
        "data": extracted_fields
    }
