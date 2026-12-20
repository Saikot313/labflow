export function minutes(seconds) {
    if (seconds == null) return "-";
    return (seconds / 60).toFixed(1) + " min";
}

export function waited(iso) {
    const secs = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
    if (secs < 60) return `${Math.floor(secs)}s`;
    return `${Math.floor(secs / 60)}m`;
}

export function clock(iso) {
    return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}