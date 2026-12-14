"""Fields with a fixed format show an example before anything is typed (ear tag, mobile numbers, IDs)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
META = ROOT / "livestock-extension" / "src" / "openg2p_registry_livestock_extension" / "meta_data"
SQL = (META / "zz-oan" / "97y_format_placeholders.sql").read_text(encoding="utf-8")
RULES = ROOT / "livestock-extension" / "src" / "openg2p_registry_livestock_extension" / "register_domain" / "services"


def _hint(field: str) -> str:
    for listed, single, hint in re.findall(r"WHEN field (?:IN \(([^)]*)\)|= '([a-z_]+)')\s+THEN '([^']+)'", SQL):
        if f"'{field}'" in (listed or f"'{single}'"):
            return hint
    raise AssertionError(field)


def test_every_format_checked_field_has_an_example():
    for field in ("ear_tag_id", "new_ear_tag_id", "mobile_number", "surveyor_mobile_number",
                  "supervisor_mobile_number", "farmer_id", "fayda_fan_id", "fayda_fin"):
        assert _hint(field)


def test_the_examples_pass_the_checks_they_describe():
    rules = __import__("importlib").util.spec_from_file_location("rules", RULES / "identifier_rules.py")
    module = __import__("importlib").util.module_from_spec(rules)
    rules.loader.exec_module(module)
    assert module.EAR_TAG_PATTERN.match(_hint("ear_tag_id").removeprefix("e.g. "))
    for number in _hint("surveyor_mobile_number").removeprefix("e.g. ").split(" or "):
        assert module.is_mobile_number(number), number
    assert re.fullmatch(r"[0-9](?:\s*[0-9]){15}", _hint("fayda_fan_id").removeprefix("e.g. "))
    assert re.fullmatch(r"[0-9]{12}", _hint("fayda_fin").removeprefix("e.g. "))


def test_only_empty_placeholders_of_editable_widgets_are_filled():
    sql = " ".join(SQL.split())
    assert "COALESCE(node->>'widget-readonly', 'false') <> 'true'" in sql
    assert "NULLIF(btrim(COALESCE(node->>'widget-data-placeholder', '')), '') IS NULL" in sql
    assert "jsonb_build_object('widget-data-placeholder', hint)" in sql
