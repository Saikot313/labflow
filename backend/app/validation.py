REFERENCE = {
    "HGB": ("Hemoglobin", "g/dL", 12.0, 17.5, 7.0, 20.0),
    "WBC": ("White Blood Cells", "10^3/uL", 4.0, 11.0, 2.0, 30.0),
    "PLT": ("Platelets", "10^3/uL", 150.0, 450.0, 50.0, 1000.0),
    "GLU": ("Fasting Glucose", "mg/dL", 70.0, 100.0, 40.0, 400.0),
    "CREA": ("Creatinine", "mg/dL", 0.6, 1.3, 0.2, 10.0),
}


def evaluate(test_code: str, value: float, unit: str) -> tuple[str, list[str]]:
    issues: list[str] = []
    ref = REFERENCE.get(test_code)

    if ref is None:
        return "REVIEW", [f"Unknown test code: {test_code}"]

    _, exp_unit, low, high, crit_low, crit_high = ref

    if unit.lower() != exp_unit.lower():
        return "REVIEW", [f"Unit mismatch: expected {exp_unit}, got {unit}"]

    if value <= crit_low or value >= crit_high:
        issues.append("Critical value: notify clinician immediately")
        return "CRITICAL", issues
    if value < low:
        issues.append(f"Below reference range ({low}-{high} {exp_unit})")
        return "LOW", issues
    if value > high:
        issues.append(f"Above reference range ({low}-{high} {exp_unit})")
        return "HIGH", issues
    return "NORMAL", issues

DELTA_LIMITS = {
    "HGB": 20.0,
    "WBC": 50.0,
    "PLT": 40.0,
    "GLU": 40.0,
    "CREA": 50.0,
}


def delta_check(test_code: str, previous: float, current: float) -> tuple[float | None, str | None]:
    limit = DELTA_LIMITS.get(test_code)
    if limit is None or previous == 0:
        return None, None

    change = round((current - previous) / previous * 100, 1)
    if abs(change) > limit:
        direction = "rise" if change > 0 else "drop"
        return change, f"Sudden {direction} of {abs(change)}% since the previous result"
    return change, None