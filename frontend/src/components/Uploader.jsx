import React, { useRef, useState } from "react";

const MAX_MB = 10;

export default function Uploader({ onUpload, loading }) {
  const inputRef = useRef();
  const [dragOver, setDragOver] = useState(false);
  const [error, setError] = useState("");

  function validate(file) {
    if (!file) return "No file selected.";
    if (file.type !== "application/pdf") return "Only PDF files are accepted.";
    if (file.size > MAX_MB * 1024 * 1024) return `File must be under ${MAX_MB} MB.`;
    return null;
  }

  function handle(file) {
    const err = validate(file);
    if (err) { setError(err); return; }
    setError("");
    onUpload(file);
  }

  return (
    <div style={styles.wrapper}>
      <div
        style={{ ...styles.dropzone, ...(dragOver ? styles.dragOver : {}) }}
        onClick={() => inputRef.current.click()}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => { e.preventDefault(); setDragOver(false); handle(e.dataTransfer.files[0]); }}
      >
        <span style={styles.icon}>📄</span>
        <p style={styles.label}>
          {loading ? "Processing..." : "Drop a PDF here or click to browse"}
        </p>
        <p style={styles.hint}>Max {MAX_MB} MB · PDF only</p>
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf"
          style={{ display: "none" }}
          onChange={(e) => handle(e.target.files[0])}
        />
      </div>
      {error && <p style={styles.error}>{error}</p>}
    </div>
  );
}

const styles = {
  wrapper: { width: "100%", maxWidth: 520, margin: "0 auto" },
  dropzone: {
    border: "2px dashed #94a3b8",
    borderRadius: 12,
    padding: "40px 24px",
    textAlign: "center",
    cursor: "pointer",
    background: "#fff",
    transition: "border-color 0.2s, background 0.2s",
  },
  dragOver: { borderColor: "#6366f1", background: "#eef2ff" },
  icon: { fontSize: 40 },
  label: { marginTop: 12, fontWeight: 600, color: "#334155" },
  hint: { marginTop: 6, fontSize: 13, color: "#94a3b8" },
  error: { marginTop: 10, color: "#dc2626", fontSize: 14, textAlign: "center" },
};
