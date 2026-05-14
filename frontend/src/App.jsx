import React, { useState } from "react";
import Uploader from "./components/Uploader.jsx";
import InvoiceMeta from "./components/InvoiceMeta.jsx";
import LineItems from "./components/LineItems.jsx";
import DebugView from "./components/ResultsTable.jsx";

const _style = document.createElement("style");
_style.textContent = "@keyframes spin { to { transform: rotate(360deg); } }";
document.head.appendChild(_style);

const API = import.meta.env.VITE_API_URL || "";

export default function App() {
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [checked, setChecked] = useState([]);
  const [showDebug, setShowDebug] = useState(false);

  async function handleUpload(file) {
    setLoading(true);
    setError("");
    setResult(null);
    setChecked([]);
    setShowDebug(false);

    const form = new FormData();
    form.append("file", file);

    try {
      const res = await fetch(`${API}/upload`, { method: "POST", body: form });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || "Upload failed.");
      setResult(json);
      setChecked(json.items.map((r) => !r.is_summary));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleExport() {
    if (!result) return;
    const selected = result.items.filter((_, i) => checked[i]);
    if (selected.length === 0) {
      setError("Select at least one row to export.");
      return;
    }
    setExporting(true);
    setError("");
    try {
      const res = await fetch(`${API}/export`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ items: selected, meta: result.meta }),

      });
      if (!res.ok) {
        const j = await res.json().catch(() => ({}));
        throw new Error(j.detail || "Export failed.");
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const cd = res.headers.get("Content-Disposition") || "";
      const fn = cd.match(/filename="([^"]+)"/)?.[1] || "invoice_export.xlsx";
      a.download = fn;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message);
    } finally {
      setExporting(false);
    }
  }

  function toggleRow(i) {
    setChecked((prev) => prev.map((v, idx) => (idx === i ? !v : v)));
  }

  function toggleAll(val) {
    setChecked((prev) => prev.map(() => val));
  }

  return (
    <div style={S.page}>
      <header style={S.header}>
        <h1 style={S.title}>Invoice OCR</h1>
        <p style={S.subtitle}>Extract line items from PDF invoices — layout-aware, no AI</p>
      </header>

      <main style={S.main}>
        <Uploader onUpload={handleUpload} loading={loading} />

        {loading && (
          <div style={S.status}>
            <span style={S.spinner} /> Extracting data, please wait…
          </div>
        )}

        {error && <div style={S.errorBanner}>{error}</div>}

        {result && (
          <>
            <div style={S.actions}>
              <button
                style={exporting ? S.exportBtnDisabled : S.exportBtn}
                onClick={handleExport}
                disabled={exporting}
              >
                {exporting ? "Generating…" : "Download Excel (.xlsx)"}
              </button>
              <button style={S.debugBtn} onClick={() => setShowDebug((v) => !v)}>
                {showDebug ? "Hide" : "Show"} debug rows
              </button>
              <button style={S.resetBtn} onClick={() => setResult(null)}>
                Upload another
              </button>
            </div>

            <InvoiceMeta meta={result.meta} />

            <LineItems
              items={result.items}
              checked={checked}
              onToggle={toggleRow}
              onToggleAll={toggleAll}
            />

            {showDebug && <DebugView rows={result.debug_rows} />}
          </>
        )}
      </main>
    </div>
  );
}

const S = {
  page: { minHeight: "100vh", background: "#f5f7fa" },
  header: { background: "#1A1F71", padding: "32px 24px", textAlign: "center" },
  title: { color: "#fff", fontSize: 28, fontWeight: 800, margin: 0 },
  subtitle: { color: "#a5b4fc", marginTop: 6, fontSize: 15 },
  main: {
    maxWidth: 820,
    margin: "0 auto",
    padding: "32px 16px",
    display: "flex",
    flexDirection: "column",
    gap: 20,
  },
  status: {
    textAlign: "center", color: "#1A1F71", fontWeight: 500,
    display: "flex", alignItems: "center", justifyContent: "center", gap: 10,
  },
  spinner: {
    display: "inline-block", width: 18, height: 18,
    border: "3px solid #c7d2fe", borderTopColor: "#1A1F71",
    borderRadius: "50%", animation: "spin 0.8s linear infinite",
  },
  errorBanner: {
    background: "#fee2e2", color: "#dc2626", borderRadius: 8,
    padding: "12px 16px", fontSize: 14,
  },
  actions: { display: "flex", gap: 12, justifyContent: "flex-end", flexWrap: "wrap" },
  exportBtn: {
    background: "#1A1F71", color: "#fff", border: "none",
    borderRadius: 8, padding: "10px 20px", fontWeight: 600, cursor: "pointer", fontSize: 14,
  },
  exportBtnDisabled: {
    background: "#9ca3af", color: "#fff", border: "none",
    borderRadius: 8, padding: "10px 20px", fontWeight: 600, cursor: "not-allowed", fontSize: 14,
  },
  debugBtn: {
    background: "#fff", color: "#1A1F71", border: "1px solid #1A1F71",
    borderRadius: 8, padding: "10px 20px", fontWeight: 600, cursor: "pointer", fontSize: 14,
  },
  resetBtn: {
    background: "#fff", color: "#475569", border: "1px solid #cbd5e1",
    borderRadius: 8, padding: "10px 20px", fontWeight: 600, cursor: "pointer", fontSize: 14,
  },
};
