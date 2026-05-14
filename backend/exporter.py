"""Build a styled Excel workbook matching the Stripe fees invoice template."""
import io

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from parser import InvoiceMetadata, LineItem

# ── Brand colours (from template) ────────────────────────────────────────────
_INDIGO = "001A1F71"
_LIGHT_BLUE = "00D6E4FF"
_LIGHT_GRAY = "00F0F0F0"
_WHITE = "00FFFFFF"
_DARK = "00333333"
_GRAY = "00666666"

_THIN = Side(border_style="thin")


def _font(bold=False, size=10, color=_DARK):
    return Font(bold=bold, size=size, color=color)


def _fill(hex_color):
    return PatternFill("solid", fgColor=hex_color)


def _align(h="left", wrap=False):
    return Alignment(horizontal=h, wrap_text=wrap, vertical="center")


def _set(ws, coord, value=None, font=None, fill=None, alignment=None, number_format=None, border=None):
    cell = ws[coord]
    if value is not None:
        cell.value = value
    if font:
        cell.font = font
    if fill:
        cell.fill = fill
    if alignment:
        cell.alignment = alignment
    if number_format:
        cell.number_format = number_format
    if border:
        cell.border = border
    return cell


def build_excel(items: list[LineItem], meta: InvoiceMetadata | None = None) -> bytes:
    if meta is None:
        meta = InvoiceMetadata()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Invoice"

    # ── Column widths ─────────────────────────────────────────────────────────
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 28
    ws.column_dimensions["C"].width = 50
    ws.column_dimensions["D"].width = 20

    vendor_short = meta.vendor.split()[0].title() if meta.vendor else "Invoice"

    # ── Row 1: Title ──────────────────────────────────────────────────────────
    ws.row_dimensions[1].height = 30
    title = (
        f"{meta.vendor} – Tax Invoice {meta.month_year}"
        if meta.vendor and meta.month_year
        else "Tax Invoice"
    )
    _set(ws, "B1", title, font=_font(bold=True, size=14, color=_INDIGO), alignment=_align("left"))
    ws.merge_cells("B1:D1")

    # ── Row 2: Metadata ───────────────────────────────────────────────────────
    ws.row_dimensions[2].height = 16
    parts = []
    if meta.invoice_no:
        parts.append(f"Invoice No: {meta.invoice_no}")
    if meta.billed_to:
        parts.append(f"Billed to: {meta.billed_to}")
    if meta.invoice_date:
        parts.append(f"Invoice Date: {meta.invoice_date}")
    _set(ws, "B2", "  |  ".join(parts), font=_font(size=9, color=_GRAY), alignment=_align("left"))
    ws.merge_cells("B2:D2")

    # ── Row 3: Spacer ─────────────────────────────────────────────────────────
    ws.row_dimensions[3].height = 8

    # ── Row 4: Column headers ─────────────────────────────────────────────────
    ws.row_dimensions[4].height = 22
    hdr_border = Border(top=_THIN, bottom=_THIN)
    hdr_font = _font(bold=True, size=11, color=_WHITE)
    hdr_fill = _fill(_INDIGO)
    for col, label, align in [
        ("B", "Account Number", "left"),
        ("C", "Fee Description", "left"),
        ("D", "Fee Amount (SGD)", "right"),
    ]:
        _set(ws, f"{col}4", label, font=hdr_font, fill=hdr_fill,
             alignment=_align(align), border=hdr_border)

    # ── Data rows ─────────────────────────────────────────────────────────────
    row = 5
    data_font = _font(size=10, color=_DARK)
    for item in items:
        ws.row_dimensions[row].height = 16
        _set(ws, f"B{row}", meta.account_no or "", font=data_font, alignment=_align("left"))
        _set(ws, f"C{row}", item.item, font=data_font, alignment=_align("left", wrap=True))
        _set(ws, f"D{row}", item.amount, font=data_font,
             alignment=_align("right"), number_format="#,##0.00")
        row += 1

    # ── Spacer ────────────────────────────────────────────────────────────────
    ws.row_dimensions[row].height = 8
    row += 1

    # ── Compute totals ────────────────────────────────────────────────────────
    fee_items = [i for i in items if not i.is_summary]
    subtotal = meta.subtotal if meta.subtotal is not None else round(sum(i.amount for i in fee_items), 2)
    gst_rate = meta.gst_rate if meta.gst_rate is not None else 9.0
    gst_amount = meta.gst_amount if meta.gst_amount is not None else round(subtotal * gst_rate / 100, 2)
    total = meta.total if meta.total is not None else round(subtotal + gst_amount, 2)

    # ── Total excl. GST ───────────────────────────────────────────────────────
    ws.row_dimensions[row].height = 18
    _set(ws, f"B{row}", f"Total {vendor_short} Fees (excl. GST)",
         font=_font(bold=True, size=10), fill=_fill(_LIGHT_GRAY), alignment=_align("left"))
    ws.merge_cells(f"B{row}:C{row}")
    _set(ws, f"D{row}", subtotal, font=_font(bold=True, size=10), fill=_fill(_LIGHT_GRAY),
         alignment=_align("right"), number_format="#,##0.00")
    row += 1

    # ── Total GST ─────────────────────────────────────────────────────────────
    ws.row_dimensions[row].height = 18
    _set(ws, f"B{row}", f"Total GST ({gst_rate:.0f}%)",
         font=_font(bold=True, size=10), fill=_fill(_LIGHT_GRAY), alignment=_align("left"))
    ws.merge_cells(f"B{row}:C{row}")
    _set(ws, f"D{row}", gst_amount, font=_font(bold=True, size=10), fill=_fill(_LIGHT_GRAY),
         alignment=_align("right"), number_format="#,##0.00")
    row += 1

    # ── Total incl. GST ───────────────────────────────────────────────────────
    ws.row_dimensions[row].height = 18
    _set(ws, f"B{row}", f"Total {vendor_short} Fees (incl. GST)",
         font=_font(bold=True, size=11, color=_INDIGO), fill=_fill(_LIGHT_BLUE),
         alignment=_align("left"))
    ws.merge_cells(f"B{row}:C{row}")
    _set(ws, f"D{row}", total,
         font=_font(bold=True, size=11, color=_INDIGO), fill=_fill(_LIGHT_BLUE),
         alignment=_align("right"), number_format="#,##0.00")
    row += 1

    # ── Spacer ────────────────────────────────────────────────────────────────
    row += 1

    # ── Footer ────────────────────────────────────────────────────────────────
    ws.row_dimensions[row].height = 14
    _set(ws, f"B{row}", "* All amounts in SGD. Fee amounts exclude GST.",
         font=_font(size=9, color=_GRAY), alignment=_align("left"))
    ws.merge_cells(f"B{row}:D{row}")

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
