from backend.app.normalizers.barcode import validate_barcode
from backend.app.normalizers.text import build_aliases, normalize_text



def test_normalize_text_removes_accents_and_plural():
    assert normalize_text('Macas Vermelhas') == 'maca vermelha'



def test_build_aliases_expands_brazilian_regional_terms():
    aliases = build_aliases('Mandioca')
    normalized = {normalize_text(alias) for alias in aliases}
    assert 'aipim' in normalized
    assert 'macaxeira' in normalized



def test_validate_barcode_accepts_valid_ean13():
    barcode, barcode_type = validate_barcode('3017620422003')
    assert barcode == '3017620422003'
    assert barcode_type.value == 'EAN13'
