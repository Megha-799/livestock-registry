"""G2R-843: a weight below 1 kg showed as 0.

The staff UI number widget shows a value with `decimalPlaces` digits after the point, 0 when the format
does not say, and saves it rounded to `decimalPlaces` (2 when not said). So every decimal number field
names its places; the weights keep grams (3 places).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
META = ROOT / "livestock-extension" / "src" / "openg2p_registry_livestock_extension" / "meta_data"
FILES = sorted(META.rglob("*.sql"))
DECIMAL = re.compile(r'"widget-data-path": "([a-z_.]+)", "widget-data-format": (\{[^}]*"numericType": "decimal"[^}]*\})')


def _decimal_widgets():
    return [(path.name, field, fmt) for path in FILES
            for field, fmt in DECIMAL.findall(path.read_text(encoding="utf-8"))]


def test_every_decimal_number_field_names_its_decimal_places():
    widgets = _decimal_widgets()
    assert widgets
    for name, field, fmt in widgets:
        assert '"decimalPlaces"' in fmt, (name, field)


def test_weights_keep_grams_in_the_seed_and_the_patches():
    seen = {}
    for name, field, fmt in _decimal_widgets():
        if field in ("weight", "offspring_weight"):
            assert '"decimalPlaces": 3' in fmt, (name, field)
            seen.setdefault(field, set()).add(name)
    assert seen["weight"] >= {"g2p_register_sections.sql", "patch_ls_animal_details_sync_ui_schema.sql"}
    assert seen["offspring_weight"] >= {"g2p_register_sections.sql", "patch_ls_vital_event_details_sync_ui_schema.sql"}
