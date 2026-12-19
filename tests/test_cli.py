import json
import subprocess
import sys
from pathlib import Path


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        [sys.executable, "-m", "baysoz_ownercanon", *args],
        cwd=str(cwd) if cwd else None,
        text=True,
        capture_output=True,
        check=False,
    )


def test_version_contains_brand():
    r = run_cli("--version")
    assert r.returncode == 0
    assert "Baysöz Labs" in r.stdout
    assert "baysozlabs@proton.me" in r.stdout
    assert "0.1.0" in r.stdout


def test_help_contains_brand():
    r = run_cli("--help")
    assert r.returncode == 0
    assert "Baysöz Labs" in r.stdout
    assert "baysozlabs@proton.me" in r.stdout


def test_scan_text_clean(tmp_path):
    (tmp_path / "a.txt").write_text("x\n", encoding="utf-8")
    co = tmp_path / "CODEOWNERS"
    co.write_text("* @baysoz/core\n", encoding="utf-8")
    r = run_cli("scan", str(co), "--root", str(tmp_path))
    assert r.returncode == 0
    assert "status: PASS_WITH_NOTES" in r.stdout
    assert "OC140" in r.stdout


def test_scan_json_output(tmp_path):
    (tmp_path / "a.txt").write_text("x\n", encoding="utf-8")
    co = tmp_path / "CODEOWNERS"
    co.write_text("* @baysoz/core\n", encoding="utf-8")
    r = run_cli("scan", str(co), "--root", str(tmp_path), "--format", "json")
    assert r.returncode == 0
    data = json.loads(r.stdout)
    assert data["tool"]["vendor"] == "Baysöz Labs"
    assert data["tool"]["contact"] == "baysozlabs@proton.me"
    assert data["ok"] is True


def test_scan_sarif_output(tmp_path):
    co = tmp_path / "CODEOWNERS"
    co.write_text("src/ bad-owner\n", encoding="utf-8")
    r = run_cli("scan", str(co), "--format", "sarif")
    assert r.returncode == 1
    data = json.loads(r.stdout)
    assert data["version"] == "2.1.0"
    run = data["runs"][0]
    assert run["tool"]["driver"]["name"] == "baysoz-ownercanon"
    assert run["tool"]["driver"]["organization"] == "Baysöz Labs"
    assert run["results"][0]["ruleId"] == "OC100"


def test_scan_fail_on_warning(tmp_path):
    co = tmp_path / "CODEOWNERS"
    co.write_text("*.py @a\n*.py @b\n", encoding="utf-8")
    r = run_cli("scan", str(co), "--fail-on", "warning")
    assert r.returncode == 1
    r2 = run_cli("scan", str(co), "--fail-on", "error")
    assert r2.returncode == 0


def test_missing_file():
    r = run_cli("scan", "nope.CODEOWNERS")
    assert r.returncode == 2
    assert "not found" in r.stderr
