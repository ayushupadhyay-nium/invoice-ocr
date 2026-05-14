"""Layout-aware extraction of line items and invoice metadata.

LINE ITEM ALGORITHM (two-pass):
  Pass 1 – Group words into visual rows by Y proximity. Identify "anchor" rows
            (rows containing an amount in the right zone) vs. description-only rows.
  Pass 2 – Assign each description-only row to the anchor it belongs to:
    • If it is within THRESHOLD_PRE pts of the NEXT anchor → pre-description of that anchor
      (handles Stripe-style: description appears above the amount on the next line).
    • Elif it is within THRESHOLD_POST pts of the PREVIOUS anchor → post-description of
      that anchor (handles StratAgile-style: sub-items appear below the amount).
    • Otherwise → orphaned row (headers, email body, footers); skip.

AMOUNT COLUMN SELECTION:
  When a row has two amounts in the right zone at different x positions (gap > 50 pt),
  the LEFTMOST is preferred. This handles invoices with a Fee Amount + GST column
  layout (e.g. Stripe), where the rightmost column is GST, not the chargeable fee.

METADATA ALGORITHM:
  Reconstruct text in reading order using positional filters (top section = vendor,
  left-middle section = billed-to, bottom section = totals) to avoid false matches.
"""
import re
from dataclasses import dataclass, asdict

# ── Amount detection ──────────────────────────────────────────────────────────

_AMOUNT_RE = re.compile(r"^[-−]?\$?[\d,]+\.\d{2}$")
_AMOUNT_PAREN_RE = re.compile(r"^\([\d,]+\.\d{2}\)$")
_MINUS_TOKENS = {"-", "−", "–"}

# Y-proximity thresholds (in PDF points, ~14 pt = 1 line height)
ROW_Y_TOLERANCE = 4      # words on the same visual line
RIGHT_ZONE_FRACTION = 0.55  # amounts must start in the right 45% of page width
THRESHOLD_PRE = 25       # ≤ this pt from next anchor → pre-description
THRESHOLD_POST = 45      # ≤ this pt from prev anchor → post-description
MULTI_COLUMN_GAP = 50    # x-gap (pt) between two right-zone amounts → distinct columns
HEADER_SPAN_FRACTION = 0.65  # row spanning this fraction of page width → table header, skip

# ── Summary/total row detection ───────────────────────────────────────────────

_SUMMARY_RE = re.compile(
    r"^(sub)?total(s|\s+amount(\s+due)?|\s*\([a-z]+\))?$"
    r"|^(amount\s+due|balance\s+due|grand\s+total)$"
    r"|^gst(\s*[@\(][\d.]+%\)?)?$"
    r"|^vat(\s*[@\(][\d.]+%\)?)?$"
    r"|^tax(\s*[@\(][\d.]+%\)?)?$"
    r"|total\s+of\s+standard"
    r"|gst\s*@\s*[\d.]+%"
    r"|^total\s+gst"
    r"|^stripe\s+fees$"
    r"|total\s+stripe\s+fees"
    r"|^total$",
    re.IGNORECASE,
)

# ── Metadata regex patterns ───────────────────────────────────────────────────

_RE_INV_NO = re.compile(
    r"(?:TAX\s+)?INVOICE\s+(?:NO\.?|NUMBER)\s*:?\s*([A-Z0-9][A-Z0-9\-/]{2,})",
    re.IGNORECASE,
)
_RE_DATE = re.compile(
    r"(?<!DUE\s)\bDATE\s+"
    r"(\w{3,}\s+\d{1,2},?\s+\d{4}"          # Apr 30, 2026
    r"|\d{1,2}\s+\w{3,},?\s+\d{4}"           # 10 Apr 2026
    r"|\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})",   # 10/04/2026
    re.IGNORECASE,
)
_RE_BILLED_TO = re.compile(
    r"(?:BILLED?\s+TO|BILL\s+TO)\s+"
    r"([A-Z][A-Za-z&\-\.]{0,30}(?:\s+[A-Z][A-Za-z&\-\.]{0,30}){0,4}"
    r"\s+(?:PTE\.?\s+LTD\.?|PTE\s+LIMITED|PRIVATE\s+LIMITED"
    r"|INC\.?|CORP(?:ORATION)?|LIMITED|LLC|SDN\.?\s+BHD\.?))",
    re.IGNORECASE,
)
_RE_ACCT = re.compile(
    r"\bACCOUNT\s+(?:NO\.?|NUMBER)\s+([A-Z0-9][A-Z0-9_\-]{2,})",
    re.IGNORECASE,
)
_RE_GST = re.compile(
    r"GST\s*@\s*([\d]+(?:\.\d+)?)%\s*\$?\s*([\d,]+\.\d{2})",
    re.IGNORECASE,
)
_RE_GST2 = re.compile(
    r"(?:total\s+)?GST\s*\(([\d.]+)%\)[^\d]*([\d,]+\.\d{2})",
    re.IGNORECASE,
)
_RE_TOTAL = re.compile(r"\bTOTAL\b[^\d$]*\$?\s*([\d,]+\.\d{2})", re.IGNORECASE)
_RE_COMPANY = re.compile(
    r"([A-Z][A-Za-z\-]{1,30}(?:\s+[A-Z][A-Za-z\-\.]{0,30}){0,3}"
    r"\s+(?:PTE\.?\s+LTD\.?|PTE\s+LIMITED|PRIVATE\s+LIMITED"
    r"|INC\.?|CORP(?:ORATION)?|LIMITED|LLC|SDN\.?\s+BHD\.?))",
    re.IGNORECASE,
)
_RE_MONTH = re.compile(r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b\s+(\d{4})", re.IGNORECASE)
_RE_SERVICE_MONTH = re.compile(r"Service\s+Month\s+(\w{3,})\s+(\d{4})", re.IGNORECASE)


# ── Data models ───────────────────────────────────────────────────────────────

@dataclass
class InvoiceMetadata:
    vendor: str = ""
    invoice_no: str = ""
    invoice_date: str = ""
    billed_to: str = ""
    account_no: str = ""
    gst_rate: float | None = None
    gst_amount: float | None = None
    subtotal: float | None = None
    total: float | None = None
    month_year: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class LineItem:
    item: str
    amount: float
    is_summary: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


# ── Amount parsing ────────────────────────────────────────────────────────────

def _parse_amount(text: str) -> float | None:
    t = text.strip()
    if _AMOUNT_PAREN_RE.match(t):
        return -float(t[1:-1].replace(",", ""))
    if _AMOUNT_RE.match(t):
        negative = t[0] in ("-", "−")
        val = t.lstrip("-−").lstrip("$").replace(",", "")
        try:
            return -float(val) if negative else float(val)
        except ValueError:
            return None
    return None


def _is_summary_row(desc: str) -> bool:
    return bool(_SUMMARY_RE.search(desc.strip()))


# ── Row grouping ──────────────────────────────────────────────────────────────

def _group_rows(words: list[dict]) -> list[list[dict]]:
    if not words:
        return []
    sw = sorted(words, key=lambda w: (w["page"], w["y0"], w["x0"]))
    rows: list[list[dict]] = []
    cur = [sw[0]]
    ref_y, ref_pg = sw[0]["y0"], sw[0]["page"]
    for w in sw[1:]:
        if w["page"] != ref_pg or abs(w["y0"] - ref_y) > ROW_Y_TOLERANCE:
            rows.append(sorted(cur, key=lambda x: x["x0"]))
            cur = [w]
            ref_y, ref_pg = w["y0"], w["page"]
        else:
            cur.append(w)
            ref_y = min(ref_y, w["y0"])
    if cur:
        rows.append(sorted(cur, key=lambda x: x["x0"]))
    return rows


def _row_to_structured(row: list[dict], right_x: float) -> dict:
    """Find the fee amount in the right zone.

    When a row contains two amounts at significantly different x positions
    (Fee Amount column vs GST column), prefer the leftmost — the fee amount.
    When only one amount is present, use it as-is.
    """
    # Collect all (idx, val, x0) for amount candidates in right zone
    candidates: list[tuple[int, float, float]] = []
    seen: set[int] = set()

    right_idxs = [i for i, w in enumerate(row) if w["x0"] >= right_x]
    for i in right_idxs:
        if i in seen:
            continue
        w = row[i]
        val = _parse_amount(w["text"])
        if val is not None:
            if i > 0 and row[i - 1]["text"] in _MINUS_TOKENS and row[i - 1]["x0"] >= right_x * 0.85:
                candidates.append((i - 1, -abs(val), row[i - 1]["x0"]))
                seen.add(i - 1)
            else:
                candidates.append((i, val, w["x0"]))
        elif i > 0 and (i - 1) not in seen and row[i - 1]["x0"] >= right_x * 0.85:
            combined = row[i - 1]["text"] + w["text"]
            val2 = _parse_amount(combined)
            if val2 is not None:
                candidates.append((i - 1, val2, row[i - 1]["x0"]))
                seen.add(i - 1)

    amount_val: float | None = None
    amount_idx: int | None = None

    if candidates:
        xs = [c[2] for c in candidates]
        if len(candidates) >= 2 and (max(xs) - min(xs)) > MULTI_COLUMN_GAP:
            # Multiple distinct columns → leftmost is the fee amount (rightmost is GST/tax)
            chosen = min(candidates, key=lambda c: c[2])
        else:
            # Single column or tightly packed → rightmost wins (standard behaviour)
            chosen = max(candidates, key=lambda c: c[2])
        amount_idx, amount_val = chosen[0], chosen[1]

    desc_words = row[:amount_idx] if amount_idx is not None else row
    desc = " ".join(w["text"] for w in desc_words).strip()
    desc_x0 = desc_words[0]["x0"] if desc_words else (row[0]["x0"] if row else 0.0)
    row_x0 = row[0]["x0"] if row else 0.0
    row_x1 = row[-1]["x1"] if row else 0.0

    return {
        "desc": desc,
        "amount": amount_val,
        "has_amount": amount_idx is not None,
        "y0": row[0]["y0"] if row else 0,
        "desc_x0": desc_x0,
        "row_x0": row_x0,
        "row_x1": row_x1,
    }


# ── Item builder ──────────────────────────────────────────────────────────────

def _build_items(structured: list[dict], page_width: float) -> list[LineItem]:
    """Build line items from anchor rows only.

    Each anchor (a row with an amount in the right zone) contributes exactly
    one item whose description is the text on that same row — the main title.
    Sub-labels on adjacent rows (e.g. "Volume fees", "Authorization fees") are
    intentionally ignored so only the primary fee description is captured.

    Exception: when an anchor's own description is a short parenthetical like
    "(Volume fees)", the nearest preceding description row is prepended so the
    item name is meaningful (handles legacy two-line invoice layouts).
    """
    anchors = [(i, s) for i, s in enumerate(structured) if s["has_amount"]]
    if not anchors:
        return []

    anchor_set = {ai for ai, _ in anchors}

    items: list[LineItem] = []
    for list_pos, (ai, s) in enumerate(anchors):
        own = s["desc"].strip()

        # If own description is a short parenthetical (e.g. "(Volume fees)"),
        # look back one non-anchor row for the actual title.
        if own.startswith("(") and len(own) < 35:
            for j in range(ai - 1, -1, -1):
                if j in anchor_set:
                    break
                candidate = structured[j]["desc"].strip()
                if candidate and not candidate.startswith("("):
                    own = candidate + " " + own
                    break

        full_desc = own
        if not full_desc:
            continue

        is_right_section = s["desc_x0"] >= page_width * 0.40
        items.append(LineItem(
            item=full_desc,
            amount=s["amount"],
            is_summary=is_right_section or _is_summary_row(full_desc),
        ))
    return items


# ── Metadata extraction ───────────────────────────────────────────────────────

def _words_to_text(words: list[dict]) -> str:
    return " ".join(w["text"] for w in sorted(words, key=lambda w: (w["page"], w["y0"], w["x0"])))


def extract_invoice_metadata(words: list[dict], page_width: float = 612.0) -> InvoiceMetadata:
    """Extract header fields using positional filters + keyword regex patterns."""
    if not words:
        return InvoiceMetadata()

    page_height = max(w["y0"] for w in words)
    full_text = _words_to_text(words)
    meta = InvoiceMetadata()

    # ── Invoice number ────────────────────────────────────────────────────────
    m = _RE_INV_NO.search(full_text)
    if m:
        meta.invoice_no = m.group(1).strip()

    # ── Invoice date ──────────────────────────────────────────────────────────
    m = _RE_DATE.search(full_text)
    if m:
        meta.invoice_date = m.group(1).strip().rstrip(",")

    # ── Month/year: prefer "Service Month" field, fall back to invoice date ──
    sm = _RE_SERVICE_MONTH.search(full_text)
    if sm:
        meta.month_year = f"{sm.group(1)} {sm.group(2)}"
    elif meta.invoice_date:
        dm = _RE_MONTH.search(meta.invoice_date)
        if dm:
            meta.month_year = f"{dm.group(1)} {dm.group(2)}"

    # ── Account number ────────────────────────────────────────────────────────
    m = _RE_ACCT.search(full_text)
    if m:
        meta.account_no = m.group(1).strip()

    # ── Vendor: first company name in top 30% of page, left 45% of width ─────
    top_left_words = [
        w for w in words
        if w["y0"] <= page_height * 0.30 and w["x0"] < page_width * 0.45
    ]
    top_left_text = _words_to_text(top_left_words)
    vm = _RE_COMPANY.search(top_left_text)
    if vm:
        meta.vendor = vm.group(1).strip()
    else:
        # Fallback: full top section
        top_text = _words_to_text([w for w in words if w["y0"] <= page_height * 0.30])
        vm = _RE_COMPANY.search(top_text)
        if vm:
            meta.vendor = vm.group(1).strip()

    # ── Billed-to: try explicit keyword first, then positional company search ──
    bt = _RE_BILLED_TO.search(full_text)
    if bt:
        meta.billed_to = bt.group(1).strip()
    else:
        mid_left_words = [
            w for w in words
            if w["x0"] < page_width * 0.50
            and page_height * 0.20 <= w["y0"] <= page_height * 0.65
        ]
        mid_left_text = _words_to_text(mid_left_words)
        bm = _RE_COMPANY.search(mid_left_text)
        if bm:
            meta.billed_to = bm.group(1).strip()

    # ── GST and totals: bottom 45% of page ───────────────────────────────────
    bottom_words = [w for w in words if w["y0"] >= page_height * 0.55]
    bottom_text = _words_to_text(bottom_words)

    # Try "GST @ rate% amount" format first (StratAgile style)
    gm = _RE_GST.search(bottom_text)
    if gm:
        try:
            meta.gst_rate = float(gm.group(1))
            meta.gst_amount = float(gm.group(2).replace(",", ""))
        except ValueError:
            pass

    # Try "GST (rate%) amount" format (Stripe style)
    if meta.gst_rate is None:
        gm2 = _RE_GST2.search(bottom_text)
        if gm2:
            try:
                meta.gst_rate = float(gm2.group(1))
                meta.gst_amount = float(gm2.group(2).replace(",", ""))
            except ValueError:
                pass

    totals = [float(m.group(1).replace(",", "")) for m in _RE_TOTAL.finditer(bottom_text)]
    if totals:
        meta.total = max(totals)

    if meta.total is not None and meta.gst_amount is not None:
        meta.subtotal = round(meta.total - meta.gst_amount, 2)

    return meta


# ── Public API ────────────────────────────────────────────────────────────────

def extract_line_items(
    words: list[dict], page_width: float
) -> tuple[list[LineItem], list[dict]]:
    """Return (line_items, debug_rows)."""
    if not words or page_width == 0:
        return [], []

    right_x = page_width * RIGHT_ZONE_FRACTION
    visual_rows = _group_rows(words)
    structured = [_row_to_structured(row, right_x) for row in visual_rows]

    debug_rows = [
        {
            "y0": round(s["y0"], 1),
            "text": s["desc"] + (f"  →  {s['amount']}" if s["has_amount"] else ""),
            "has_amount": s["has_amount"],
            "amount": s["amount"],
        }
        for s in structured
    ]

    items = _build_items(structured, page_width)
    return items, debug_rows
