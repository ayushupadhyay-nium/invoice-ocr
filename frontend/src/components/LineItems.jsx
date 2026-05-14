import React from "react";

function fmt(amount) {
  if (amount == null) return "—";
  const abs = Math.abs(amount).toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  return amount < 0 ? `(${abs})` : abs;
}

export default function LineItems({ items, checked, onToggle, onToggleAll }) {
  if (!items || items.length === 0) {
    return (
      <div style={S.card}>
        <h2 style={S.heading}>Line Items</h2>
        <p style={S.empty}>No line items detected.</p>
      </div>
    );
  }

  const selectedItems = items.filter((_, i) => checked[i]);
  const total = selectedItems.reduce((sum, r) => sum + (r.amount ?? 0), 0);
  const allChecked = items.every((_, i) => checked[i]);
  const someChecked = items.some((_, i) => checked[i]);

  return (
    <div style={S.card}>
      <div style={S.headerRow}>
        <h2 style={S.heading}>Line Items</h2>
        <span style={S.badge}>{selectedItems.length} / {items.length} selected</span>
      </div>
      <p style={S.hint}>
        Uncheck rows to exclude them from the Excel export. Summary rows (Subtotal, GST, Total) are
        pre-unchecked.
      </p>
      <div style={S.overflow}>
        <table style={S.table}>
          <thead>
            <tr>
              <th style={{ ...S.th, width: 36, textAlign: "center" }}>
                <input
                  type="checkbox"
                  checked={allChecked}
                  ref={(el) => el && (el.indeterminate = someChecked && !allChecked)}
                  onChange={() => onToggleAll(!allChecked)}
                />
              </th>
              <th style={S.th}>Item</th>
              <th style={{ ...S.th, ...S.right }}>Amount</th>
            </tr>
          </thead>
          <tbody>
            {items.map((row, i) => (
              <tr
                key={i}
                style={{
                  ...(i % 2 === 0 ? S.rowEven : S.rowOdd),
                  opacity: checked[i] ? 1 : 0.4,
                }}
              >
                <td style={{ ...S.td, textAlign: "center" }}>
                  <input
                    type="checkbox"
                    checked={!!checked[i]}
                    onChange={() => onToggle(i)}
                  />
                </td>
                <td style={S.td}>{row.item}</td>
                <td
                  style={{
                    ...S.td,
                    ...S.right,
                    color: row.amount < 0 ? "#dc2626" : "#1e293b",
                  }}
                >
                  {fmt(row.amount)}
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr style={S.totalRow}>
              <td style={{ ...S.td, ...S.totalLabel }} />
              <td style={{ ...S.td, ...S.totalLabel }}>
                Selected total ({selectedItems.length} rows)
              </td>
              <td
                style={{
                  ...S.td,
                  ...S.right,
                  ...S.totalLabel,
                  color: total < 0 ? "#dc2626" : "#1e293b",
                }}
              >
                {fmt(total)}
              </td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  );
}

const S = {
  card: {
    background: "#fff",
    borderRadius: 12,
    padding: 24,
    boxShadow: "0 1px 4px rgba(0,0,0,.08)",
  },
  headerRow: { display: "flex", alignItems: "center", gap: 10, marginBottom: 8 },
  heading: { fontSize: 18, fontWeight: 700, color: "#1e293b", margin: 0 },
  badge: {
    background: "#eef2ff",
    color: "#6366f1",
    fontSize: 12,
    fontWeight: 600,
    borderRadius: 99,
    padding: "2px 10px",
  },
  hint: { color: "#64748b", fontSize: 13, marginBottom: 14 },
  empty: { color: "#94a3b8", fontStyle: "italic" },
  overflow: { overflowX: "auto" },
  table: { width: "100%", borderCollapse: "collapse", fontSize: 14 },
  th: {
    textAlign: "left",
    padding: "10px 12px",
    background: "#f1f5f9",
    fontWeight: 600,
    color: "#475569",
    borderBottom: "2px solid #e2e8f0",
  },
  td: { padding: "10px 12px", borderBottom: "1px solid #f1f5f9", color: "#1e293b" },
  right: { textAlign: "right" },
  rowEven: { background: "#fff" },
  rowOdd: { background: "#fafafa" },
  totalRow: { background: "#f8fafc" },
  totalLabel: { fontWeight: 700, borderTop: "2px solid #e2e8f0" },
};
