import os
import re
import subprocess
import sys
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import pytest

from nevertogether import cli, report
from nevertogether.market import market

SRC = str(Path(__file__).parents[1] / "src")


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
    header = out_file.read_bytes().splitlines()[0]
    mark = b"\xef\xbb\xbf"  # Excel reads the file as UTF-8 only with it
    assert header == mark + b"product_a,product_b,together,expected,with_shops,first_sight,kind"


@pytest.mark.parametrize(
    "more, words",
    [
        (["--top", "1"], "--top must be from 2"),
        (["--top", "100000"], "--top must be from 2"),
        (["--show", "-1"], "--show must be 0 or more"),
        (["--out", "missing/pairs.csv"], "does not exist"),
        (["--out", "."], "is a folder"),
        (["--out", "new/"], "'new/' is a folder"),
        (["--out", "new" + os.sep], "is a folder"),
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
        env={**os.environ, "PYTHONPATH": SRC},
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


def test_the_columns_of_the_names_are_told_once(capsys, files):
    _, out, _ = run(capsys, *columns(files), "--names", files[1])
    lines = out.splitlines()
    assert lines[1] == f"Names from '{files[1]}': ids from the column 'id', names from 'name'."
    assert out.count("Names from") == 1 and "Warning" not in out
    assert "Names from" not in run(capsys, *columns(files))[1]


def test_one_product_in_every_basket(capsys, tmp_path):
    path = tmp_path / "single.csv"
    path.write_text("o,p\n" + "".join(f"{b},{b % 2}\n" for b in range(2000)), encoding="utf-8")
    code, out, _ = run(capsys, path, "--basket", "o", "--product", "p")
    assert code == 0 and "Rivals" not in out
    assert "No shops were looked for" in out and "no basket holds two products" in out


def raw_output(args, **more):
    """(exit code, stdout, stderr) as bytes, in a process that nothing tells to use UTF-8."""
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in ("PYTHONIOENCODING", "PYTHONUTF8")
    }
    env |= {"PYTHONPATH": SRC, "PYTHONUTF8": "0", "LC_ALL": "C", "PYTHONCOERCECLOCALE": "0"}
    done = subprocess.run(
        [sys.executable, "-B", "-m", "nevertogether", *map(str, args)],
        capture_output=True,
        env=env | more,
        timeout=60,
    )
    return done.returncode, done.stdout, done.stderr


def foreign_names(folder):
    """Two pairs of friends whose names no single code page of Windows can write."""
    baskets = folder / "baskets.csv"
    lines = [f"{b},{p}" for b in range(100) for p in ((0, 1) if b < 40 else (2, 3))]
    baskets.write_text("o,p\n" + "\n".join(lines) + "\n", encoding="utf-8")
    names = folder / "names.csv"
    names.write_text("id,name\n0,ミルク\n1,Müsli\n2,Łosoś\n3,tea\n", encoding="utf-8")
    return [baskets, "--basket", "o", "--product", "p", "--names", names]


def test_a_pipe_gets_utf_8(tmp_path):
    code, out, err = raw_output(foreign_names(tmp_path))
    assert code == 0 and not err
    assert all(name in out.decode("utf-8") for name in ("ミルク", "Müsli", "Łosoś"))
    # an error that names a column of the file (not an argument: those arrive as the locale says)
    other = tmp_path / "other.csv"
    other.write_text("注文,p\n1,a\n", encoding="utf-8")
    code, out, err = raw_output([other, "--basket", "o", "--product", "p"])
    assert code == 2 and "注文" in err.decode("utf-8")


def test_an_encoding_that_the_user_asks_for_is_kept(tmp_path):
    code, out, err = raw_output(foreign_names(tmp_path), PYTHONIOENCODING="latin-1")
    assert code == 0 and not err
    assert "Müsli".encode("latin-1") in out and b"???" in out


def test_a_console_keeps_its_encoding(monkeypatch):
    monkeypatch.delenv("PYTHONIOENCODING", raising=False)

    def asked_of(terminal):
        asked = []
        stream = SimpleNamespace(isatty=lambda: terminal, reconfigure=lambda **k: asked.append(k))
        cli._prepare(stream)
        return asked

    assert asked_of(True) == [{"errors": "replace"}]
    assert asked_of(False) == [{"encoding": "utf-8", "errors": "replace"}]


def test_ctrl_c(files):
    # a real process and a real signal, raised while the shops are looked for
    program_text = (
        "import signal, sys\n"
        "from nevertogether import cli, report\n"
        "cli.find_shops = lambda B: signal.raise_signal(signal.SIGINT)\n"
        "sys.exit(cli.main(sys.argv[1:]))\n"
    )
    done = subprocess.run(
        [sys.executable, "-B", "-c", program_text, *map(str, columns(files))],
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": SRC},
        timeout=60,
    )
    assert (done.returncode, done.stderr) == (130, "Stopped.\n")


def test_ctrl_c_while_out_is_written(capsys, files, tmp_path, monkeypatch):
    def stop(*args):
        raise KeyboardInterrupt

    monkeypatch.setattr(report, "_row", stop)
    code, out, err = run(capsys, *columns(files), "--out", tmp_path / "pairs.csv")
    assert (code, err) == (130, "Stopped.\n") and "Written:" not in out
    assert list(tmp_path.iterdir()) == []


def test_the_help_of_out_names_the_encoding():
    assert "(UTF-8)" in cli._file_parser().format_help()
