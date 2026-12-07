"""Turning a saved Claude Docs read result into text."""

import importlib.util
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit

ROOT = Path(__file__).parents[5]
SCRIPT = ROOT / ".claude/skills/domain-notes/scripts/doc_to_text.py"

XML = (
    "<doc node='n' rev='3'>"
    "<paragraph id='a.0' heading='1'><text id='.1'>Domain 9: Testing</text></paragraph>"
    "<paragraph id='.2'><date id='.3' value='2026-12-05'/><text id='.4'> · </text>"
    "<mention id='.5' user='u_1' name='A Writer' self='true'/></paragraph>"
    "<paragraph id='.6' heading='2'><text id='.7'>At a glance</text></paragraph>"
    "<paragraph id='.8'><text id='.9'>Mocks &amp; fakes</text></paragraph>"
    "<table id='.10'><row id='.11'><cell id='.12'><paragraph id='.13'>"
    "<text id='.14'>Pattern</text></paragraph></cell><cell id='.15'>"
    "<paragraph id='.16'><text id='.17'>Use</text></paragraph></cell></row></table>"
    "</doc>"
)


@pytest.fixture
def module(monkeypatch):
    monkeypatch.setattr("sys.dont_write_bytecode", True)
    spec = importlib.util.spec_from_file_location("doc_to_text", SCRIPT)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def test_headings_become_markdown_headings(module):
    text = module.xml_to_text(XML)

    assert text.startswith("# Domain 9: Testing\n")
    assert "\n## At a glance\n" in text


def test_chips_and_entities_become_plain_text(module):
    text = module.xml_to_text(XML)

    assert "2026-12-05 · @A Writer" in text
    assert "Mocks & fakes" in text


def test_table_cells_are_separated(module):
    text = module.xml_to_text(XML)

    assert " | \nPattern | \nUse" in text


def test_reads_the_json_envelope_with_text_after_it(module):
    raw = json.dumps({"verdict": "allow", "data": {"xml": XML, "complete": True}})

    xml, complete = module.extract_xml(raw + "\n\nA note the connector appends.")

    assert xml == XML
    assert complete is True


def test_reports_a_partial_read(module):
    raw = json.dumps({"data": {"xml": XML, "complete": False}})

    _, complete = module.extract_xml(raw)

    assert complete is False


def test_reads_a_list_of_content_blocks(module):
    inner = json.dumps({"data": {"xml": XML}})

    xml, _ = module.extract_xml(json.dumps([{"type": "text", "text": inner}]))

    assert xml == XML


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param('{"verdict": "deny", "data": {}}', id="no-xml"),
        pytest.param("Error: not found", id="not-json"),
    ],
)
def test_rejects_a_result_without_a_document(module, raw):
    with pytest.raises(ValueError, match="read result"):
        module.extract_xml(raw)


def test_main_writes_the_text_file(module, tmp_path, capsys):
    saved = tmp_path / "read.txt"
    saved.write_text(json.dumps({"data": {"xml": XML, "complete": False}}))
    out = tmp_path / "doc.txt"

    status = module.main(["doc_to_text.py", str(saved), str(out)])

    assert status == 0
    assert out.read_text().startswith("# Domain 9: Testing")
    assert "partial" in capsys.readouterr().out
