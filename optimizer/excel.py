"""The Excel version. The formulas are live, so changing a share updates everything."""
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .config import CRISES, FUNDS, PORTFOLIO, RULES

FONT, BLUE, GREEN = "Arial", "0000FF", "008000"
HEAD, INPUT = PatternFill("solid", fgColor="E8EEF7"), PatternFill("solid", fgColor="FFFF00")
PCT, USD = "0.0%", "$#,##0;($#,##0);-"


def write(path, mu, cov, prices, curve, start: int) -> None:
    book = Workbook()
    split, est, front, bad = book.active, *(book.create_sheet(n) for n in ("Estimates", "Frontier", "Crises"))
    split.title = "Portfolio"
    names, n = list(FUNDS.values()), len(FUNDS)
    first, last = 7, 6 + n

    def put(sheet, ref, value, fmt=None, bold=False, color="000000", fill=None):
        cell = sheet[ref]
        cell.value, cell.font = value, Font(name=FONT, size=10, bold=bold, color=color)
        if fmt:
            cell.number_format = fmt
        if fill:
            cell.fill = fill

    def header(sheet, row, labels):
        for i, label in enumerate(labels, 1):
            put(sheet, f"{get_column_letter(i)}{row}", label, bold=True, fill=HEAD)
            sheet.cell(row, i).alignment = Alignment(wrap_text=True, vertical="top")

    # Estimates: growth and covariance, the two inputs to the math.
    put(est, "A1", "Estimates from monthly prices (Yahoo Finance)", bold=True)
    put(est, "A2", "Growth is the past average pulled halfway toward the average of the risky funds (cash is left alone). Covariance is per year.")
    header(est, 4, ["Fund", "Expected growth", *names])
    for i, name in enumerate(names):
        row = 5 + i
        put(est, f"A{row}", name)
        put(est, f"B{row}", float(mu.iloc[i]), "0.00%", color=BLUE)
        for j in range(n):
            put(est, f"{get_column_letter(3 + j)}{row}", float(cov.iloc[i, j]), "0.000000", color=BLUE)

    # Crises: what each fund did.
    put(bad, "A1", "What each fund did in past crises", bold=True)
    header(bad, 3, ["Crisis", "From (month-end)", "To (month-end)", *names])
    for i, (crisis, (a, b)) in enumerate(CRISES.items()):
        row = 4 + i
        for col, value in zip("ABC", (crisis, a, b)):
            put(bad, f"{col}{row}", value)
        change = prices.loc[b].iloc[-1] / prices.loc[a].iloc[-1] - 1
        for j in range(n):
            put(bad, f"{get_column_letter(4 + j)}{row}", float(change.iloc[j]), PCT, color=BLUE)

    # Portfolio: the sheet to play with.
    put(split, "A1", "Split the $100 million", bold=True)
    put(split, "A2", "Change the yellow cells. Example: 0.25 means 25%. They must add up to 100%.")
    put(split, "A4", "Amount to invest")
    put(split, "B4", PORTFOLIO, USD, color=BLUE)
    header(split, 6, ["Fund", "Share", "Dollars", "Smallest allowed", "Largest allowed", "Rule check", "Bumpiness part"])
    for i, (name, (low, high)) in enumerate(zip(names, RULES.values())):
        row, col = first + i, get_column_letter(3 + i)
        put(split, f"A{row}", name)
        put(split, f"B{row}", round(float(curve[start]["weights"][i]), 4), PCT, color=BLUE, fill=INPUT)
        put(split, f"C{row}", f"=B{row}*$B$4", USD)
        put(split, f"D{row}", low, PCT, color=BLUE)
        put(split, f"E{row}", high, PCT, color=BLUE)
        put(split, f"F{row}", f'=IF(AND(B{row}>=D{row}-0.0001,B{row}<=E{row}+0.0001),"OK","Breaks rule")')
        # Covariance is symmetric, so a column works as well as a row.
        put(split, f"G{row}", f"=B{row}*SUMPRODUCT($B${first}:$B${last},Estimates!{col}$5:{col}${4 + n})", "0.000000", color=GREEN)
    total = last + 1
    put(split, f"A{total}", "Total", bold=True)
    put(split, f"B{total}", f"=SUM(B{first}:B{last})", PCT, bold=True)
    put(split, f"C{total}", f"=SUM(C{first}:C{last})", USD, bold=True)
    put(split, f"F{total}", f'=IF(ABS(B{total}-1)<0.001,"OK","Must be 100%")', bold=True)
    r = total + 2
    put(split, f"A{r}", "Expected growth per year")
    put(split, f"B{r}", f"=SUMPRODUCT(B{first}:B{last},Estimates!B5:B{4 + n})", "0.0%", color=GREEN)
    put(split, f"A{r + 1}", "Bumpiness (volatility) per year")
    put(split, f"B{r + 1}", f"=SQRT(SUM(G{first}:G{last}))", "0.0%")
    header(split, r + 3, ["If this happened again", "Change", "Dollars"])
    end = get_column_letter(3 + n)
    for i in range(len(CRISES)):
        row = r + 4 + i
        put(split, f"A{row}", f"=Crises!A{4 + i}", color=GREEN)
        # SUMPRODUCT needs matching shapes, so add the six pieces one by one.
        pieces = "+".join(f"B{first + j}*Crises!{get_column_letter(4 + j)}{4 + i}" for j in range(n))
        put(split, f"B{row}", f"={pieces}", PCT, color=GREEN)
        put(split, f"C{row}", f"=B{row}*$B$4", USD)
    red = Font(color="FF0000", bold=True)
    for text in ('"Breaks rule"', '"Must be 100%"'):
        split.conditional_formatting.add(f"F{first}:F{total}", CellIsRule(operator="equal", formula=[text], font=red))

    # Frontier: every slider position on the website.
    put(front, "A1", "Best split at each risk level (same as the website slider)", bold=True)
    header(front, 3, ["Level", "Expected growth", "Bumpiness", *names])
    for i, point in enumerate(curve):
        row = 4 + i
        put(front, f"A{row}", i + 1)
        put(front, f"B{row}", point["growth"], "0.0%")
        put(front, f"C{row}", point["bumpiness"], "0.0%")
        for j, share in enumerate(point["weights"]):
            put(front, f"{get_column_letter(4 + j)}{row}", share, PCT)

    for sheet in book:
        sheet.sheet_view.showGridLines = False
        for i in range(1, 12):
            sheet.column_dimensions[get_column_letter(i)].width = 32 if i == 1 else 16
    for sheet, cell in ((est, "B5"), (front, "B4"), (bad, "B4")):
        sheet.freeze_panes = cell
    book.calculation.fullCalcOnLoad = True
    book.save(path)
