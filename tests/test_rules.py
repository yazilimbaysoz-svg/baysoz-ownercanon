"""Tests for baysoz-ownercanon by Baysöz Labs (baysozlabs@proton.me)."""

from baysoz_ownercanon.rules import analyze_text, resolve_owner


def test_detects_invalid_owner():
    result = analyze_text("* @ok-owner not-an-owner\n")
    ids = [f.rule_id for f in result.findings]
    assert "OC100" in ids
    assert result.ok is False


def test_detects_missing_owner():
    result = analyze_text("docs/\n")
    ids = [f.rule_id for f in result.findings]
    assert "OC110" in ids


def test_duplicate_pattern_warning():
    result = analyze_text("*.py @a\n*.py @b\n")
    oc130 = [f for f in result.findings if f.rule_id == "OC130"]
    assert len(oc130) == 1
    assert oc130[0].line == 2


def test_shadowed_by_later_catchall():
    text = "src/ @team\n* @everyone\n"
    result = analyze_text(text)
    oc200 = [f for f in result.findings if f.rule_id == "OC200"]
    assert len(oc200) == 1
    assert oc200[0].pattern == "src/"


def test_no_shadow_when_catchall_first():
    text = "* @everyone\nsrc/ @team\n"
    result = analyze_text(text)
    assert not any(f.rule_id == "OC200" for f in result.findings)


def test_resolve_owner_last_match_wins():
    text = "* @everyone\nsrc/ @team\n"
    result = analyze_text(text)
    owner = resolve_owner(result.entries, "src/app.py")
    assert owner is not None
    assert owner.owners == ("@team",)
    root_owner = resolve_owner(result.entries, "README.md")
    assert root_owner is not None
    assert root_owner.owners == ("@everyone",)


def test_negation_clears_owner():
    text = "* @everyone\ndocs/generated/ @docs\n!docs/generated/\n"
    result = analyze_text(text)
    owner = resolve_owner(result.entries, "docs/generated/out.txt")
    assert owner is None


def test_coverage_unowned_and_unused_pattern(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("print('hi')\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("x\n", encoding="utf-8")
    text = "src/ @team\nlib/ @lib\n"
    result = analyze_text(text, repo_root=tmp_path)
    ids = [f.rule_id for f in result.findings]
    assert "OC300" in ids  # README.md unowned
    assert "OC310" in ids  # lib/ unused
    unowned = [f.evidence["path"] for f in result.findings if f.rule_id == "OC300"]
    assert "README.md" in unowned


def test_clean_repo_passes(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("x\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("x\n", encoding="utf-8")
    text = "* @baysoz/core\n"
    result = analyze_text(text, repo_root=tmp_path)
    assert result.ok is True
    assert not any(f.rule_id in ("OC300", "OC310", "OC100", "OC110") for f in result.findings)
