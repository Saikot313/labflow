import { useState } from "react";
import { api } from "../api.js";

export default function Login({ onSignedIn }) {
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [busy, setBusy] = useState(false);

    async function submit(e) {
        e.preventDefault();
        setBusy(true);
        setError("");
        try {
            onSignedIn(await api.login(username.trim(), password));
        } catch (err) {
            setError(err.message);
            setBusy(false);
        }
    }

    return (
        <div className="login">
            <form className="card" onSubmit={submit}>
                <h1>LabFlow</h1>
                <p>Sign in to continue.</p>
                <label>
                    Username
                    <input value={username} onChange={(e) => setUsername(e.target.value)} required />
                </label>
                <label>
                    Password
                    <input
                        type="password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        required
                    />
                </label>
                <button className="primary" disabled={busy}>
                    {busy ? "Signing in..." : "Sign in"}
                </button>
                {error && <p className="error">{error}</p>}
            </form>
        </div>
    );
}