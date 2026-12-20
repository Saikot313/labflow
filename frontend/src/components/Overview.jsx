import { useEffect, useState } from "react";
import { api } from "../api.js";
import { clock, minutes } from "../format.js";

const FLAGS = ["NORMAL", "LOW", "HIGH", "REVIEW", "CRITICAL"];

export default function Overview({ version }) {
    const [results, setResults] = useState([]);
    const [stats, setStats] = useState([]);
    const [error, setError] = useState("");

    useEffect(() => {
        let alive = true;

        async function load() {
            try {
                const [r, s] = await Promise.all([
                    api.getResults({ limit: 200 }),
                    api.getQueueStats(),
                ]);
                if (alive) {
                    setResults(r);
                    setStats(s);
                    setError("");
                }
            } catch (err) {
                if (alive) setError(err.message);
            }
        }

        load();
        const timer = setInterval(load, 8000);
        return () => {
            alive = false;
            clearInterval(timer);
        };
    }, [version]);

    const counts = Object.fromEntries(
        FLAGS.map((f) => [f, results.filter((r) => r.flag === f).length])
    );
    const total = results.length;
    const attention = results.filter((r) => r.flag !== "NORMAL").slice(0, 6);
    const inLine = stats.reduce((n, s) => n + s.waiting, 0);
    const served = stats.reduce((n, s) => n + s.served_today, 0);
    const waits = stats.map((s) => s.avg_wait_seconds).filter((v) => v != null);
    const avgWait = waits.length ? waits.reduce((a, b) => a + b, 0) / waits.length : null;
    const busiest = Math.max(1, ...stats.map((s) => s.waiting));

    return (
        <div className="overview">
            {error && <p className="error">{error}</p>}

            <div className="tiles">
                <div className="tile">
                    <span>In line now</span>
                    <strong>{inLine}</strong>
                </div>
                <div className="tile">
                    <span>Served today</span>
                    <strong>{served}</strong>
                </div>
                <div className="tile">
                    <span>Average wait</span>
                    <strong>{minutes(avgWait)}</strong>
                </div>
                <div className={counts.CRITICAL ? "tile alert" : "tile"}>
                    <span>Critical results</span>
                    <strong>{counts.CRITICAL}</strong>
                </div>
            </div>

            <div className="split">
                <section className="panel">
                    <h3>Result flags</h3>
                    {total === 0 ? (
                        <p className="muted">No results yet.</p>
                    ) : (
                        <>
                            <div className="stack">
                                {FLAGS.map(
                                    (f) =>
                                        counts[f] > 0 && (
                                            <span
                                                key={f}
                                                className={`seg-${f.toLowerCase()}`}
                                                style={{ width: `${(counts[f] / total) * 100}%` }}
                                                title={`${f}: ${counts[f]}`}
                                            />
                                        )
                                )}
                            </div>
                            <ul className="legend">
                                {FLAGS.map((f) => (
                                    <li key={f}>
                                        <i className={`dot seg-${f.toLowerCase()}`} />
                                        {f.toLowerCase()} <b>{counts[f]}</b>
                                    </li>
                                ))}
                            </ul>
                            <p className="muted small">Latest {total} results.</p>
                        </>
                    )}
                </section>

                <section className="panel">
                    <h3>Counters</h3>
                    {stats.length === 0 ? (
                        <p className="muted">No tokens issued yet.</p>
                    ) : (
                        <ul className="bars">
                            {stats.map((s) => (
                                <li key={s.counter}>
                                    <span>{s.counter}</span>
                                    <div className="track">
                                        <i style={{ width: `${(s.waiting / busiest) * 100}%` }} />
                                    </div>
                                    <em>
                                        {s.waiting} waiting, {s.served_today} served
                                    </em>
                                </li>
                            ))}
                        </ul>
                    )}
                </section>
            </div>

            <section className="panel">
                <h3>Needs attention</h3>
                {attention.length === 0 ? (
                    <p className="muted">Nothing flagged.</p>
                ) : (
                    <ul className="alerts">
                        {attention.map((r) => (
                            <li key={r.id}>
                                <time>{clock(r.created_at)}</time>
                                <span>
                                    {r.patient_code}, {r.test_code} {r.value} {r.unit}
                                </span>
                                <span className={`flag ${r.flag.toLowerCase()}`}>{r.flag}</span>
                                <em>{r.issues[0] || ""}</em>
                            </li>
                        ))}
                    </ul>
                )}
            </section>
        </div>
    );
}