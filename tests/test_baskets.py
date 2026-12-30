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


def test_lines_of_commas_only_are_empty(tmp_path):
    text = ",\norder_id,product_id\n1,a\n , \n2,b\n,\n,\n"
    names = write(tmp_path, ",\nid,name\na,Ay\n,\nb,Bee\n,\n", "names.csv")
    data = read(write(tmp_path, text), "order_id", "product_id", names)
    assert data.orders == ["1", "2"] and data.products == ["Ay", "Bee"]


def test_names(tmp_path):
    text = 'id,name,aisle\nb,Brown  bread,3\nz,unused,1\nc,,2\na,5" nail,2\n'
    data = read(write(tmp_path, GOOD), "order_id", "product_id", write(tmp_path, text, "n.csv"))
    assert data.products == ['5" nail', "Brown bread", "c"]


def named(tmp_path, names_text, product="product_id", orders=GOOD):
    """(names of the products, notes) with this text as the file of names."""
    names = write(tmp_path, names_text, "names.csv")
    data = read(write(tmp_path, orders), "order_id", product, names)
    return data.products, data.notes, str(names)


@pytest.mark.parametrize(
    "text, titles",
    [
        # a column of row numbers in front: the ids are in the column titled like --product
        ("row,product_id,name\n1,c,See\n2,a,Ay\n3,b,Bee\n", ("product_id", "name")),
        (
            "product_id,aisle,Product NAME\na,1,Ay\nb,1,Bee\nc,2,See\n",
            ("product_id", "Product NAME"),
        ),
        ("name,product_id\nAy,a\nBee,b\nSee,c\n", ("product_id", "name")),
        ("id,what,aisle\na,Ay,1\nb,Bee,1\nc,See,2\n", ("id", "what")),  # no "name": the next one
        ("label,product_id\nAy,a\nBee,b\nSee,c\n", ("product_id", "label")),  # the ids come last
        ("x,product_id,y\n1,a,Ay\n1,b,Bee\n1,c,See\n", ("product_id", "y")),
        # row numbers without a title, as pandas writes them: they are not the ids
        (",sku,label\n0,a,Ay\n1,b,Bee\n2,c,See\n", ("sku", "label")),
        (",product_id,name\n0,a,Ay\n1,b,Bee\n2,c,See\n", ("product_id", "name")),
        # several columns with "name": the one that is surely the product's
        ("id,aisle_name,Product Name\na,F,Ay\nb,F,Bee\nc,F,See\n", ("id", "Product Name")),
        ("id,brand_name,name\na,Acme,Ay\nb,Acme,Bee\nc,Acme,See\n", ("id", "name")),
        ("id,name,product_name\na,F,Ay\nb,F,Bee\nc,F,See\n", ("id", "product_name")),
    ],
)
def test_which_columns_of_the_names_are_taken(tmp_path, text, titles):
    products, notes, path = named(tmp_path, text)
    assert products == ["Ay", "Bee", "See"]
    assert notes == (
        f"Names from '{path}': ids from the column '{titles[0]}', names from '{titles[1]}'.",
    )


def test_the_name_goes_with_the_title_of_the_product(tmp_path):
    orders = "order_id,Item_id\n1,a\n1,b\n"
    text = "Item_id,name of the shelf,product_name,item_name\na,F,x,Ay\nb,F,y,Bee\n"
    assert named(tmp_path, text, "Item_id", orders)[0] == ["Ay", "Bee"]


def test_ids_without_a_title(tmp_path):
    products, notes, path = named(tmp_path, ",name\na,Ay\nb,Bee\nc,See\n")
    assert products == ["Ay", "Bee", "See"]
    assert notes == (
        f"Names from '{path}': ids from the column number 1 (it has no title), names from 'name'.",
    )


@pytest.mark.parametrize(
    "text, of_id, of_name",
    [
        ("name,id\nAy,a\nBee,b\nSee,c\n", "name", "id"),  # ids and names the other way round
        ("id,name\n1.0,Ay\n2.0,Bee\n3.0,See\n", "id", "name"),  # ids written another way
        ("id,name\na,\nb, \nc,\n", "id", "name"),
    ],
)
def test_no_product_gets_a_name(tmp_path, text, of_id, of_name):
    with pytest.raises(Problem) as caught:
        named(tmp_path, text)
    words = str(caught.value)
    assert words.startswith("no product of the orders gets a name from '") and "\n" not in words
    assert f"with '{of_id}' taken as the column of the ids and '{of_name}' as the" in words


def test_some_products_get_no_name(tmp_path):
    products, notes, path = named(tmp_path, "id,name\na,Ay\nb,\n")
    assert products == ["Ay", "b", "c"]
    assert notes[1:] == (
        f"Warning: 2 of 3 products have no name in '{path}' and are shown by their id.",
    )
    _, notes, path = named(tmp_path, "id,name\na,Ay\nb,Bee\n")
    assert notes[1] == f"Warning: 1 of 3 products has no name in '{path}' and is shown by its id."
    orders = "order_id,product_id\n" + "".join(f"1,{i}\n" for i in range(3160))
    text = "id,name\n" + "".join(f"{i},n{i}\n" for i in range(3148))
    _, notes, path = named(tmp_path, text, orders=orders)
    assert notes[1].startswith("Warning: 12 of 3,160 products have no name in '")


def test_without_names_there_is_nothing_to_say(tmp_path):
    assert read(write(tmp_path, GOOD), "order_id", "product_id").notes == ()


def test_two_columns_called_like_the_product_in_the_names(tmp_path):
    with pytest.raises(Problem, match="two columns are called 'product_id'"):
        named(tmp_path, "product_id,product_id,name\na,a,Ay\n")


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
        ("order_id;product_id\n1;a\n", "are separated by semicolons; save it with commas"),
        ('\n"order_id";"product_id"\n"1";"a"\n', "are separated by semicolons; save it with"),
        ("order_id\tproduct_id\n1\ta\n", "are separated by tabs; save it with commas"),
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
        ('"id"\t"name"\n"a"\t"x"\n', "tabs"),
        (
            "id,brand_name,aisle_name\na,Acme,Fruit\n",
            "several columns with 'name' in the title (brand_name, aisle_name): call the one",
        ),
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
