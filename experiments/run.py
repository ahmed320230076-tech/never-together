"""Run the experiments and write their CSV files.

python experiments/run.py [--data FOLDER] [--only planted,null] [--quick] [--out FOLDER]
                          [--processes 4]

Every experiment module has: NAME, FILES (file name: column names), jobs(quick), which lists the
(setting, seed) pairs, and run(setting, seed, quick), which returns the rows of each file.

The experiments on real baskets need --data: the folder with the files of the Instacart data (the
README says where they come from). Its terms do not allow to pass them on, so they are not part of
this project. Without --data only the experiments on made-up markets run.
"""

import argparse
import csv
import importlib
import json
import multiprocessing
import os
import platform
import signal
import sys
import time
import traceback
from importlib import metadata
from pathlib import Path

# One thread for each process. This must happen before numpy is imported, so this file imports
# nothing that uses numpy at the top. The worker processes inherit these.
for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

PROJECT = Path(__file__).resolve().parent.parent
REAL = ("chance", "shops", "friends", "rules", "notebook", "speed")
MADE_UP = ("planted", "opponents", "null")
ALONE = ("speed",)  # it measures time, so nothing may run beside it
MOST_READERS = 2  # every worker holds all real baskets: some 400 MB


class JobFailed(Exception):
    """The message names the experiment, the setting and the seed."""


def run_job(job):
    """In a worker: one job. Returns its number, too, so that the rows can be put in order."""
    number, name, setting, seed, quick = job
    try:
        return number, importlib.import_module(name).run(setting, seed, quick)
    except Exception as error:
        raise JobFailed(
            f"{name} failed for setting {setting}, seed {seed}: "
            f"{type(error).__name__}: {error}\n{traceback.format_exc()}"
        ) from None


def ignore_ctrl_c():
    """In a worker: Ctrl+C is for the main process, which then stops the workers."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)


def start_workers(processes):
    """New worker processes, or None if this process is to do the work.

    "spawn": every worker starts fresh, as it always does on Windows. Up to Python 3.13, Linux
    copies the running process instead, and a copy of a process with threads can hang for ever.
    """
    if processes == 1:
        return None
    return multiprocessing.get_context("spawn").Pool(processes, initializer=ignore_ctrl_c)


def finished(jobs, pool):
    """Yield (number, result) of each job as it finishes."""
    if pool is None:  # here, in this process
        yield from map(run_job, jobs)
        return
    coming = pool.imap_unordered(run_job, jobs, chunksize=1)
    left = len(jobs)
    while left:
        try:
            yield coming.next(timeout=1)  # a short wait lets Ctrl+C through
            left -= 1
        except multiprocessing.TimeoutError:
            pass


def run_experiment(name, quick, pool):
    """All jobs of one experiment. Returns the rows of each of its files, in job order."""
    module = importlib.import_module(name)
    jobs = [(i, name, *job, quick) for i, job in enumerate(module.jobs(quick))]
    print(f"{name}: {len(jobs)} jobs", flush=True)
    results = [None] * len(jobs)
    start, shown = time.perf_counter(), 0
    for done, (number, result) in enumerate(finished(jobs, pool), 1):
        results[number] = result
        step = 20 * done // len(jobs)  # a line for every 5%
        if step > shown:
            shown = step
            seconds = time.perf_counter() - start
            print(f"{name}: {done}/{len(jobs)} jobs, {seconds:.0f} s", flush=True)
    return {file: [row for result in results for row in result[file]] for file in module.FILES}


def cell(value):
    if value is None:
        return ""
    if isinstance(value, float):  # numpy's float64 is a float, too
        return f"{value:.6f}"
    return str(value)


def write_files(folder, name, tables):
    """Write every file beside the old one first, then swap: no half-written results."""
    columns = importlib.import_module(name).FILES
    for file, rows in tables.items():
        with open(folder / (file + ".new"), "w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")  # names of products can hold commas
            writer.writerow(columns[file])
            for row in rows:
                if len(row) != len(columns[file]):
                    raise ValueError(f"{file}: a row has {len(row)} values: {row}")
                writer.writerow([cell(value) for value in row])
    for file in tables:
        os.replace(folder / (file + ".new"), folder / file)


def version(package):
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return "not installed"


def note_setup(folder, name, options):
    """Add this experiment to setup.json; the entries of the others stay."""
    import nevertogether

    path = folder / "setup.json"
    setup = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    packages = ("numpy", "scipy", "scikit-learn")
    setup[name] = (
        options
        | {package: version(package) for package in packages}
        | {
            "nevertogether": nevertogether.__version__,
            "python": platform.python_version(),
            "system": platform.system(),
            "processor": platform.processor(),
            "cores": os.cpu_count(),
        }
    )
    text = json.dumps(setup, indent=1, sort_keys=True) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def parse(argv):
    names = REAL + MADE_UP
    parser = argparse.ArgumentParser(description="Run the experiments.")
    parser.add_argument("--data", help="folder with the files of the Instacart data")
    parser.add_argument("--only", help="names separated by commas: " + ", ".join(names))
    parser.add_argument("--quick", action="store_true", help="a small trial run, about a minute")
    parser.add_argument("--out", help="folder for the results")
    parser.add_argument("--processes", type=int, default=4)
    args = parser.parse_args(argv)
    wanted = args.only.split(",") if args.only else names
    unknown = [name for name in wanted if name not in names]
    if unknown:
        parser.error(f"unknown experiment: {', '.join(unknown)}")
    if args.processes < 1:
        parser.error("--processes must be at least 1")
    if args.data and not Path(args.data).is_dir():
        parser.error(f"--data: there is no folder '{args.data}'")
    if args.only and not args.data and any(name in REAL for name in wanted):
        parser.error("the experiments on real baskets need --data FOLDER")
    args.names = [name for name in names if name in wanted and (args.data or name in MADE_UP)]
    args.out = Path(args.out or PROJECT / ("results_quick" if args.quick else "results"))
    if args.out.exists() and not args.out.is_dir():
        parser.error(f"--out: '{args.out}' is a file, not a folder")
    return args


def most_processes(name, processes):
    if name in ALONE:
        return 1
    return min(processes, MOST_READERS) if name in REAL else processes


def data_fault(folder):
    """What is wrong with the files in --data, or None."""
    from common import check_columns  # not at the top: it imports numpy
    from nevertogether.baskets import Problem

    try:
        check_columns(folder)
    except Problem as problem:
        return str(problem)


def main(argv=None):
    """Exit code 0, 1 if a job failed, 2 for wrong files in --data, 130 after Ctrl+C."""
    args = parse(argv)
    # The workers import the experiments and the package from the same places as we do.
    for folder in (PROJECT / "src", PROJECT / "experiments"):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    if any(name in REAL for name in args.names):
        fault = data_fault(args.data)
        if fault:
            print(f"--data: {fault}", file=sys.stderr)
            return 2
    if args.data:
        os.environ["BASKETS_DATA"] = str(Path(args.data).resolve())  # the workers read it, too
    else:
        print("No --data: only the experiments on made-up markets run.", flush=True)
    args.out.mkdir(parents=True, exist_ok=True)
    pool, running = None, 1  # the workers stay for the next experiment if it uses as many
    try:
        for name in args.names:
            processes = most_processes(name, args.processes)
            if processes != running:
                if pool is not None:
                    pool.terminate()
                pool, running = start_workers(processes), processes
            start = time.perf_counter()
            tables = run_experiment(name, args.quick, pool)
            write_files(args.out, name, tables)
            seconds = round(time.perf_counter() - start, 1)
            options = {"quick": args.quick, "processes": processes, "seconds": seconds}
            note_setup(args.out, name, options)
            print(f"{name}: done in {seconds} s, written to {args.out.name}", flush=True)
    except JobFailed as error:
        print(f"{error}\nThe files of {name} were not changed.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print(f"\nStopped. The files of {name} were not changed.", file=sys.stderr)
        return 130
    finally:
        if pool is not None:
            pool.terminate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
