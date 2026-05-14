"""FastAPI application: upload invoice PDF, extract line items, export Excel."""
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

from ocr import extract_positioned_words
from parser import extract_line_items, extract_invoice_metadata, LineItem, InvoiceMetadata
from exporter import build_excel

app = FastAPI(title="Invoice OCR API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@app.post("/upload")
async def upload_invoice(file: UploadFile = File(...)):
    if file.content_type != "application/pdf":
        raise HTTPException(400, "Only PDF files are accepted.")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, "File exceeds 10 MB limit.")

    try:
        words, page_width = extract_positioned_words(content)
    except RuntimeError as exc:
        raise HTTPException(422, str(exc)) from exc

    if not words:
        raise HTTPException(422, "No text could be extracted from this PDF.")

    items, debug_rows = extract_line_items(words, page_width)
    meta = extract_invoice_metadata(words)

    return {
        "items": [i.to_dict() for i in items],
        "debug_rows": debug_rows,
        "meta": meta.to_dict(),
    }


class ExportRequest(BaseModel):
    items: list[dict]
    meta: dict = {}


@app.post("/export")
def export_excel(req: ExportRequest):
    """Export caller-supplied rows to Excel in the standard invoice template."""
    line_items = [
        LineItem(item=r["item"], amount=float(r["amount"]))
        for r in req.items
    ]
    meta = InvoiceMetadata(**{
        k: v for k, v in req.meta.items()
        if k in InvoiceMetadata.__dataclass_fields__
    })
    xlsx_bytes = build_excel(line_items, meta)
    filename = f"invoice_{meta.invoice_no or 'export'}.xlsx"
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
