const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";
const KEY = "labflow_token";

let unauthorized = () => { };

export function onUnauthorized(fn) {
    unauthorized = fn;
}

export function getToken() {
    return localStorage.getItem(KEY);
}

export function setToken(value) {
    if (value) localStorage.setItem(KEY, value);
    else localStorage.removeItem(KEY);
}

function describe(detail) {
    if (Array.isArray(detail)) {
        return detail
            .map((d) => `${d.loc.slice(1).join(".")}: ${d.msg}`)
            .join("; ");
    }
    return typeof detail === "string" ? detail : null;
}

async function request(path, options = {}) {
    const headers = { "Content-Type": "application/json" };
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;

    const res = await fetch(BASE + path, { ...options, headers });

    if (res.status === 401 && token) {
        setToken(null);
        unauthorized();
    }
    if (!res.ok) {
        let message = res.statusText;
        try {
            const body = await res.json();
            message = describe(body.detail) || message;
        } catch {
            message = `Request failed (${res.status})`;
        }
        throw new Error(message);
    }
    return res.json();
}

function qs(params = {}) {
    const clean = Object.entries(params).filter(([, v]) => v !== "" && v != null);
    return clean.length ? "?" + new URLSearchParams(clean).toString() : "";
}

export const api = {
    login: (username, password) =>
        request("/auth/login", { method: "POST", body: JSON.stringify({ username, password }) }),
    me: () => request("/auth/me"),
    getTests: () => request("/tests"),
    getResults: (params) => request("/lab-results" + qs(params)),
    createResult: (body) =>
        request("/lab-results", { method: "POST", body: JSON.stringify(body) }),
    getTokens: (params) => request("/queue/tokens" + qs(params)),
    issueToken: (counter) =>
        request("/queue/tokens", { method: "POST", body: JSON.stringify({ counter }) }),
    callToken: (id) => request(`/queue/tokens/${id}/call`, { method: "POST" }),
    completeToken: (id) => request(`/queue/tokens/${id}/complete`, { method: "POST" }),
    getQueueStats: () => request("/analytics/queue"),
    getEstimate: (counter) => request("/queue/estimate" + qs({ counter })),
};