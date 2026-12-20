# Bill Splitter

A Python command-line tool that splits shared expenses (dinner, Uber, etc.) among friends. Users enter participants, items, prices, tax, and tip, and specify who shared each item. The program prints and saves a final breakdown showing what each person owes, with tax and tip allocated proportionally to what they ordered.

## Features
- Item-level expense splitting across any subset of participants
- Proportional tax and tip calculation
- Prints a formatted summary to the terminal and saves results to `final_bill.txt`
- Includes unit tests (`test_bill_splitter.py`)

## How to Run
```bash
python3 bill_splitter.py
```

## Running Tests
```bash
python3 test_bill_splitter.py
```

## Files
- `bill_splitter.py` — Main program
- `test_bill_splitter.py` — Unit tests
- `final_bill.txt` — Sample saved output
