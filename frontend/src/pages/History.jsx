import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function History() {
  const [history, setHistory] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/history").then(setHistory).catch((e) => setError(e.message));
  }, []);

  return (
    <div className="container">
      <h1>Tenure history</h1>
      {error && <p className="error">{error}</p>}
      {history.map((t) => (
        <div key={t.id} className="card">
          <h3>{t.label} — {t.status}</h3>
          <div>{t.start_date} to {t.end_date}</div>
          <ul>
            {t.positions.map((p, i) => (
              <li key={i}>{p.role_name.replaceAll("_", " ")}: {p.member_name || "—"}</li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}
