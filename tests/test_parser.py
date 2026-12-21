import json
import pytest
from biogat.data.validate import parse_skeleton_file
from scripts import run_validation


def sample():
    return "1 1 " + "0 " * 8 + "25 " + "0.1 " * (25 * 8)


def test_parser_valid(tmp_path):
    file = tmp_path / "motion.skeleton"
    file.write_text(sample())
    assert parse_skeleton_file(file, "kimore").shape == (1, 25, 8)
    file.write_text("1 1 " + "0 " * 10 + "22 " + "0 " * (22 * 9))
    assert parse_skeleton_file(file, "ui-prmd").shape == (1, 22, 9)


@pytest.mark.parametrize("data", ["", "0", "1 2", sample()[:-5], sample()+"42", sample().replace("25 ", "24 ")])
def test_parser_rejects_malformed_files(tmp_path, data):
    file = tmp_path / "bad.skeleton"
    file.write_text(data)
    with pytest.raises(ValueError):
        parse_skeleton_file(file, "kimore")


def test_manifest_failure_reaches_cli(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    run_validation.MANIFEST.parent.mkdir()
    run_validation.MANIFEST.write_text("dataset,relative_path\nkimore,absent.skeleton\n")
    assert run_validation.main() == 1
    report = json.loads(run_validation.OUT.read_text())
    assert report["summary"]["parse"]["fail"] == 1
