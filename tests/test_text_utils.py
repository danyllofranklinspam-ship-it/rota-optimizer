from app.services.text_utils import extract_postal_code, normalize_address_text, normalized_key, classify_address_type


def test_extract_postal_code():
    assert extract_postal_code("1950269") == "1950-269"
    assert extract_postal_code("1950-269") == "1950-269"


def test_normalize_address_text_common_fix():
    address, changed, notes = normalize_address_text("R. Vale de Clma Formoso 237A 1950-269")
    assert changed is True
    assert "Vale Formoso" in address
    assert notes


def test_normalized_key_removes_accents():
    assert normalized_key("1950-269", "Rua Capitão Leitão 60B") == normalized_key("1950269", "rua capitao leitao 60b")


def test_commercial_keywords():
    assert classify_address_type("Farmácia Central", "Rua X 10") == "comercial"
    assert classify_address_type("João Silva", "Rua X 10") == "residência"
