"""Tests for bill_splitter.py. Run with:  python test_bill_splitter.py"""

import builtins
import bill_splitter as bs


def test_money():
    assert bs.to_cents("12.50") == 1250
    assert bs.to_cents("$1,000") == 100000
    assert bs.to_cents("0") == 0
    for bad in ["abc", "-5", ""]:
        try:
            bs.to_cents(bad)
            assert False, "should have failed: " + bad
        except ValueError:
            pass
    assert bs.fmt(5) == "$0.05"
    assert bs.fmt(1250) == "$12.50"


def test_distribute():
    assert bs.distribute(100, [1, 1, 1]) == [34, 33, 33]
    assert sum(bs.distribute(101, [3, 5, 7])) == 101
    assert bs.distribute(0, [1, 2]) == [0, 0]
    assert bs.distribute(10, [0, 0]) == [5, 5]
    assert bs.distribute(10, []) == []


def test_friend_validation():
    s = bs.new_session()
    assert bs.add_friend(s, "Ann")[0]
    assert not bs.add_friend(s, "ann")[0]      # duplicate, any case
    assert not bs.add_friend(s, "   ")[0]      # empty
    assert bs.add_friend(s, "  Bo  ")[1] == "Bo"
    assert s["friends"] == ["Ann", "Bo"]


def test_charges():
    assert bs.charge_amount(bs.parse_charge("10"), 1000) == 100
    assert bs.charge_amount(bs.parse_charge("10%"), 1000) == 100
    assert bs.charge_amount(bs.parse_charge("$5"), 1000) == 500
    assert bs.charge_amount(bs.parse_charge(""), 1000) == 0
    assert bs.charge_amount(bs.parse_charge("0"), 1000) == 0


def test_shared_item_and_proportional_tax():
    # Ann eats $20 alone, Bo eats $10 alone, pizza $12 shared by both.
    e = bs.new_expense("Dinner", bs.parse_charge("10"), bs.parse_charge("$6"))
    bs.add_item(e, "Steak", 2000, ["Ann"])
    bs.add_item(e, "Salad", 1000, ["Bo"])
    bs.add_item(e, "Pizza", 1200, ["Ann", "Bo"])
    r = bs.compute_expense(e)
    assert r["subtotal"] == 4200
    assert r["people"]["Ann"]["subtotal"] == 2600
    assert r["people"]["Bo"]["subtotal"] == 1600
    assert r["tax"] == 420
    assert r["tip"] == 600
    # Ann ordered more, so she pays more tax and tip
    assert r["people"]["Ann"]["tax"] > r["people"]["Bo"]["tax"]
    assert r["people"]["Ann"]["tip"] > r["people"]["Bo"]["tip"]
    # Everyone's shares add up exactly
    assert sum(p["total"] for p in r["people"].values()) == r["total"]


def test_uneven_split_of_cents():
    e = bs.new_expense("Snack", bs.parse_charge(""), bs.parse_charge(""))
    bs.add_item(e, "Fries", 100, ["A", "B", "C"])
    r = bs.compute_expense(e)
    assert sorted(p["total"] for p in r["people"].values()) == [33, 33, 34]


def test_edge_zero_tax_and_tip():
    e = bs.new_expense("Lunch", bs.parse_charge("0"), bs.parse_charge("0"))
    bs.add_item(e, "Sandwich", 800, ["Ann"])
    r = bs.compute_expense(e)
    assert r["tax"] == 0 and r["tip"] == 0 and r["total"] == 800


def test_edge_single_person_not_split():
    e = bs.new_expense("Solo", bs.parse_charge("8"), bs.parse_charge("15"))
    bs.add_item(e, "Ramen", 1500, ["Ann"])
    r = bs.compute_expense(e)
    assert list(r["people"]) == ["Ann"]
    assert r["people"]["Ann"]["total"] == r["total"]


def test_edge_free_item_and_empty_expense():
    e = bs.new_expense("Free", bs.parse_charge("10"), bs.parse_charge("$5"))
    bs.add_item(e, "Sample", 0, ["Ann", "Bo"])
    r = bs.compute_expense(e)
    assert sum(p["total"] for p in r["people"].values()) == r["total"]
    empty = bs.new_expense("None", bs.parse_charge(""), bs.parse_charge(""))
    assert bs.compute_expense(empty)["total"] == 0


def test_multiple_expenses_and_removal():
    s = bs.new_session()
    for n in ["Ann", "Bo"]:
        bs.add_friend(s, n)
    d = bs.new_expense("Dinner", bs.parse_charge("10"), bs.parse_charge("20"))
    bs.add_item(d, "Pasta", 2000, ["Ann", "Bo"])
    u = bs.new_expense("Uber", bs.parse_charge(""), bs.parse_charge("$2"))
    bs.add_item(u, "Ride", 1800, ["Ann"])
    bs.add_expense(s, d)
    bs.add_expense(s, u)
    owed, grand = bs.compute_session(s)
    assert grand == 2000 + 200 + 400 + 1800 + 200
    assert sum(owed.values()) == grand
    assert bs.remove_expense(s, 5) is None
    assert bs.remove_expense(s, 1)["name"] == "Uber"
    assert len(s["expenses"]) == 1
    assert bs.remove_item(d, 0)["name"] == "Pasta"
    assert bs.remove_item(d, 0) is None


def test_summary_text():
    s = bs.new_session()
    assert "No expenses" in bs.build_summary(s)
    bs.add_friend(s, "Ann")
    e = bs.new_expense("Dinner", bs.parse_charge("10"), bs.parse_charge("20"))
    bs.add_item(e, "Pasta", 2000, ["Ann"])
    bs.add_expense(s, e)
    text = bs.build_summary(s)
    assert "FINAL BILL" in text and "Ann" in text and "$26.00" in text
    assert "check passed" in text


def test_full_menu_run():
    """System test: feed a whole session through the real menu loop."""
    answers = iter([
        "1", "Ann", "1", "Bo", "1", "ann",       # add friends (last is a duplicate)
        "2", "Dinner", "10", "18",               # add expense
        "Pizza", "12", "",                       # shared by everyone
        "Salad", "8", "Bo",
        "",                                      # done adding items
        "2", "Uber", "", "$3", "Ride", "15", "Ann", "",
        "3", "1", "d", "20",                     # edit Dinner tip
        "4", "2",                                # remove Uber
        "5",                                     # show bill
        "7",                                     # quit
    ])
    outputs = []
    real_input, real_print = builtins.input, builtins.print
    builtins.input = lambda prompt="": next(answers)
    builtins.print = lambda *a, **k: outputs.append(" ".join(str(x) for x in a))
    try:
        bs.main()
    finally:
        builtins.input, builtins.print = real_input, real_print
    joined = "\n".join(outputs)
    assert "already added" in joined
    assert "Removed 'Uber'" in joined
    assert "FINAL BILL" in joined
    assert "Uber" not in joined.split("FINAL BILL")[1]


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print("All %d tests passed." % len(tests))
