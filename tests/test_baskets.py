import numpy as np
import pytest

from nevertogether.baskets import Problem, popular, read

GOOD = "order_id,product_id\n1,a\n1,b\n2,b\n2,b\n3,c\n"


def write(tmp_path, text, name="baskets.csv", encoding="utf-8"):
    path = tmp_path / name
    path.write_bytes(text.encode(encoding))
    return path


def problem(tmp_path, text, **more):
    with pytest.raises(Problem) as caught:
        read(write(tmp_path, text), "order_id", "product_id", **more)
    return str(caught.value)


def test_read(tmp_path):
    data = read(write(tmp_path, GOOD), "order_id", "product_id")
    assert data.orders == ["1", "2", "3"]
    assert data.products == ["a", "b", "c"]
    np.testing.assert_array_equal(data.B.toarray(), [[1, 1, 0], [0, 1, 0], [0, 0, 1]])
    assert data.B.dtype == np.float32
    assert list(popular(data.B, 2)) == [1, 0]  # b twice; a and c once: the lower column first


def test_byte_order_mark_spaces_empty_lines_and_more_columns(tmp_path):
    text = "\ufeff\n order_id , when, product_id \n\n 1 ,mon, a \n\n1,tue,b\n"
    data = read(write(tmp_path, text), "order_id", "product_id")
    assert data.orders == ["1"] and data.products == ["a", "b"]


def test_names(tmp_path):
    text = 'id,name,aisle\nb,Brown  bread,3\nz,unused,1\nc,,2\na,5" nail,2\n'
    data = read(write(tmp_path, GOOD), "order_id", "product_id", write(tmp_path, text, "n.csv"))
    assert data.products == ['5" nail', "Brown bread", "c"]


def test_two_products_with_the_same_name_can_be_told_apart(tmp_path):
    names = write(tmp_path, "id,name\na,Milk\nb,Milk\nc,Tea\n", "names.csv")
    data = read(write(tmp_path, GOOD), "order_id", "product_id", names)
    assert data.products == ["Milk (a)", "Milk (b)", "Tea"]


@pytest.mark.parametrize(
    "text, words",
    [
        ("", "is empty"),
        ("\n\n", "is empty"),
        ("order_id,product_id\n", "no lines of data"),
        ("order_id;product_id\n1;a\n", "semicolons"),
        ("order_id,item\n1,a\n", "there is no column 'product_id'; there are: order_id, item"),
        ("order_id,product_id,order_id\n1,a,2\n", "two columns are called 'order_id'"),
        ("order_id,product_id\n1,a\n\n\n2, \n", "line 5: the column 'product_id' is empty"),
        ("order_id,product_id\n\n,a\n", "line 3: the column 'order_id' is empty"),
        ("order_id,product_id\n1,a\n\n2\n", "line 4: 2 columns expected, 1 found"),
        ("order_id,product_id\n1,a,x\n", "line 2: 2 columns expected, 3 found"),
        ('order_id,product_id\n1,"a\n2,b\n3,c\n', "is a quote sign never closed?"),
    ],
)
def test_bad_files(tmp_path, text, words):
    assert words in problem(tmp_path, text)


@pytest.mark.parametrize(
    "text, words",
    [
        ("id,name\n\na\n", "line 3"),
        ("id,name\n,x\n", "line 2"),
        ("id,name\na,x\na,y\n", "appears twice"),
        ("id\na\n", "two columns"),
        ("id;name\n", "semicolons"),
        ("a,apple\nb,bread\n", "must hold the column names, but 'a' is a product id"),
    ],
)
def test_bad_names_files(tmp_path, text, words):
    names = write(tmp_path, text, "names.csv")
    assert words in problem(tmp_path, GOOD, names=names)


def test_not_utf8_a_folder_and_a_missing_file(tmp_path):
    latin = write(tmp_path, "order_id,product_id\n1,café\n", encoding="latin-1")
    for path, words in (
        (latin, "not UTF-8"),
        (tmp_path, "is a folder"),
        (tmp_path / "nothing.csv", "there is no file"),
    ):
        with pytest.raises(Problem, match=words):
            read(path, "order_id", "product_id")


def test_one_column_for_both(tmp_path):
    with pytest.raises(Problem, match="two different columns"):
        read(write(tmp_path, GOOD), "order_id", "order_id")
