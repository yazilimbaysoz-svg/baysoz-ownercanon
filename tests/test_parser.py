"""Tests for baysoz-ownercanon by Baysöz Labs (baysozlabs@proton.me)."""

from baysoz_ownercanon.parser import parse_codeowners


def test_parse_basic():
    text = """# comment
* @baysoz/core
src/ @baysoz/platform @baysoz/sec
"""
    entries, errors = parse_codeowners(text)
    assert errors == []
    assert len(entries) == 2
    assert entries[0].pattern == "*"
    assert entries[0].owners == ("@baysoz/core",)
    assert entries[1].pattern == "src/"
    assert entries[1].owners == ("@baysoz/platform", "@baysoz/sec")
    assert entries[1].line == 3


def test_parse_negation_and_empty():
    text = "docs/\n!docs/generated/\n"
    entries, errors = parse_codeowners(text)
    assert len(entries) == 2
    assert entries[0].owners == ()
    assert entries[1].negated is True
    assert entries[1].owners == ()


def test_parse_inline_comment_stripped():
    text = "*.py @alice # python owners\n"
    entries, _ = parse_codeowners(text)
    assert entries[0].owners == ("@alice",)


def test_parse_email_owner():
    text = "security/* baysozlabs@proton.me\n"
    entries, _ = parse_codeowners(text)
    assert entries[0].owners == ("baysozlabs@proton.me",)
