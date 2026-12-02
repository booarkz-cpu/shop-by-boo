"""Text cells for CSV files intended for viewing in spreadsheet applications."""

import re

_FORMULA_START = re.compile(r"^[\s\x00-\x1f\ufeff]*[=+\-@＝＋－＠]")


def spreadsheet_cell(value: object) -> object:
    """Keep formula-like text literal; callers must use csv.QUOTE_ALL.

    A TAB inside a quoted field is the Excel-oriented mitigation described by
    https://community.owasp.org/attacks/CSV_Injection. It remains part of the
    exported data, and other spreadsheet import modes need their own checks.
    Preserve typed numbers and ordinary text; never change the stored value.
    """
    if isinstance(value, str) and (
        value.startswith(("\t", "\r", "\n", "\0")) or _FORMULA_START.match(value)
    ):
        return "\t" + value
    return value
