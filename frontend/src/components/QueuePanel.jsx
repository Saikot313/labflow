import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import { minutes, waited } from "../format.js";

const COUNTERS = ["LAB-1", "LAB-2", "BLOOD-1"];

function estimateLine(estimate) {
    if (!estimate) return "";
    if (estimate.estimated_wait_seconds == null) {
        return "Not enough served tokens yet to estimate the wait.";
    }
    return `A token issued now should wait about ${minutes(estimate.estimated_wait_seconds)}.`;
}

export default function QueuePanel({ canOperate }) {
    const [counter, setCounter] = useState(COUNTERS[0]);
    const [tokens, setTokens] = useState([]);
    const [stats, setStats] = useState([]);
    const [estimate, setEstimate] = useState(null);
    const [error, setError] = useState("");
    const [busy, setBusy] = useState(false);

    const load = useCallback(async () => {
        try {
            const [waiting, called, all, est] = await Promise.all([
                api.getTokens({ counter, status: "WAITING", limit: 40 }),
                api.getTokens({ counter, status: "CALLED", limit: 40 }),
                api.getQueueStats(),
                api.getEstimate(counter),
            ]);
            const open = [...called, ...waiting].sort((a, b) => a.token_no - b.token_no);
            setTokens(open);
            setStats(all);
            setEstimate(est);
            setError("");
        } catch (err) {
            setError(err.message);
        }
    }, [counter]);

    useEffect(() => {
        load();
        const timer = setInterval(load, 5000);
        return () => clearInterval(timer);
    }, [load]);

    async function run(action) {
        setBusy(true);
        try {
            await action();
            await load();
        } catch (err) {
            setError(err.message);
        } finally {
            setBusy(false);
        }
    }

    const current = stats.find((s) => s.counter === counter);

    return (
        <div>
            <div className="row between">
                <h2>Queue</h2>
                <div className="tabs">
                    {COUNTERS.map((c) => (
                        <button
                            key={c}
                            className={c === counter ? "tab on" : "tab"}
                            onClick={() => setCounter(c)}
                        >
                            {c}
                        </button>
                    ))}
                </div>
            </div>

            <dl className="figures">
                <div>
                    <dt>Waiting</dt>
                    <dd>{current ? current.waiting : 0}</dd>
                </div>
                <div>
                    <dt>Served today</dt>
                    <dd>{current ? current.served_today : 0}</dd>
                </div>
                <div>
                    <dt>Avg wait</dt>
                    <dd>{minutes(current?.avg_wait_seconds)}</dd>
                </div>
                <div>
                    <dt>Avg service</dt>
                    <dd>{minutes(current?.avg_service_seconds)}</dd>
                </div>
            </dl>

            <p className="estimate">{estimateLine(estimate)}</p>

            {canOperate && (
                <button
                    className="primary"
                    disabled={busy}
                    onClick={() => run(() => api.issueToken(counter))}
                >
                    Issue token
                </button>
            )}

            {error && <p className="error">{error}</p>}

            {tokens.length === 0 ? (
                <p className="muted">Nobody in line at {counter}.</p>
            ) : (
                <table>
                    <thead>
                        <tr>
                            <th>No.</th>
                            <th>Status</th>
                            <th>Waiting</th>
                            <th></th>
                        </tr>
                    </thead>
                    <tbody>
                        {tokens.map((t) => (
                            <tr key={t.id}>
                                <td className="num">{t.token_no}</td>
                                <td>{t.status === "CALLED" ? "At counter" : "Waiting"}</td>
                                <td>{t.status === "WAITING" ? waited(t.created_at) : "-"}</td>
                                <td className="right">
                                    {canOperate &&
                                        (t.status === "WAITING" ? (
                                            <button disabled={busy} onClick={() => run(() => api.callToken(t.id))}>
                                                Call
                                            </button>
                                        ) : (
                                            <button disabled={busy} onClick={() => run(() => api.completeToken(t.id))}>
                                                Done
                                            </button>
                                        ))}
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            )}
        </div>
    );
}