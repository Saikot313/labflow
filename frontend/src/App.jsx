import { useEffect, useState } from "react";
import { api, getToken, onUnauthorized, setToken } from "./api.js";
import Login from "./components/Login.jsx";
import Overview from "./components/Overview.jsx";
import QueuePanel from "./components/QueuePanel.jsx";
import LabForm from "./components/LabForm.jsx";
import ResultsTable from "./components/ResultsTable.jsx";

const VIEWS = [
    { id: "overview", label: "Overview" },
    { id: "queue", label: "Queue" },
    { id: "results", label: "Results" },
];

function initialTheme() {
    const saved = localStorage.getItem("labflow_theme");
    if (saved) return saved;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export default function App() {
    const [user, setUser] = useState(null);
    const [checking, setChecking] = useState(Boolean(getToken()));
    const [view, setView] = useState("overview");
    const [version, setVersion] = useState(0);
    const [drawer, setDrawer] = useState(false);
    const [toast, setToast] = useState("");
    const [theme, setTheme] = useState(initialTheme);

    useEffect(() => {
        document.documentElement.dataset.theme = theme;
        localStorage.setItem("labflow_theme", theme);
    }, [theme]);

    useEffect(() => {
        onUnauthorized(() => setUser(null));
        if (!getToken()) return;
        api
            .me()
            .then(setUser)
            .catch(() => setToken(null))
            .finally(() => setChecking(false));
    }, []);

    useEffect(() => {
        if (!toast) return;
        const timer = setTimeout(() => setToast(""), 3200);
        return () => clearTimeout(timer);
    }, [toast]);

    useEffect(() => {
        if (!drawer) return;
        const onKey = (e) => e.key === "Escape" && setDrawer(false);
        window.addEventListener("keydown", onKey);
        return () => window.removeEventListener("keydown", onKey);
    }, [drawer]);

    function signedIn(data) {
        setToken(data.access_token);
        setUser(data.user);
    }

    function signOut() {
        setToken(null);
        setUser(null);
        setView("overview");
        setDrawer(false);
    }

    function created(result) {
        setVersion((v) => v + 1);
        setToast(`${result.test_code} for ${result.patient_code}: ${result.flag}`);
    }

    if (checking) return null;
    if (!user) return <Login onSignedIn={signedIn} />;

    const canWrite = user.role === "technician" || user.role === "admin";
    const current = VIEWS.find((v) => v.id === view);
    const today = new Date().toLocaleDateString([], {
        weekday: "long",
        day: "numeric",
        month: "long",
    });

    return (
        <div className="shell">
            <aside className="rail">
                <div className="brand">
                    <span className="mark" />
                    LabFlow
                </div>

                <nav>
                    {VIEWS.map((v) => (
                        <button
                            key={v.id}
                            className={v.id === view ? "nav on" : "nav"}
                            onClick={() => setView(v.id)}
                        >
                            {v.label}
                        </button>
                    ))}
                </nav>

                {canWrite && (
                    <button className="primary wide" onClick={() => setDrawer(true)}>
                        New result
                    </button>
                )}

                <div className="rail-foot">
                    <button className="ghost" onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>
                        {theme === "dark" ? "Light mode" : "Dark mode"}
                    </button>
                    <div className="who">
                        <strong>{user.username}</strong>
                        <span>{user.role}</span>
                    </div>
                    <button className="signout" onClick={signOut}>
                        Sign out
                    </button>
                </div>
            </aside>

            <main className="stage">
                <header className="stage-head">
                    <div>
                        <h1>{current.label}</h1>
                        <p className="date">{today}</p>
                    </div>
                    <span className="live">
                        <i />
                        Live
                    </span>
                </header>

                {view === "overview" && <Overview version={version} />}
                {view === "queue" && (
                    <section className="panel">
                        <QueuePanel canOperate={canWrite} />
                    </section>
                )}
                {view === "results" && (
                    <section className="panel">
                        <ResultsTable version={version} />
                    </section>
                )}
            </main>

            {drawer && (
                <div className="scrim" onClick={() => setDrawer(false)}>
                    <div
                        className="modal"
                        role="dialog"
                        aria-modal="true"
                        onClick={(e) => e.stopPropagation()}
                    >
                        <button className="close" onClick={() => setDrawer(false)}>
                            Close
                        </button>
                        <LabForm onCreated={created} />
                    </div>
                </div>
            )}

            {toast && <div className="toast">{toast}</div>}
        </div>
    );
}