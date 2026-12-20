import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import { clock } from "../format.js";

const FLAGS = ["", "NORMAL", "LOW", "HIGH", "CRITICAL", "REVIEW"];

export default function ResultsTable({ version }) {
    const [rows, setRows] = useState([]);
    const [flag, setFlag] = useState("");
    const [patient, setPatient] = useState("");
    const [error, setError] = useState("");

    const load = useCallback(async () => {
        try {
            const data = await api.getResults({
                flag,
                patient_code: patient.trim(),
                limit: 25,
            });
            setRows(data);
            setError("");
        } catch (err) {
            setError(err.message);
        }
    }, [flag, patient]);

    useEffect(() => {
        load();
    }, [load, version]);

    useEffect(() => {
        const timer = setInterval(load, 10000);
        return () => clearInterval(timer);
    }, [load]);

    return (
        <div>
            <div className="row between">
                <h2>Recent results</h2>
                <div className="filters">
                    <input
                        placeholder="Patient code"
                        value={patient}
                        onChange={(e) => setPatient(e.target.value)}
                    />
                    <select value={flag} onChange={(e) => setFlag(e.target.value)}>
                        {FLAGS.map((f) => (
                            <option key={f} value={f}>
                                {f || "All flags"}
                            </option>
                        ))}
                    </select>
                </div>
            </div>

            {error && <p className="error">{error}</p>}

            {rows.length === 0 ? (
                <p className="muted">No results match.</p>
            ) : (
                <table>
                    <thead>
                        <tr>
                            <th>Time</th>
                            <th>Patient</th>
                            <th>Test</th>
                            <th>Value</th>
                            <th>Flag</th>
                            <th>Notes</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows.map((r) => (
                            <tr key={r.id}>
                                <td>{clock(r.created_at)}</td>
                                <td>{r.patient_code}</td>
                                <td>{r.test_code}</td>
                                <td>
                                    {r.value} {r.unit}
                                </td>
                                <td>
                                    <span className={`flag ${r.flag.toLowerCase()}`}>{r.flag}</span>
                                </td>
                                <td className="notes">{r.issues.join("; ")}</td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            )}
        </div>
    );
}