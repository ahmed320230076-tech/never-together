"""The command line: nevertogether baskets.csv ..., or nevertogether demo."""

import argparse
import os
import sys
from pathlib import Path

from .baskets import Problem, popular, read
from .market import market
from .pairs import judge
from .report import pair_lines, save_csv, shop_lines, size_lines, truth_lines
from .shops import find_shops, place

MOST_TOP = 5000  # memory grows with the square of the products
DEMO_OWN = 0.5  # half of the products are sold in one shop only
# No shop of the demo is tiny: the finder misses a shop with a tenth of 20,000 baskets.
DEMO_SHOPS = {
    1: (1.0,),
    2: (0.6, 0.4),
    3: (0.5, 0.3, 0.2),
    4: (0.4, 0.3, 0.2, 0.1),
    5: (0.3, 0.25, 0.2, 0.15, 0.1),
}


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Problem(f"{message} (see --help)")


def _file_parser():
    parser = _Parser(
        prog="nevertogether",
        description="Find the shops, rivals and friends behind shopping baskets.",
        epilog="To try it on made-up data: nevertogether demo (see nevertogether demo --help).",
        allow_abbrev=False,
    )
    add = parser.add_argument
    add("file", help="CSV file with one line for each product in a basket")
    add("--basket", required=True, metavar="COLUMN", help="the column with the basket id")
    add("--product", required=True, metavar="COLUMN", help="the column with the product id")
    add("--names", metavar="products.csv", help="CSV file with a column of ids and one of names")
    add("--top", type=int, default=1000, help="judge pairs of the most sold (default 1000)")
    add("--show", type=int, default=10, help="pairs shown in each list (default 10)")
    add("--out", metavar="pairs.csv", help="write all pairs that are not 'neither' (UTF-8)")
    return parser


def _demo_parser():
    parser = _Parser(
        prog="nevertogether demo",
        description="Run on a made-up supermarket with a known truth.",
        allow_abbrev=False,
    )
    add = parser.add_argument
    add("--seed", type=int, default=0, help="default 0")
    add("--shops", type=int, default=3, help="1 to 5 (default 3)")
    return parser


def _same_file(a, b):
    if os.path.exists(a) and os.path.exists(b):
        return os.path.samefile(a, b)
    return Path(a).resolve() == Path(b).resolve()


def _check_out(out, sources):
    """Before the long calculation: can the pairs be written at the end?"""
    if out is None:
        return
    if Path(out).is_dir() or out.endswith(("/", os.sep)):
        raise Problem(f"'{out}' is a folder, not a file name")
    if not Path(out).resolve().parent.is_dir():
        raise Problem(f"the folder for '{out}' does not exist")
    if any(source is not None and _same_file(out, source) for source in sources):
        raise Problem("--out would overwrite one of the files that are read")


def _analyse(data, top, show):
    """Print the shops and the pairs; returns (shops, table) for what comes after."""
    print("\n".join(size_lines(data)), flush=True)
    print("Looking for shops. A large file takes a while.", flush=True)
    shops = find_shops(data.B)
    print()
    print("\n".join(shop_lines(data, shops)), flush=True)
    table = judge(data.B, popular(data.B, top), place(shops, data.B))
    print()
    print("\n".join(pair_lines(data, shops, table, top, show)))
    return shops, table


def _run_file(args):
    if not 2 <= args.top <= MOST_TOP:
        raise Problem(f"--top must be from 2 to {MOST_TOP}")
    if args.show < 0:
        raise Problem("--show must be 0 or more")
    _check_out(args.out, [args.file, args.names])
    data = read(args.file, args.basket, args.product, args.names)
    _, table = _analyse(data, args.top, args.show)
    if args.out:
        try:
            written = save_csv(args.out, data, table)
        except OSError as error:
            raise Problem(f"cannot write '{args.out}': {error.strerror}") from None
        print(f"\nWritten: {args.out} (pairs: {written:,d})")


def _run_demo(args):
    if args.shops not in DEMO_SHOPS:
        raise Problem("--shops must be from 1 to 5")
    if args.seed < 0:
        raise Problem("--seed must be 0 or more")
    print(f"demo: made-up baskets, seed {args.seed}.")
    data, truth = market(args.seed, shops=DEMO_SHOPS[args.shops], own=DEMO_OWN)
    shops, table = _analyse(data, data.B.shape[1], 5)
    print()
    print("\n".join(truth_lines(data, truth, shops, table)))


def _prepare(stream):
    """A file or a pipe gets UTF-8; a console keeps its letters, with "?" for those it lacks."""
    if not stream.isatty() and not os.environ.get("PYTHONIOENCODING"):
        stream.reconfigure(encoding="utf-8", errors="replace")
    else:
        stream.reconfigure(errors="replace")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    for stream in (sys.stdout, sys.stderr):
        _prepare(stream)
    try:
        if argv[:1] == ["demo"]:
            _run_demo(_demo_parser().parse_args(argv[1:]))
        else:
            _run_file(_file_parser().parse_args(argv))
        sys.stdout.flush()
    except Problem as problem:
        print(f"nevertogether: {problem}", file=sys.stderr)
        return 2
    except MemoryError:
        print("nevertogether: not enough memory: use a smaller --top", file=sys.stderr)
        return 2
    except KeyboardInterrupt:  # Ctrl+C
        print("Stopped.", file=sys.stderr)
        return 130
    except OSError:
        # Whoever reads the output has left, for example "| head". What is still to be written
        # goes nowhere, else Python complains again at the end.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 1
    return 0
