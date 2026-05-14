# Invoice OCR Web App

Extract structured data from PDF invoices using OCR + rule-based parsing. No LLM APIs required.

## Stack

| Layer | Tech |
|-------|------|
| Frontend | React 18 + Vite |
| Backend | FastAPI + Uvicorn |
| OCR | pdfplumber (text PDFs) + pytesseract fallback (scanned) |
| PDF rendering | pdf2image (Poppler) |
| Export | pandas + openpyxl |

---

## Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **Tesseract OCR** installed on system:
  - Windows: https://github.com/UB-Mannheim/tesseract/wiki — add to PATH
  - macOS: `brew install tesseract`
  - Linux: `sudo apt install tesseract-ocr`
- **Poppler** (for pdf2image):
  - Windows: https://github.com/oschwartz10612/poppler-windows/releases — add `bin/` to PATH
  - macOS: `brew install poppler`
  - Linux: `sudo apt install poppler-utils`

---

## Setup & Run

### 1. Backend

```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open: http://localhost:5173

### 3. Generate sample invoice (optional)

```bash
pip install reportlab
python generate_sample_invoice.py
# → creates sample_invoice.pdf in project root
```

---

## Usage

1. Open the app in your browser
2. Drag-and-drop or browse to select a PDF invoice (max 10 MB)
3. View extracted fields: invoice number, date, vendor, line items, total
4. Click **Download Excel** to export a `.xlsx` with two sheets:
   - **Summary** — key fields
   - **Line Items** — table of products/services

---

## Project Structure

```
invoice-ocr/
├── backend/
│   ├── main.py          # FastAPI routes
│   ├── ocr.py           # PDF → text (pdfplumber + pytesseract)
│   ├── parser.py        # Regex field extraction
│   ├── exporter.py      # pandas → Excel
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   └── components/
│   │       ├── Uploader.jsx
│   │       ├── ResultsTable.jsx
│   │       └── LineItems.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── generate_sample_invoice.py
└── README.md
```

---

## Extraction Logic

| Field | Method |
|-------|--------|
| Invoice Number | Regex: `INV[-#]?\d+` and variants |
| Date | Regex: multiple date formats (DD/MM/YYYY, Month D YYYY, etc.) |
| Vendor | Regex for "From / Vendor / Billed By"; fallback to first non-header line |
| Total | Regex: "Total / Amount Due / Grand Total" + currency amount |
| Line Items | Heuristic row pattern: description + qty + price columns |

Fields that cannot be extracted are returned as `null` and shown as "Not found" in the UI.
