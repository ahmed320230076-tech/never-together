"""The frame: the command line, the processes and the files. Small stand-ins take the place of
the experiments."""

import csv
import json
import multiprocessing
import sys

import pytest

import run

FAKE = """
import time

NAME = "{name}"
FILES = {{"{name}.csv": ("setting", "seed", "text")}}


def jobs(quick):
    return [(setting, seed) for setting in ("b", "a") for seed in range(2 if quick else 6)]


def run(setting, seed, quick):
    time.sleep(0.02 * (2 - seed % 3))  # so that later jobs can finish first
    return {{"{name}.csv": [(setting, seed, setting + ', "x", ' + str(seed))]}}
"""


@pytest.fixture
def fakes(tmp_path, monkeypatch):
    """Two made-up experiments, one that needs the real baskets and one that does not."""
    modules = tmp_path / "modules"
    modules.mkdir()
    for name in ("fake_real", "fake_made"):
        (modules / f"{name}.py").write_text(FAKE.format(name=name), encoding="utf-8")
        monkeypatch.delitem(sys.modules, name, raising=False)
    monkeypatch.syspath_prepend(str(modules))
    monkeypatch.setattr(run, "REAL", ("fake_real",))
    monkeypatch.setattr(run, "MADE_UP", ("fake_made",))
    monkeypatch.setenv("BASKETS_DATA", "")  # main sets it; this puts the old state back
    write_data(tmp_path)
    return tmp_path


def write_data(folder, orders="order_id,product_id", products="product_id,product_name,aisle_id"):
    """Files with the column names that are looked for before the experiments start."""
    (folder / "order_products.csv").write_text(f"{orders}\n1,2\n", encoding="utf-8")
    (folder / "products.csv").write_text(f"{products}\n2,a,3\n", encoding="utf-8")


def read_rows(path):
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.reader(file))


def test_the_experiments_and_how_many_processes_they_get():
    assert run.REAL == ("chance", "shops", "friends", "rules", "notebook", "speed")
    assert run.MADE_UP == ("planted", "opponents", "null")
    assert [run.most_processes(name, 4) for name in run.REAL] == [2, 2, 2, 2, 2, 1]
    assert [run.most_processes(name, 4) for name in run.MADE_UP] == [4, 4, 4]
    assert run.most_processes("chance", 1) == 1


def test_the_command_line(tmp_path, capsys):
    assert run.parse([]).names == list(run.MADE_UP)
    assert run.parse(["--data", str(tmp_path)]).names == [*run.REAL, *run.MADE_UP]
    assert run.parse(["--only", "null,planted"]).names == ["planted", "null"]
    assert run.parse(["--data", str(tmp_path), "--only", "speed,chance"]).names == [
        "chance",
        "speed",
    ]
    assert run.parse([]).processes == 4 and run.parse([]).out.name == "results"
    assert run.parse(["--quick"]).out.name == "results_quick"
    wrong = {
        ("--only", "planted,nothing"): "unknown experiment: nothing",
        ("--only", "planted,friends"): "need --data",
        ("--data", str(tmp_path / "missing")): "there is no folder",
        ("--processes", "0"): "at least 1",
    }
    (tmp_path / "file").write_text("", encoding="utf-8")
    wrong["--data", str(tmp_path / "file")] = "there is no folder"
    wrong["--out", str(tmp_path / "file")] = "is a file, not a folder"
    for argv, message in wrong.items():
        with pytest.raises(SystemExit) as stop:
            run.parse(list(argv))
        assert stop.value.code == 2 and message in capsys.readouterr().err


def test_without_data_only_the_made_up_experiments_run(fakes, capsys):
    assert run.main(["--processes", "1", "--out", str(fakes / "out")]) == 0
    assert "No --data" in capsys.readouterr().out
    assert [p.name for p in (fakes / "out").glob("*.csv")] == ["fake_made.csv"]
    assert run.main(["--processes", "1", "--data", str(fakes), "--out", str(fakes / "all")]) == 0
    assert sorted(p.name for p in (fakes / "all").glob("*.csv")) == [
        "fake_made.csv",
        "fake_real.csv",
    ]


@pytest.mark.parametrize(
    ("files", "sentence"),
    [
        ({"products": "product_id,product_name"}, "products.csv has no column aisle_id"),
        ({"orders": "order,product"}, "order_products.csv has no column order_id, product_id"),
    ],
)
def test_a_missing_column_is_said_before_anything_runs(fakes, capsys, files, sentence):
    write_data(fakes, **files)
    assert run.main(["--processes", "1", "--data", str(fakes), "--out", str(fakes / "out")]) == 2
    assert capsys.readouterr().err == f"--data: {sentence}\n"
    assert not (fakes / "out").exists()
    # the made-up markets alone need no files
    argv = ["--only", "fake_made", "--processes", "1", "--data", str(fakes)]
    assert run.main([*argv, "--out", str(fakes / "made")]) == 0


@pytest.mark.parametrize("name", ["order_products.csv", "products.csv"])
def test_a_missing_file_is_said_before_anything_runs(fakes, capsys, name):
    (fakes / name).unlink()
    assert run.main(["--data", str(fakes), "--out", str(fakes / "out")]) == 2
    message = capsys.readouterr().err
    assert "the folder --data holds no file" in message and message.count("\n") == 1


def test_the_rows_stay_in_job_order_and_commas_stay_in_one_cell(fakes):
    for processes in (1, 2):
        out = fakes / str(processes)
        argv = ["--data", str(fakes), "--processes", str(processes), "--out", str(out)]
        assert run.main(argv) == 0
    for name in ("fake_real.csv", "fake_made.csv", "setup.json"):
        assert b"\r" not in (fakes / "2" / name).read_bytes()
    rows = read_rows(fakes / "2" / "fake_made.csv")
    assert rows == read_rows(fakes / "1" / "fake_made.csv")
    assert rows[0] == ["setting", "seed", "text"]
    assert rows[1:] == [[s, str(k), f'{s}, "x", {k}'] for s in ("b", "a") for k in range(6)]
    assert not list((fakes / "2").glob("*.new"))


def test_results_that_arrive_out_of_order_are_put_in_order(fakes, monkeypatch):
    monkeypatch.setattr(run, "finished", lambda jobs, pool: map(run.run_job, jobs[::-1]))
    rows = run.run_experiment("fake_made", True, None)["fake_made.csv"]
    assert [row[:2] for row in rows] == [("b", 0), ("b", 1), ("a", 0), ("a", 1)]


@pytest.mark.parametrize("processes", [1, 2])
def test_a_failing_job_is_named_and_the_old_files_stay(fakes, capsys, processes):
    module = fakes / "modules" / "fake_made.py"
    broken = FAKE.format(name="fake_made").replace(
        "    time.sleep", "    if (setting, seed) == ('a', 1):\n        1 / 0\n    time.sleep"
    )
    module.write_text(broken, encoding="utf-8")
    out = fakes / "out"
    out.mkdir()
    (out / "fake_made.csv").write_text("old\n", encoding="utf-8")
    assert run.main(["--quick", "--processes", str(processes), "--out", str(out)]) == 1
    message = capsys.readouterr().err
    assert "fake_made failed for setting a, seed 1: ZeroDivisionError" in message
    assert "The files of fake_made were not changed." in message
    assert (out / "fake_made.csv").read_text(encoding="utf-8") == "old\n"
    assert not (out / "setup.json").exists()


def test_a_row_of_the_wrong_length_changes_nothing(fakes):
    (fakes / "fake_made.csv").write_text("old\n", encoding="utf-8")
    with pytest.raises(ValueError, match="a row has 2 values"):
        run.write_files(fakes, "fake_made", {"fake_made.csv": [("a", 1)]})
    assert (fakes / "fake_made.csv").read_text(encoding="utf-8") == "old\n"


def test_values_in_the_files():
    values = (1 / 3, 7, None, "a b", 5.96e-5, True)
    assert [run.cell(v) for v in values] == ["0.333333", "7", "", "a b", "0.000060", "True"]


def test_setup_keeps_the_other_entries(tmp_path):
    (tmp_path / "setup.json").write_text('{"other": {"seconds": 1}}', encoding="utf-8")
    run.note_setup(tmp_path, "planted", {"quick": True, "processes": 3, "seconds": 2.5})
    setup = json.loads((tmp_path / "setup.json").read_text(encoding="utf-8"))
    assert setup["other"] == {"seconds": 1}
    assert setup["planted"]["processes"] == 3 and setup["planted"]["quick"]
    assert setup["planted"]["cores"] and setup["planted"]["numpy"] != "not installed"
    assert run.version("no-such-package-here") == "not installed"


def test_workers_are_started_with_spawn(monkeypatch):
    asked = []

    class Context:
        def Pool(self, processes, initializer):
            asked.append((processes, initializer))
            return "pool"

    monkeypatch.setattr(multiprocessing, "get_context", lambda how: asked.append(how) or Context())
    assert run.start_workers(1) is None and asked == []
    assert run.start_workers(3) == "pool"
    assert asked == ["spawn", (3, run.ignore_ctrl_c)]
