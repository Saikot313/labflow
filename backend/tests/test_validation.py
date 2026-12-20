import pytest

from app.validation import evaluate


@pytest.mark.parametrize(
    "code, value, unit, expected",
    [
        ("HGB", 14.0, "g/dL", "NORMAL"),
        ("HGB", 10.0, "g/dL", "LOW"),
        ("HGB", 18.5, "g/dL", "HIGH"),
        ("HGB", 6.5, "g/dL", "CRITICAL"),
        ("HGB", 21.0, "g/dL", "CRITICAL"),
        ("GLU", 110, "mmol/L", "REVIEW"),
        ("XYZ", 1, "mg/dL", "REVIEW"),
    ],
)
def test_flags(code, value, unit, expected):
    flag, _ = evaluate(code, value, unit)
    assert flag == expected


def test_unit_check_ignores_case():
    flag, issues = evaluate("HGB", 14, "G/DL")
    assert flag == "NORMAL"
    assert issues == []


def test_out_of_range_value_explains_why():
    flag, issues = evaluate("PLT", 100, "10^3/uL")
    assert flag == "LOW"
    assert len(issues) == 1
    assert "150.0" in issues[0]