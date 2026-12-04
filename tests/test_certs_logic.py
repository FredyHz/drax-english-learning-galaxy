"""Pruebas de la lógica de constancias (no necesitan FastAPI)."""
import pytest
from api.certs_logic import CODE_RE, clean_name, generate_code


def test_codes_have_expected_format_and_are_unique():
    codes = {generate_code() for _ in range(500)}
    assert len(codes) == 500 and all(CODE_RE.match(c) for c in codes)


def test_codes_never_use_confusing_characters():
    assert not any(ch in generate_code() for _ in range(200) for ch in "IO01")


@pytest.mark.parametrize("raw,expected", [
    ("  Fredy   Fabricio  Hernández Martínez ", "Fredy Fabricio Hernández Martínez"),
    ("D'Artagnan López", "D'Artagnan López"), ("Ana\n\tBot", "Ana Bot"), ("Ana-María N.", "Ana-María N."), ("Zoe", "Zoe")])
def test_valid_names_are_normalized(raw, expected):
    assert clean_name(raw) == expected


@pytest.mark.parametrize("raw", ["", "ab", "<script>alert(1)</script>", "Juan123", "x" * 90, "  ;  "])
def test_invalid_names_are_rejected(raw):
    with pytest.raises(ValueError):
        clean_name(raw)
