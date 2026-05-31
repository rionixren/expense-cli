import csv
import os
from pathlib import Path
from datetime import datetime
from dateutil import parser as dateparser


# Common bank CSV formats (date_col, desc_col, amount_col, date_format, skip_rows, negate)
KNOWN_FORMATS = {
    "generic": {
        "date_col": 0,
        "desc_col": 1,
        "amount_col": 2,
        "date_format": "%Y-%m-%d",
        "skip_rows": 1,
        "amount_negate": False,
    },
    "chase": {
        "date_col": 1,
        "desc_col": 2,
        "amount_col": 5,
        "date_format": "%m/%d/%Y",
        "skip_rows": 1,
        "amount_negate": True,
    },
    "bofa": {
        "date_col": 0,
        "desc_col": 2,
        "amount_col": 3,
        "date_format": "%m/%d/%Y",
        "skip_rows": 1,
        "amount_negate": False,
    },
}


def detect_format(filepath):
    """Try to detect the CSV format by reading the header."""
    with open(filepath, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader, None)

    if not header:
        return "generic"

    header_lower = [h.lower().strip() for h in header]

    # Chase format
    if "posting date" in header_lower and "description" in header_lower:
        return "chase"

    # Bank of America
    if "reference number" in header_lower:
        return "bofa"

    return "generic"


def parse_csv(filepath, format_name=None, bank_config=None):
    """Parse a CSV file and return list of (date, description, amount) tuples."""
    if bank_config:
        fmt = bank_config
    else:
        if not format_name:
            format_name = detect_format(filepath)
        fmt = KNOWN_FORMATS.get(format_name, KNOWN_FORMATS["generic"])

    transactions = []
    with open(filepath, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)

        # Skip header rows
        for _ in range(fmt.get("skip_rows", 1)):
            next(reader, None)

        for row in reader:
            if not row or len(row) <= max(fmt["date_col"], fmt["desc_col"], fmt["amount_col"]):
                continue

            try:
                date_str = row[fmt["date_col"]].strip()
                description = row[fmt["desc_col"]].strip()
                amount_str = row[fmt["amount_col"]].strip().replace(",", "").replace("$", "")

                if not amount_str or not date_str:
                    continue

                # Parse date
                try:
                    date = datetime.strptime(date_str, fmt.get("date_format", "%Y-%m-%d"))
                except ValueError:
                    date = dateparser.parse(date_str)

                if not date:
                    continue

                amount = float(amount_str)
                if fmt.get("amount_negate"):
                    amount = -amount

                transactions.append({
                    "date": date.strftime("%Y-%m-%d"),
                    "description": description,
                    "amount": round(amount, 2),
                })
            except (ValueError, IndexError):
                continue

    return transactions
