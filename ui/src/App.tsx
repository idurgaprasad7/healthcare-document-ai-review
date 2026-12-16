import React, { useEffect, useMemo, useState } from "react";
import { Decision, LABELS, Result } from "./types";

const pct = (n: number) => `${Math.round(n * 100)}%`;

export default function App() {
  const [results, setResults] = useState<Result[]>([]);
  const [filter, setFilter] = useState<"review" | "all">("review");
  const [selected, setSelected] = useState<string | null>(null);
  const [reviewer, setReviewer] = useState("reviewer@example.com");
  const [newLabel, setNewLabel] = useState("");
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [comment, setComment] = useState("");
  const [done, setDone] = useState<Record<string, string>>({});
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("/api/results").then((r) => r.json()).then((rows: Result[]) => {
      setResults(rows);
      const first = rows.find((r) => r.needs_review);
      setSelected(first ? first.file : rows[0]?.file ?? null);
    }).catch(() => setError("Could not load results"));
  }, []);

  const queue = useMemo(
    () => results.filter((r) => filter === "all" || r.needs_review),
    [results, filter]
  );
  const doc = results.find((r) => r.file === selected) ?? null;

  useEffect(() => { setNewLabel(""); setEdits({}); setComment(""); setError(""); }, [selected]);

  async function submit(action: "accept" | "override") {
    if (!doc) return;
    const body: Decision = { file: doc.file, reviewer, action, ai_label: doc.predicted };
    if (action === "override") {
      if (newLabel) body.new_label = newLabel;
      const changes = Object.fromEntries(Object.entries(edits).filter(([, v]) => v.trim() !== ""));
      if (Object.keys(changes).length) body.field_changes = changes;
    }
    if (comment) body.comment = comment;
    const res = await fetch("/api/decisions", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    if (!res.ok) { setError((await res.json()).error); return; }
    setDone({ ...done, [doc.file]: action });
    const next = queue.find((r) => r.file !== doc.file && !done[r.file]);
    if (next) setSelected(next.file);
  }

  const reviewCount = results.filter((r) => r.needs_review).length;

  return (
    <div className="layout">
      <header>
        <h1>Document AI Review</h1>
        <span>{results.length} documents · {reviewCount} need review · {Object.keys(done).length} decided this session</span>
        <label>Reviewer <input value={reviewer} onChange={(e) => setReviewer(e.target.value)} /></label>
      </header>
      <aside>
        <div className="tabs">
          <button className={filter === "review" ? "on" : ""} onClick={() => setFilter("review")}>Needs review</button>
          <button className={filter === "all" ? "on" : ""} onClick={() => setFilter("all")}>All</button>
        </div>
        <ul>
          {queue.map((r) => (
            <li key={r.file} className={r.file === selected ? "sel" : ""} onClick={() => setSelected(r.file)}>
              <b>{r.file}</b>
              <small>{r.predicted} · {pct(r.confidence)}{done[r.file] ? ` · ${done[r.file]}ed` : ""}</small>
            </li>
          ))}
        </ul>
      </aside>
      <main>
        {error && <p className="err">{error}</p>}
        {doc && (
          <>
            <section className="row">
              <img src={`/scan/${doc.file.replace(".pdf", ".png")}`} alt={doc.file} />
              <div>
                <h2>{doc.predicted} <span className="conf">{pct(doc.confidence)} confidence</span></h2>
                <p>OCR confidence {doc.ocr_conf}%</p>
                {doc.evidence?.length > 0 && <p>Evidence: {doc.evidence.map((e) => <code key={e}>{e}</code>)}</p>}
                {doc.issues.length > 0 && <ul className="issues">{doc.issues.map((i) => <li key={i}>{i}</li>)}</ul>}
                <table>
                  <thead><tr><th>Field</th><th>AI value</th><th>Evidence</th><th>Correction</th></tr></thead>
                  <tbody>
                    {Object.entries(doc.fields).map(([k, f]) => (
                      <tr key={k}>
                        <td>{k}</td><td>{f.value}</td><td><code>{f.evidence}</code></td>
                        <td><input value={edits[k] ?? ""} placeholder="leave blank to keep"
                          onChange={(e) => setEdits({ ...edits, [k]: e.target.value })} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <div className="actions">
                  <select value={newLabel} onChange={(e) => setNewLabel(e.target.value)}>
                    <option value="">Keep label</option>
                    {LABELS.map((l) => <option key={l} value={l}>{l}</option>)}
                  </select>
                  <input value={comment} placeholder="Comment (optional)" onChange={(e) => setComment(e.target.value)} />
                  <button className="accept" onClick={() => submit("accept")}>Accept</button>
                  <button className="override" onClick={() => submit("override")}>Override</button>
                </div>
              </div>
            </section>
          </>
        )}
      </main>
    </div>
  );
}
