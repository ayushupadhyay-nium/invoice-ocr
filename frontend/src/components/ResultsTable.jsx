import React from "react";

export default function DebugView({ rows }) {
  if (!rows || rows.length === 0) return null;

  return (
    <div style={S.card}>
      <h2 style={S.heading}>Debug — detected rows</h2>
      <p style={S.hint}>
        Every visual row found by the layout parser. Rows with a detected amount
        are highlighted.
      </p>
      <div style={S.overflow}>
        <table style={S.table}>
          <thead>
            <tr>
              <th style={S.th}>Y</th>
              <th style={S.th}>Row text → detected amount</th>
              <th style={{ ...S.th, ...S.right }}>Amount</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={i} style={row.has_amount ? S.highlight : {}}>
                <td style={{ ...S.td, ...S.mono, whiteSpace: "nowrap" }}>
                  {row.y0}
                </td>
                <td style={{ ...S.td, ...S.mono }}>{row.text}</td>
                <td style={{ ...S.td, ...S.right, ...S.mono }}>
                  {row.has_amount ? row.amount?.toFixed(2) : ""}
                </td>
              </tr>
            ))}
          </tbody>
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
  heading: { fontSize: 16, fontWeight: 700, color: "#1e293b", marginBottom: 6 },
  hint: { color: "#64748b", fontSize: 13, marginBottom: 14 },
  overflow: { overflowX: "auto" },
  table: { width: "100%", borderCollapse: "collapse", fontSize: 12 },
  th: {
    textAlign: "left",
    padding: "8px 10px",
    background: "#f1f5f9",
    fontWeight: 600,
    color: "#475569",
    borderBottom: "2px solid #e2e8f0",
  },
  td: { padding: "6px 10px", borderBottom: "1px solid #f1f5f9", color: "#334155" },
  mono: { fontFamily: "monospace" },
  right: { textAlign: "right" },
  highlight: { background: "#f0fdf4" },
};
