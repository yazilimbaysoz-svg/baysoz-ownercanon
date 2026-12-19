"""Tests for baysoz-ownercanon by Baysöz Labs (baysozlabs@proton.me)."""

from baysoz_ownercanon.match import matches


def test_star_matches_basename_anywhere():
    assert matches("*.py", "src/main.py")
    assert matches("*.py", "main.py")
    assert not matches("*.py", "main.ts")


def test_root_anchored():
    assert matches("/docs/", "docs/readme.md")
    assert not matches("/docs/", "pkg/docs/readme.md")


def test_directory_rule_matches_descendants():
    assert matches("src/", "src/a/b.py")
    assert matches("src/", "src/b.py")
    assert matches("src/", "src")


def test_double_star():
    assert matches("**/tests/*.py", "tests/test_a.py")
    assert matches("**/tests/*.py", "pkg/tests/test_a.py")
    assert not matches("**/tests/*.py", "pkg/test_a.py")


def test_unanchored_with_slash_is_anchored():
    # contains slash => anchored
    assert matches("docs/runbook.md", "docs/runbook.md")
    assert not matches("docs/runbook.md", "x/docs/runbook.md")


def test_negation_pattern_flag_not_matching_as_owner_logic():
    # matches() sees the raw pattern; negation handled by caller but we strip in split
    assert matches("!docs/generated/", "docs/generated/file.txt")
