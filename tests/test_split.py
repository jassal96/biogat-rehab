import pytest
from biogat.data.split import split_manifest, write_split


def fixtures():
    return [dict(dataset="kimore", relative_path=f"{i}.skeleton", subject_id=str(i//2),
                 sha256=f"{i:064x}") for i in range(40)]


def test_disjoint_and_order_independent():
    rows = fixtures()
    rows[1]["subject_id"] = "000"
    result = split_manifest(rows)
    assert result == split_manifest(rows[::-1])[::-1]
    assert "split" not in rows[0]
    sets = [{int(r["subject_id"]) for r in result if r["split"] == fold}
            for fold in ("train", "validation", "test")]
    assert list(map(len, sets)) == [14, 3, 3]
    assert len(set.union(*sets)) == 20


def test_repeated_recordings_rejected_even_across_datasets():
    rows = fixtures()
    rows[-1].update(dataset="ui-prmd", sha256=rows[0]["sha256"])
    with pytest.raises(ValueError, match="Duplicate sequence"):
        split_manifest(rows)


def test_insufficient_subjects():
    with pytest.raises(ValueError, match="three subjects"):
        split_manifest(fixtures()[:4])


def test_destination_preserved(tmp_path):
    source = tmp_path / "input.csv"
    source.write_text("dataset,relative_path,subject_id,sha256\n" +
                      "".join(",".join(row.values())+"\n" for row in fixtures()))
    destination = tmp_path / "output.csv"
    write_split(source, destination)
    with pytest.raises(FileExistsError):
        write_split(source, destination, 99)
