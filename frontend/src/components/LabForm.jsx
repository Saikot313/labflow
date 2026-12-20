import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";

const CODE = /^[A-Za-z0-9-]{3,32}$/;
const empty = { patient_code: "", test_code: "", value: "", unit: "" };

function judge(test, value, unit) {
    if (!test || value === "" || Number.isNaN(Number(value))) return null;
    const v = Number(value);
    if (unit.trim().toLowerCase() !== test.unit.toLowerCase()) {
        return { flag: "REVIEW", note: `Unit should be ${test.unit}` };
    }
    if (v <= test.critical_low || v >= test.critical_high) {
        return { flag: "CRITICAL", note: "Critical value: notify clinician immediately" };
    }
    if (v < test.low) return { flag: "LOW", note: `Below ${test.low} ${test.unit}` };
    if (v > test.high) return { flag: "HIGH", note: `Above ${test.high} ${test.unit}` };
    return { flag: "NORMAL", note: "Inside the reference range" };
}

function position(test, v) {
    if (v <= test.critical_low) return 5;
    if (v >= test.critical_high) return 95;
    if (v < test.low) {
        return 10 + ((v - test.critical_low) / (test.low - test.critical_low)) * 15;
    }
    if (v <= test.high) return 25 + ((v - test.low) / (test.high - test.low)) * 50;
    return 75 + ((v - test.high) / (test.critical_high - test.high)) * 15;
}

function deltaOf(previous, test, value) {
    if (!previous || previous.value === 0 || value === "") return null;
    const change = Math.round(((Number(value) - previous.value) / previous.value) * 1000) / 10;
    const limit = test ? test.delta_limit : null;
    return { change, over: limit != null && Math.abs(change) > limit };
}

function when(iso) {
    return new Date(iso).toLocaleString([], {
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
    });
}

export default function LabForm({ onCreated }) {
    const [tests, setTests] = useState([]);
    const [form, setForm] = useState(empty);
    const [previous, setPrevious] = useState(null);
    const [recent, setRecent] = useState([]);
    const [saved, setSaved] = useState(null);
    const [error, setError] = useState("");
    const [saving, setSaving] = useState(false);
    const [tick, setTick] = useState(0);
    const patientRef = useRef(null);
    const valueRef = useRef(null);

    useEffect(() => {
        api
            .getTests()
            .then((list) => {
                setTests(list);
                if (list.length) {
                    setForm((f) => ({ ...f, test_code: list[0].code, unit: list[0].unit }));
                }
            })
            .catch((err) => setError(err.message));
        patientRef.current?.focus();
    }, []);

    useEffect(() => {
        api
            .getResults({ limit: 50 })
            .then((rows) => {
                const seen = [];
                for (const r of rows) {
                    if (!seen.includes(r.patient_code)) seen.push(r.patient_code);
                }
                setRecent(seen.slice(0, 5));
            })
            .catch(() => { });
    }, [tick]);

    useEffect(() => {
        if (!CODE.test(form.patient_code) || !form.test_code) {
            setPrevious(null);
            return;
        }
        let alive = true;
        const timer = setTimeout(() => {
            api
                .getResults({ patient_code: form.patient_code, limit: 30 })
                .then((rows) => {
                    if (!alive) return;
                    const match = rows.find((r) => r.test_code === form.test_code && r.flag !== "REVIEW");
                    setPrevious(match || null);
                })
                .catch(() => alive && setPrevious(null));
        }, 350);
        return () => {
            alive = false;
            clearTimeout(timer);
        };
    }, [form.patient_code, form.test_code, tick]);

    const test = tests.find((t) => t.code === form.test_code);
    const base = judge(test, form.value, form.unit);
    const delta = base && base.flag !== "REVIEW" ? deltaOf(previous, test, form.value) : null;

    let verdict = base;
    if (base && base.flag === "NORMAL" && delta && delta.over) {
        verdict = {
            flag: "REVIEW",
            note: `Sudden ${delta.change > 0 ? "rise" : "drop"} of ${Math.abs(delta.change)}% since the previous result`,
        };
    }

    const unitOff = test && form.unit.trim().toLowerCase() !== test.unit.toLowerCase();
    const patientBad = form.patient_code !== "" && !CODE.test(form.patient_code);
    const ready =
        CODE.test(form.patient_code) &&
        base !== null &&
        form.unit.trim() !== "" &&
        Number(form.value) >= 0;

    function pickTest(code) {
        const t = tests.find((x) => x.code === code);
        setForm((f) => ({ ...f, test_code: code, unit: t ? t.unit : f.unit }));
        valueRef.current?.focus();
    }

    const change = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));

    async function submit(e) {
        e.preventDefault();
        if (!ready) return;
        setSaving(true);
        setError("");
        try {
            const result = await api.createResult({ ...form, value: Number(form.value) });
            setSaved(result);
            setForm((f) => ({ ...f, value: "" }));
            setTick((t) => t + 1);
            onCreated(result);
            valueRef.current?.focus();
        } catch (err) {
            setSaved(null);
            setError(err.message);
        } finally {
            setSaving(false);
        }
    }

    return (
        <div>
            <h2>Enter a result</h2>

            <form onSubmit={submit}>
                <label>
                    Patient code
                    <input
                        ref={patientRef}
                        value={form.patient_code}
                        onChange={change("patient_code")}
                        placeholder="PT-1001"
                        maxLength={32}
                        autoComplete="off"
                        required
                    />
                </label>

                {patientBad && (
                    <p className="hint bad">Letters, digits and dashes only, 3 to 32 characters.</p>
                )}

                {recent.length > 0 && (
                    <div className="chips">
                        {recent.map((p) => (
                            <button
                                type="button"
                                key={p}
                                className={p === form.patient_code ? "chip on" : "chip"}
                                onClick={() => setForm((f) => ({ ...f, patient_code: p }))}
                            >
                                {p}
                            </button>
                        ))}
                    </div>
                )}

                <label>
                    Test
                    <select value={form.test_code} onChange={(e) => pickTest(e.target.value)}>
                        {tests.map((t) => (
                            <option key={t.code} value={t.code}>
                                {t.name} ({t.code})
                            </option>
                        ))}
                    </select>
                </label>

                <div className="pair">
                    <label>
                        Value
                        <input
                            ref={valueRef}
                            type="number"
                            step="any"
                            min="0"
                            value={form.value}
                            onChange={change("value")}
                            required
                        />
                    </label>
                    <label>
                        Unit
                        <input value={form.unit} onChange={change("unit")} required />
                    </label>
                </div>

                {unitOff && (
                    <p className="hint bad">
                        Expected {test.unit}.
                        <button
                            type="button"
                            className="link"
                            onClick={() => setForm((f) => ({ ...f, unit: test.unit }))}
                        >
                            Use {test.unit}
                        </button>
                    </p>
                )}

                {test && (
                    <div className="gauge">
                        <div className="zones">
                            <span className="z crit" style={{ width: "10%" }} />
                            <span className="z lowz" style={{ width: "15%" }} />
                            <span className="z okz" style={{ width: "50%" }} />
                            <span className="z highz" style={{ width: "15%" }} />
                            <span className="z crit" style={{ width: "10%" }} />
                            {previous && (
                                <i
                                    className="pin before"
                                    title="Previous result"
                                    style={{ left: `${position(test, previous.value)}%` }}
                                />
                            )}
                            {base && (
                                <i
                                    className="pin now"
                                    style={{ left: `${position(test, Number(form.value))}%` }}
                                />
                            )}
                        </div>
                        <div className="ticks">
                            <span style={{ left: "10%" }}>{test.critical_low}</span>
                            <span style={{ left: "25%" }}>{test.low}</span>
                            <span style={{ left: "75%" }}>{test.high}</span>
                            <span style={{ left: "90%" }}>{test.critical_high}</span>
                        </div>
                    </div>
                )}

                {previous && (
                    <p className={delta && delta.over ? "prev over" : "prev"}>
                        Previous {previous.value} {previous.unit}, {when(previous.created_at)}
                        {delta && `. Change ${delta.change > 0 ? "+" : ""}${delta.change}%`}
                    </p>
                )}

                <div className="verdict" data-flag={verdict ? verdict.flag : "NONE"}>
                    <strong>{verdict ? verdict.flag : "Waiting for a value"}</strong>
                    <span>{verdict ? verdict.note : "Enter a value to see how it will be flagged."}</span>
                </div>

                <button className="primary" disabled={!ready || saving}>
                    {saving ? "Saving..." : verdict ? `Save as ${verdict.flag}` : "Save result"}
                </button>
            </form>

            {error && <p className="error">{error}</p>}

            {saved && (
                <div className="outcome">
                    <strong>
                        Saved {saved.test_code} for {saved.patient_code}: {saved.flag}
                    </strong>
                    {saved.issues.map((i) => (
                        <span key={i}>{i}</span>
                    ))}
                </div>
            )}
        </div>
    );
}