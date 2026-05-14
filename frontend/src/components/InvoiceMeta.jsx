import React from "react";

function Field({ label, value }) {
  if (!value) return null;
  return (
    <div style={S.field}>
      <span style={S.label}>{label}</span>
      <span style={S.value}>{value}</span>
    </div>
  );
}

function AmountField({ label, value, highlight }) {
  if (value == null) return null;
  const fmt = Math.abs(value).toLocaleString("en-US", {
    minimumFractionDigits: 2, maximumFractionDigits: 2,
  });
  return (
    <div style={{ ...S.field, ...(highlight ? S.highlightField : {}) }}>
      <span style={highlight ? S.labelBold : S.label}>{label}</span>
      <span style={highlight ? S.valueBold : S.value}>{fmt}</span>
    </div>
  );
}

export default function InvoiceMeta({ meta }) {
  if (!meta) return null;
  const hasAny = meta.vendor || meta.invoice_no || meta.invoice_date || meta.billed_to;
  if (!hasAny) return null;

  return (
    <div style={S.card}>
      {/* Title bar mimicking Excel row 1 */}
      {(meta.vendor || meta.month_year) && (
        <div style={S.titleBar}>
          <span style={S.titleText}>
            {[meta.vendor, meta.month_year ? `Tax Invoice ${meta.month_year}` : "Tax Invoice"]
              .filter(Boolean).join(" – ")}
          </span>
        </div>
      )}

      <div style={S.body}>
        {/* Left: header fields */}
        <div style={S.left}>
          <Field label="Invoice No" value={meta.invoice_no} />
          <Field label="Invoice Date" value={meta.invoice_date} />
          <Field label="Billed To" value={meta.billed_to} />
          <Field label="Account No" value={meta.account_no} />
        </div>

        {/* Right: amounts */}
        <div style={S.right}>
          <AmountField label={`Subtotal (excl. GST)`} value={meta.subtotal} />
          <AmountField
            label={`GST (${meta.gst_rate != null ? meta.gst_rate + "%" : "9%"})`}
            value={meta.gst_amount}
          />
          <AmountField label="Total (incl. GST)" value={meta.total} highlight />
        </div>
      </div>
    </div>
  );
}

const S = {
  card: {
    background: "#fff",
    borderRadius: 12,
    overflow: "hidden",
    boxShadow: "0 1px 4px rgba(0,0,0,.08)",
  },
  titleBar: {
    background: "#1A1F71",
    padding: "12px 20px",
  },
  titleText: {
    color: "#fff",
    fontWeight: 700,
    fontSize: 15,
  },
  body: {
    display: "flex",
    gap: 24,
    padding: "16px 20px",
    flexWrap: "wrap",
  },
  left: { flex: "1 1 260px", display: "flex", flexDirection: "column", gap: 8 },
  right: { flex: "0 0 220px", display: "flex", flexDirection: "column", gap: 8 },
  field: {
    display: "flex", justifyContent: "space-between", alignItems: "baseline",
    gap: 8, fontSize: 13,
  },
  highlightField: {
    background: "#D6E4FF",
    borderRadius: 6,
    padding: "4px 8px",
    marginLeft: -8,
    marginRight: -8,
  },
  label: { color: "#64748b", whiteSpace: "nowrap" },
  labelBold: { color: "#1A1F71", fontWeight: 700, whiteSpace: "nowrap" },
  value: { color: "#1e293b", fontWeight: 500, textAlign: "right" },
  valueBold: { color: "#1A1F71", fontWeight: 700, textAlign: "right" },
};
