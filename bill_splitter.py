"""
Bill Splitter - 15-110 Final Project

INPUT : friends, expenses (items, prices, who shared each item), tax and tip,
        typed in through a text menu.
OUTPUT: a final "bill" summary printed on screen and saved to a .txt file that
        shows what each person bought, their share of tax/tip, and what they owe.

All money is stored as integer cents so we never get floating point errors.

Data layout (feature 1 - dictionaries):
    session = {"friends": [names],
               "expenses": [expense, ...]}
    expense = {"name": "Dinner",
               "items": [{"name": "Pizza", "price": 1200, "people": ["Ann", "Bo"]}],
               "tax": {"kind": "percent", "value": "8"},
               "tip": {"kind": "flat",    "value": 500}}
"""

from decimal import Decimal, ROUND_HALF_UP, InvalidOperation


# ----------------------------------------------------------------------
# Money helpers
# ----------------------------------------------------------------------

def to_cents(text):
    """'12.50' or '$12.50' -> 1250. Raises ValueError for bad/negative input."""
    cleaned = str(text).strip().replace("$", "").replace(",", "")
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        raise ValueError("not a number")
    if value < 0:
        raise ValueError("cannot be negative")
    return int((value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def fmt(cents):
    """1250 -> '$12.50'"""
    return "$%d.%02d" % (cents // 100, cents % 100)


def parse_charge(text):
    """
    Turn tax/tip input into a charge dict.
      '8' or '8%'  -> percent of the subtotal
      '$5'         -> flat dollar amount
      ''  or '0'   -> zero
    """
    text = text.strip()
    if text == "":
        return {"kind": "flat", "value": 0}
    if text.startswith("$"):
        return {"kind": "flat", "value": to_cents(text)}
    text = text.replace("%", "")
    value = Decimal(text)  # may raise InvalidOperation
    if value < 0:
        raise ValueError("cannot be negative")
    return {"kind": "percent", "value": str(value)}


def charge_amount(charge, base_cents):
    """How many cents does this tax/tip charge come to?"""
    if charge["kind"] == "flat":
        return charge["value"]
    amount = Decimal(base_cents) * Decimal(charge["value"]) / 100
    return int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def distribute(total, weights):
    """
    Split `total` cents in proportion to `weights` so the pieces add up to
    exactly `total` (largest-remainder method).
    If every weight is 0, split evenly.
    """
    n = len(weights)
    if n == 0:
        return []
    weight_sum = sum(weights)
    if weight_sum == 0:
        weights = [1] * n
        weight_sum = n
    shares = [total * w // weight_sum for w in weights]
    remainders = [(total * w % weight_sum, i) for i, w in enumerate(weights)]
    leftover = total - sum(shares)
    for _, i in sorted(remainders, key=lambda r: (-r[0], r[1]))[:leftover]:
        shares[i] += 1
    return shares


# ----------------------------------------------------------------------
# Feature 2: friends (validation)
# ----------------------------------------------------------------------

def validate_friend(name, friends):
    """Return (True, cleaned_name) or (False, reason)."""
    cleaned = " ".join(name.split())
    if cleaned == "":
        return False, "Name cannot be empty."
    for existing in friends:
        if existing.lower() == cleaned.lower():
            return False, "%s is already added." % existing
    return True, cleaned


def add_friend(session, name):
    ok, result = validate_friend(name, session["friends"])
    if ok:
        session["friends"].append(result)
    return ok, result


# ----------------------------------------------------------------------
# Expenses (features 8 and 9)
# ----------------------------------------------------------------------

def new_session():
    return {"friends": [], "expenses": []}


def new_expense(name, tax, tip):
    return {"name": name, "items": [], "tax": tax, "tip": tip}


def add_item(expense, name, price_cents, people):
    """Feature 8: an item can be assigned to any subset of people."""
    expense["items"].append({"name": name, "price": price_cents, "people": list(people)})


def remove_item(expense, index):
    if 0 <= index < len(expense["items"]):
        return expense["items"].pop(index)
    return None


def add_expense(session, expense):
    """Feature 9: log many expenses (uber, dinner, ...) in one session."""
    session["expenses"].append(expense)


def remove_expense(session, index):
    if 0 <= index < len(session["expenses"]):
        return session["expenses"].pop(index)
    return None


# ----------------------------------------------------------------------
# Features 3 + 6: totals, with tax and tip based on what each person ordered
# ----------------------------------------------------------------------

def compute_expense(expense):
    """
    Returns {"subtotal", "tax", "tip", "total", "people": {name: {...}}}.
    Each shared item is split evenly among the people on it. Tax and tip are
    then divided in proportion to each person's own subtotal.
    """
    subtotals = {}
    for item in expense["items"]:
        shares = distribute(item["price"], [1] * len(item["people"]))
        for person, share in zip(item["people"], shares):
            subtotals[person] = subtotals.get(person, 0) + share

    people = sorted(subtotals)
    subtotal_all = sum(subtotals.values())
    tax_total = charge_amount(expense["tax"], subtotal_all)
    tip_total = charge_amount(expense["tip"], subtotal_all)

    weights = [subtotals[p] for p in people]
    taxes = distribute(tax_total, weights)
    tips = distribute(tip_total, weights)

    per_person = {}
    for i, person in enumerate(people):
        per_person[person] = {
            "subtotal": subtotals[person],
            "tax": taxes[i],
            "tip": tips[i],
            "total": subtotals[person] + taxes[i] + tips[i],
        }
    return {
        "subtotal": subtotal_all,
        "tax": tax_total,
        "tip": tip_total,
        "total": subtotal_all + tax_total + tip_total,
        "people": per_person,
    }


def compute_session(session):
    """Combine every expense: how much does each person owe overall?"""
    owed = {friend: 0 for friend in session["friends"]}
    grand_total = 0
    for expense in session["expenses"]:
        result = compute_expense(expense)
        grand_total += result["total"]
        for person, numbers in result["people"].items():
            owed[person] = owed.get(person, 0) + numbers["total"]
    return owed, grand_total


# ----------------------------------------------------------------------
# Features 4 + 5: the final bill
# ----------------------------------------------------------------------

def build_summary(session):
    """Build the final bill as one string (this is the project's main output)."""
    lines = []
    bar = "=" * 52
    lines.append(bar)
    lines.append("FINAL BILL".center(52))
    lines.append(bar)

    if not session["expenses"]:
        lines.append("No expenses entered yet.")
        return "\n".join(lines)

    for expense in session["expenses"]:
        result = compute_expense(expense)
        count = len(result["people"])
        lines.append("")
        lines.append("%s  (split among %d %s)" %
                     (expense["name"], count, "person" if count == 1 else "people"))
        lines.append("-" * 52)
        for item in expense["items"]:
            lines.append("  %-18s %9s   %s" %
                         (item["name"], fmt(item["price"]), ", ".join(item["people"])))
        lines.append("  Subtotal: %s   Tax: %s   Tip: %s" %
                     (fmt(result["subtotal"]), fmt(result["tax"]), fmt(result["tip"])))
        lines.append("  Expense total: %s" % fmt(result["total"]))
        lines.append("  Who owes what for this expense:")
        for person, n in result["people"].items():
            lines.append("    %-12s %s + tax %s + tip %s = %s" %
                         (person, fmt(n["subtotal"]), fmt(n["tax"]), fmt(n["tip"]), fmt(n["total"])))

    owed, grand_total = compute_session(session)
    lines.append("")
    lines.append(bar)
    lines.append("TOTAL OWED BY EACH PERSON")
    lines.append(bar)
    for person in sorted(owed):
        lines.append("  %-20s %s" % (person, fmt(owed[person])))
    lines.append("-" * 52)
    lines.append("  %-20s %s" % ("GRAND TOTAL", fmt(grand_total)))
    # Feature 4: sanity check that the function works.
    if sum(owed.values()) == grand_total:
        lines.append("  (check passed: individual totals add up to the bill)")
    else:
        lines.append("  (WARNING: individual totals do not match the bill!)")
    return "\n".join(lines)


def save_summary(text, filename="final_bill.txt"):
    with open(filename, "w") as f:
        f.write(text + "\n")
    return filename


# ----------------------------------------------------------------------
# Feature 10: menu loop (all the input/print code lives here)
# ----------------------------------------------------------------------

def ask_money(prompt):
    while True:
        try:
            return to_cents(input(prompt))
        except ValueError as e:
            print("  Invalid amount (%s). Example: 12.50" % e)


def ask_charge(prompt):
    while True:
        try:
            return parse_charge(input(prompt))
        except (ValueError, InvalidOperation):
            print("  Enter a percent like 8 or 8%, a dollar amount like $5, or leave blank for none.")


def ask_people(friends):
    """Ask who shares an item. Blank = everyone."""
    while True:
        text = input("  Who shared it? (names separated by commas, blank = everyone): ")
        if text.strip() == "":
            return list(friends)
        chosen = []
        bad = []
        lookup = {f.lower(): f for f in friends}
        for part in text.split(","):
            key = " ".join(part.split()).lower()
            if key in lookup:
                if lookup[key] not in chosen:
                    chosen.append(lookup[key])
            elif key != "":
                bad.append(part.strip())
        if bad or not chosen:
            print("  Unknown name(s): %s. Friends: %s" % (", ".join(bad) or "none", ", ".join(friends)))
        else:
            return chosen


def choose_expense(session, action):
    if not session["expenses"]:
        print("  No expenses yet.")
        return None
    for i, e in enumerate(session["expenses"], 1):
        print("  %d) %s" % (i, e["name"]))
    text = input("  Which expense to %s? " % action).strip()
    if text.isdigit() and 1 <= int(text) <= len(session["expenses"]):
        return int(text) - 1
    print("  Invalid choice.")
    return None


def menu_add_friend(session):
    name = input("Friend's name: ")
    ok, result = add_friend(session, name)
    print(("  Added %s." % result) if ok else ("  " + result))


def menu_add_expense(session):
    if not session["friends"]:
        print("  Add at least one friend first.")
        return
    name = input("Expense name (e.g. Dinner, Uber): ").strip() or "Expense"
    tax = ask_charge("Tax (8, $4.50, or blank): ")
    tip = ask_charge("Tip (18, $5, or blank): ")
    expense = new_expense(name, tax, tip)
    print("Add items. Leave the item name blank when done.")
    while True:
        item_name = input("Item name: ").strip()
        if item_name == "":
            break
        price = ask_money("  Price: ")
        people = ask_people(session["friends"])
        add_item(expense, item_name, price, people)
    if expense["items"]:
        add_expense(session, expense)
        print("  Saved '%s'." % name)
    else:
        print("  No items entered; expense not saved.")


def menu_edit_expense(session):
    index = choose_expense(session, "edit")
    if index is None:
        return
    expense = session["expenses"][index]
    print("  a) add item  b) remove item  c) change tax  d) change tip")
    choice = input("  Choice: ").strip().lower()
    if choice == "a":
        item_name = input("  Item name: ").strip()
        if item_name:
            add_item(expense, item_name, ask_money("  Price: "), ask_people(session["friends"]))
    elif choice == "b":
        for i, it in enumerate(expense["items"], 1):
            print("   %d) %s %s" % (i, it["name"], fmt(it["price"])))
        n = input("  Item number to remove: ").strip()
        if n.isdigit() and remove_item(expense, int(n) - 1):
            print("  Removed.")
        else:
            print("  Invalid item number.")
    elif choice == "c":
        expense["tax"] = ask_charge("  New tax: ")
    elif choice == "d":
        expense["tip"] = ask_charge("  New tip: ")
    else:
        print("  Invalid choice.")


def menu_remove_expense(session):
    index = choose_expense(session, "remove")
    if index is not None:
        removed = remove_expense(session, index)
        print("  Removed '%s'." % removed["name"])


def main():
    session = new_session()
    print("Welcome to Bill Splitter!")
    while True:
        print("\n1) Add friend   2) Add expense   3) Edit expense")
        print("4) Remove expense   5) Show final bill   6) Save final bill   7) Quit")
        choice = input("Choose: ").strip()
        if choice == "1":
            menu_add_friend(session)
        elif choice == "2":
            menu_add_expense(session)
        elif choice == "3":
            menu_edit_expense(session)
        elif choice == "4":
            menu_remove_expense(session)
        elif choice == "5":
            print(build_summary(session))
        elif choice == "6":
            print("  Saved to " + save_summary(build_summary(session)))
        elif choice == "7":
            print(build_summary(session))
            save_summary(build_summary(session))
            print("Final bill saved to final_bill.txt. Bye!")
            break
        else:
            print("  Please enter 1-7.")


if __name__ == "__main__":
    main()
