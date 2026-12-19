from baysoz_ownercanon.rules import analyze_text
from baysoz_ownercanon.render import render_json, render_sarif, render_text
import json


def test_text_render_brand_and_status():
    result = analyze_text("* @baysoz/core\n")
    out = render_text(result)
    assert "baysoz-ownercanon report" in out
    assert "status: PASS" in out


def test_json_render_brand():
    result = analyze_text("docs/\n")
    data = json.loads(render_json(result))
    assert data["tool"]["vendor"] == "Baysöz Labs"
    assert data["tool"]["contact"] == "baysozlabs@proton.me"
    assert data["ok"] is False


def test_sarif_shape():
    result = analyze_text("docs/\n")
    sarif = json.loads(render_sarif(result, source_name="CODEOWNERS"))
    assert sarif["$schema"] == "https://json.schemastore.org/sarif-2.1.0.json"
    run = sarif["runs"][0]
    assert run["tool"]["driver"]["contact"]["email"] == "baysozlabs@proton.me"
    assert run["results"]
