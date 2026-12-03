import { useEffect, useState } from "react";

// Checkbox ids match the keys POST /api/predict expects.
const METHODS = [
  { id: "classmates", label: "Asking Classmates" },
  { id: "already_know", label: "Asking Someone You Already Know" },
  { id: "worked_before", label: "Asking Someone You've Worked With" },
  { id: "insta_iso", label: 'Instagram ISOs ("In Search Of")' },
  { id: "peer_rec", label: "Word-of-mouth / Peer Recommendations" },
];

export default function App() {
  const [rows, setRows] = useState([]);
  const [checked, setChecked] = useState(
    Object.fromEntries(METHODS.map((m) => [m.id, false]))
  );
  const [result, setResult] = useState("");

  useEffect(() => {
    fetch("/api/data")
      .then((res) => res.json())
      .then(setRows);
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    const payload = Object.fromEntries(
      METHODS.map((m) => [m.id, checked[m.id] ? 1 : 0])
    );
    const res = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const out = await res.json();
    setResult(`Pattern: ${out.segment} -> Recommendation: ${out.recommendation}`);
  }

  return (
    <>
      <h3>Database Sample (role_hires)</h3>
      <table border="1">
        <thead>
          <tr>
            <th>role_hired</th>
            <th>would_hire_again</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              <td>{r.role_hired}</td>
              <td>{r.would_hire_again}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <hr />

      <h3>New Job Post: Past Search Methods Used</h3>
      <form onSubmit={handleSubmit}>
        {METHODS.map((m) => (
          <span key={m.id}>
            <label>
              <input
                type="checkbox"
                id={m.id}
                checked={checked[m.id]}
                onChange={(e) =>
                  setChecked({ ...checked, [m.id]: e.target.checked })
                }
              />{" "}
              {m.label}
            </label>
            <br />
          </span>
        ))}
        <br />
        <button type="submit">Get Hiring Pattern &amp; Recommendation</button>
      </form>

      <p>{result}</p>
    </>
  );
}
