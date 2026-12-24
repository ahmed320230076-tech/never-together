import os
import re
import subprocess
import sys
from functools import partial
from pathlib import Path

import pytest

from nevertogether import cli
from nevertogether.market import market


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    """A small made-up shop as the two files the command reads."""
    folder = tmp_path_factory.mktemp("files")
    data, _ = market(0, 3000, 100, shops=(0.6, 0.4), own=0.5, rivals=2, friends=2)
    rows, columns = data.B.nonzero()
    lines = [f"{b},{p}" for b, p in zip(rows, columns)]
    baskets = folder / "baskets.csv"
    baskets.write_text("order,product\n" + "\n".join(lines) + "\n", encoding="utf-8")
    names = folder / "names.csv"
    named = [f"{i},{name}" for i, name in enumerate(data.products)]
    names.write_text("id,name\n" + "\n".join(named) + "\n", encoding="utf-8")
    return baskets, names


def run(capsys, *args):
    code = cli.main([str(a) for a in args])
    out, err = capsys.readouterr()
    return code, out, err


def columns(files):
    return [files[0], "--basket", "order", "--product", "product"]


def test_a_run_with_names_and_output(capsys, files, tmp_path):
    out_file = tmp_path / "pairs.csv"
    code, out, err = run(capsys, *columns(files), "--names", files[1], "--out", out_file)
    assert code == 0 and not err
    assert "2,989 baskets" in out or "3,000 baskets" in out
    assert "2 shops" in out and "Rivals:" in out and "Written:" in out
    assert "At first sight, without the shops, " in out and "neighbour" not in out.lower()
    header = out_file.read_text(encoding="utf-8").splitlines()[0]
    assert header == "product_a,product_b,together,expected,with_shops,first_sight,kind"


@pytest.mark.parametrize(
    "more, words",
    [
        (["--top", "1"], "--top must be from 2"),
        (["--top", "100000"], "--top must be from 2"),
        (["--show", "-1"], "--show must be 0 or more"),
        (["--out", "missing/pairs.csv"], "does not exist"),
        (["--out", "."], "is a folder"),
        (["--top", "many"], "invalid int value"),
        (["--sho", "3"], "see --help"),
    ],
)
def test_bad_options(capsys, files, more, words):
    code, out, err = run(capsys, *columns(files), *more)
    assert code == 2 and words in err and not out
    assert err.startswith("nevertogether: ") and err.count("\n") == 1


@pytest.mark.parametrize("which", [0, 1])
def test_out_may_not_overwrite_what_is_read(capsys, files, which):
    before = files[which].read_bytes()
    other = Path(files[which].parent) / "." / files[which].name
    code, _, err = run(capsys, *columns(files), "--names", files[1], "--out", other)
    assert code == 2 and "overwrite" in err
    assert files[which].read_bytes() == before


def test_missing_column_option_and_missing_file(capsys, tmp_path):
    assert run(capsys, "x.csv")[0] == 2
    code, _, err = run(capsys, tmp_path / "no.csv", "--basket", "a", "--product", "b")
    assert code == 2 and "there is no file" in err


def test_a_write_that_fails(capsys, files, tmp_path, monkeypatch):
    def fail(*args):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(cli, "save_csv", fail)
    code, _, err = run(capsys, *columns(files), "--out", tmp_path / "pairs.csv")
    assert code == 2 and "cannot write" in err


def test_too_few_baskets(capsys, tmp_path):
    path = tmp_path / "few.csv"
    path.write_text("o,p\n1,a\n1,b\n2,a\n", encoding="utf-8")
    code, out, _ = run(capsys, path, "--basket", "o", "--product", "p")
    assert code == 0
    assert "do not fall into shops" in out and "Warning: no pair can be judged" in out


def lists_of(out):
    """How many pairs each list of the output shows."""
    parts = out.split("Pairs of the ")[1].split("\n\n")[1:]
    return [sum(" | " in line for line in part.splitlines()) for part in parts]


def test_show_is_the_length_of_the_lists(capsys, files):
    for show in (0, 1, 2):
        _, out, _ = run(capsys, *columns(files), "--show", show)
        assert max(lists_of(out)) == show
        assert ("largest of the" in out or "That pair:" in out) == (show > 0)


def test_demo(capsys, monkeypatch):
    monkeypatch.setattr(cli, "market", partial(market, baskets=4000, products=200))
    code, out, err = run(capsys, "demo", "--shops", "2")
    assert code == 0 and not err
    assert "The truth: 2 shops (60%, 40% of the baskets). Found: 2 shops" in out
    assert "Pairs of the 200 most sold products." in out
    assert "Planted rivals found: " in out and "Planted friends found: " in out
    _, other, _ = run(capsys, "demo", "--shops", "2", "--seed", "1")
    assert out.splitlines()[2:] != other.splitlines()[2:]  # not only the line with the seed


@pytest.mark.parametrize(
    "more", [["--shops", "6"], ["--shops", "0"], ["--seed", "-1"], ["--see", "1"]]
)
def test_bad_demo_options(capsys, more):
    code, out, err = run(capsys, "demo", *more)
    assert code == 2 and ("must be" in err or "see --help" in err) and not out


def program(*args):
    """Start the command as a program of its own."""
    return subprocess.Popen(
        [sys.executable, "-B", "-m", "nevertogether", *map(str, args)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env={**os.environ, "PYTHONPATH": str(Path(__file__).parents[1] / "src")},
    )


def test_as_a_program_without_traceback(tmp_path):
    process = program(tmp_path, "--basket", "a", "--product", "b")
    _, err = process.communicate(timeout=60)
    assert process.returncode == 2
    assert err.startswith("nevertogether: ") and "Traceback" not in err


def test_the_reader_of_the_output_may_leave(files):
    with program(*columns(files)) as process:
        assert "baskets" in process.stdout.readline()
        process.stdout.close()  # what "| head" does
        assert process.stderr.read() == ""
        assert process.wait(timeout=60) == 1


def test_the_shops_of_the_demo():
    assert list(cli.DEMO_SHOPS) == [1, 2, 3, 4, 5]
    for number, shares in cli.DEMO_SHOPS.items():
        assert len(shares) == number and sum(shares) == pytest.approx(1)
        assert min(shares) >= 0.1 and list(shares) == sorted(shares, reverse=True)


@pytest.mark.parametrize("missing", ["--basket", "--product"])
def test_both_columns_must_be_named(capsys, files, missing):
    named = {"--basket": "order", "--product": "product"}
    del named[missing]
    code, out, err = run(capsys, files[0], *next(iter(named.items())))
    assert code == 2 and missing in err and "see --help" in err and not out


def test_the_limits_of_top_and_the_defaults(capsys, files):
    assert run(capsys, *columns(files), "--top", 2)[0] == 0
    assert run(capsys, *columns(files), "--top", cli.MOST_TOP)[0] == 0
    code, _, err = run(capsys, *columns(files), "--top", cli.MOST_TOP + 1)
    assert code == 2 and f"from 2 to {cli.MOST_TOP}" in err
    parser = cli._file_parser()
    args, words = parser.parse_args(["x", "--basket", "a", "--product", "b"]), parser.format_help()
    assert re.findall(r"\(default\s+(\d+)\)", words) == [str(args.top), str(args.show)]
