const FORMULA_START = /^[\s\u0000-\u001f\u0085\ufeff]*[=+\-@＝＋－＠]/u;

function quoteCell(value: string): string {
  // Keep formula-like text literal. The TAB remains part of exported data,
  // matching the server CSV exports; never alter a stored/generated code.
  const text = /^[\t\r\n\u0000]/u.test(value) || FORMULA_START.test(value) ? `\t${value}` : value;
  return `"${text.replaceAll('"', '""')}"`;
}

export function serializeSpreadsheetCsv(rows: readonly (readonly string[])[]): string {
  return rows.map(row => `${row.map(quoteCell).join(",")}\r\n`).join("");
}
