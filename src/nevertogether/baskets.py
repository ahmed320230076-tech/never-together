"""Baskets as a sparse 0/1 matrix, and how to read them from a CSV file.

The file has one line for each product in a basket, for example

    order_id,product_id
    17,4
    17,9

The matrix has one row for each basket and one column for each product.

A second file may give the products names. Its column of ids is the one titled like the product
column of the first file, else the first one with a title (row numbers often have none). Its column
of names is the one called "product_name" or "name", else the only one with "name" in the title,
else the one after the ids (the first other one, if the ids come last).
"""

import csv
from array import array
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import chain
from pathlib import Path

import numpy as np
from scipy import sparse


class Problem(Exception):
    """Something the user can put right: shown as one line, exit code 2."""


@dataclass
class Baskets:
    B: sparse.csr_matrix  # baskets x products, 1.0 where the product is in the basket (float32)
    products: list  # the name shown for each column
    orders: list  # the id of each basket
    notes: tuple = ()  # lines to tell the user how the files were read


def matrix(rows, columns, shape):
    """The 0/1 matrix from a list of (basket, product) places. Repeats count once."""
    ones = np.ones(len(rows), np.float32)
    B = sparse.csr_matrix((ones, (rows, columns)), shape=shape)
    B.sum_duplicates()
    B.data[:] = 1  # a product twice in one basket counts once
    return B


def _with_commas(file, path):
    """The lines of the file, after a look at the first one: are its columns separated by commas?"""
    seen = []
    for line in file:
        seen.append(line)
        if line.strip():
            break
    first = seen[-1] if seen else ""
    for sign, name in ((";", "semicolons"), ("\t", "tabs")):
        if sign in first and "," not in first:
            raise Problem(
                f"the columns of '{path}' are separated by {name}; save it with commas instead"
            )
    return chain(seen, file)


@contextmanager
def _open_csv(path):
    """The CSV reader of a file, with one clear sentence for everything that can go wrong."""
    if Path(path).is_dir():
        raise Problem(f"'{path}' is a folder, not a file")
    try:
        with open(path, newline="", encoding="utf-8-sig") as file:  # -sig drops the mark
            # strict: without it, a quote sign that is never closed swallows the rest of the file
            yield csv.reader(_with_commas(file, path), strict=True)
    except FileNotFoundError:
        raise Problem(f"there is no file '{path}'") from None
    except UnicodeDecodeError:
        raise Problem(f"'{path}' is not UTF-8 text; save it as 'CSV UTF-8'") from None
    except csv.Error as error:
        raise Problem(f"cannot read '{path}': {error} (is a quote sign never closed?)") from None
    except OSError as error:
        raise Problem(f"cannot read '{path}': {error}") from None


def _blank(row):
    """An empty line, or one of commas only, as spreadsheets leave them behind the last one."""
    return not any(cell.strip() for cell in row)


def _header(reader, path):
    """The column names: the first line that is not empty."""
    header = next((row for row in reader if not _blank(row)), None)
    if header is None:
        raise Problem(f"'{path}' is empty")
    return [name.strip() for name in header]


def _position(header, wanted):
    if wanted not in header:
        raise Problem(f"there is no column '{wanted}'; there are: {', '.join(header)}")
    if header.count(wanted) > 1:
        raise Problem(f"two columns are called '{wanted}': give one of them another name")
    return header.index(wanted)


def _read_places(path, basket, product):
    """Every line as a (basket number, product number) pair; ids are numbered as they appear."""
    orders, products = {}, {}
    rows, columns = array("i"), array("i")  # far smaller than lists for a million lines
    with _open_csv(path) as reader:
        header = _header(reader, path)
        first, second = _position(header, basket), _position(header, product)
        width = len(header)
        for row in reader:
            if not row:
                continue
            if len(row) != width:
                raise Problem(f"line {reader.line_num}: {width} columns expected, {len(row)} found")
            order, item = row[first].strip(), row[second].strip()
            if not order or not item:
                if _blank(row):
                    continue
                name = basket if not order else product
                raise Problem(f"line {reader.line_num}: the column '{name}' is empty")
            rows.append(orders.setdefault(order, len(orders)))
            columns.append(products.setdefault(item, len(products)))
    if not rows:
        raise Problem(f"'{path}' has column names but no lines of data")
    return list(orders), list(products), rows, columns


def _name_columns(header, path, product):
    """(column of the ids, column of the names) in the file with the names."""
    if len(header) < 2:
        raise Problem(f"'{path}' needs two columns: product id and name")
    if product in header:
        ident = _position(header, product)
    else:
        titled = [k for k, title in enumerate(header) if title]
        ident = titled[0] if len(titled) > 1 else 0
    others = [k for k in range(len(header)) if k != ident]
    titles = [title.lower().replace(" ", "_") for title in header]
    for wanted in (f"{product.lower().removesuffix('_id')}_name", "product_name", "name"):
        found = [k for k in others if titles[k] == wanted]
        if len(found) == 1:
            return ident, found[0]
    named = [k for k in others if "name" in titles[k]]
    if len(named) > 1:
        raise Problem(
            f"'{path}' has several columns with 'name' in the title "
            f"({', '.join(header[k] for k in named)}): call the one with the names of the "
            "products 'product_name', and no other"
        )
    if named:
        return ident, named[0]
    return ident, ident + 1 if ident + 1 < len(header) else others[0]


def _called(header, k):
    """How a message names a column."""
    return f"'{header[k]}'" if header[k] else f"number {k + 1} (it has no title)"


def _read_names(path, ids, product):
    """({product id: name}, what the two columns are called that were taken) from a second file."""
    names = {}
    with _open_csv(path) as reader:
        header = _header(reader, path)
        ident, name = _name_columns(header, path, product)
        if header[ident] != product and header[ident] in ids:
            raise Problem(
                f"the first line of '{path}' must hold the column names, but '{header[ident]}' is "
                "a product id"
            )
        for row in reader:
            if _blank(row):
                continue
            if len(row) <= name:
                raise Problem(f"line {reader.line_num} of '{path}': the name is missing")
            item = row[ident].strip() if ident < len(row) else ""
            if not item:
                raise Problem(f"line {reader.line_num} of '{path}': the product id is empty")
            if item in names:
                raise Problem(f"line {reader.line_num} of '{path}': the id '{item}' appears twice")
            names[item] = " ".join(row[name].split())  # no line breaks inside a printed name
    return names, (_called(header, ident), _called(header, name))


def _names_for(path, ids, product):
    """The names of the products `ids`, and the lines that say how they were found."""
    names, (of_id, of_name) = _read_names(path, set(ids), product)
    lacking = sum(not names.get(item) for item in ids)
    if lacking == len(ids):
        raise Problem(
            f"no product of the orders gets a name from '{path}', with {of_id} taken as the "
            f"column of the ids and {of_name} as the column of the names"
        )
    notes = [f"Names from '{path}': ids from the column {of_id}, names from {of_name}."]
    if lacking:
        has, shown = ("has", "is shown by its") if lacking == 1 else ("have", "are shown by their")
        notes.append(
            f"Warning: {lacking:,d} of {len(ids):,d} products {has} no name in '{path}' "
            f"and {shown} id."
        )
    return names, tuple(notes)


def _shown(ids, names):
    """What is printed for each product: its name, or its id; both where two have the same name."""
    shown = [names.get(item) or item for item in ids]
    often = Counter(shown)
    return [
        name if often[name] == 1 else f"{name} ({item})"
        for name, item in zip(shown, ids, strict=True)
    ]


def read(path, basket, product, names=None):
    """Read baskets. `basket` and `product` are column names; `names` is an optional second file."""
    if basket == product:
        raise Problem("the basket column and the product column must be two different columns")
    orders, ids, rows, columns = _read_places(path, basket, product)
    known, notes = ({}, ()) if names is None else _names_for(names, ids, product)
    rows, columns = np.frombuffer(rows, np.int32), np.frombuffer(columns, np.int32)
    B = matrix(rows, columns, (len(orders), len(ids)))
    return Baskets(B, _shown(ids, known), orders, notes)


def sales(B):
    """In how many baskets each product is."""
    return np.asarray(B.sum(axis=0), dtype=np.float64).ravel()


def popular(B, many):
    """The columns of the `many` most sold products, most sold first (ties: lower column first)."""
    return np.argsort(-sales(B), kind="stable")[:many]
