from pathlib import Path

import pandas as pd
from fpdf import FPDF
from fpdf.fonts import FontFace

from excel_parser import calculate_members_dict, parse
from okra_constants import BIRTH_COLUMN, SORT_VALUES, WIJK_COLUMN

OUTPUT_FOLDER = Path.home() / "Downloads" / "wijken"
# Som = 190 mm: past binnen A4 staand met 10 mm zijmarges.
COLUMN_WIDTH = [22, 36, 44, 15, 24, 23, 12, 14]


def createPdf(input_path):
    """Leest de Excelgegevens en maakt een pdf per wijk."""
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    generateWijkenPdf(*parse(input_path))


def generateWijkenPdf(df, wijkverantwoordelijken_names):
    df = df.copy()

    df[WIJK_COLUMN] = df[WIJK_COLUMN].astype("int64")

    df[BIRTH_COLUMN] = pd.to_datetime(
        df[BIRTH_COLUMN],
        format="mixed",
        dayfirst=True,
    )

    for wijk in range(1, df[WIJK_COLUMN].max() + 1):
        wijk_df = df.loc[df[WIJK_COLUMN] == wijk].copy()

        if wijk_df.empty:
            continue

        wijk_df[BIRTH_COLUMN] = wijk_df[BIRTH_COLUMN].dt.strftime("%d-%m-%Y")
        wijk_df = wijk_df.fillna("/")
        wijk_df = wijk_df.sort_values(by=SORT_VALUES)

        output_path = OUTPUT_FOLDER / f"{wijk}.pdf"
        naam = wijkverantwoordelijken_names.get(wijk, "")

        # Als de naam in Excel leeg is, geven we een lege tekst door.
        if pd.isna(naam):
            naam = ""

        generate_wijk_pdf(wijk_df, wijk, output_path, naam)


def draw_summary_table(
    pdf: FPDF,
    x: float,
    y: float,
    widths: tuple[float, float],
    headers: tuple[str, str],
    rows: list[tuple[str, str]],
    row_h: float = 5.5,
) -> float:
    w_left, w_right = widths

    # Hoofding
    pdf.set_xy(x, y)
    pdf.set_fill_color(243, 244, 246)
    pdf.set_font("Helvetica", style="B", size=9)

    pdf.cell(
        w_left,
        row_h,
        headers[0],
        border=1,
        align="L",
        fill=True,
    )

    pdf.cell(
        w_right,
        row_h,
        headers[1],
        border=1,
        align="R",
        fill=True,
    )

    # Rijen
    current_y = y + row_h
    pdf.set_font("Helvetica", size=9)

    for label, value in rows:
        pdf.set_xy(x, current_y)

        pdf.cell(
            w_left,
            row_h,
            str(label),
            border=1,
            align="L",
        )

        pdf.cell(
            w_right,
            row_h,
            str(value),
            border=1,
            align="R",
        )

        current_y += row_h

    return current_y


def generate_wijk_pdf(df, wijk, output_path: Path, naam):
    member_dict = calculate_members_dict(df)

    booklets = member_dict.get("A1", 0) + member_dict.get("A3", 0) + member_dict.get("PWZC", 0)
    newspaper = booklets + member_dict.get("B1", 0)

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_margins(left=10, top=12, right=10)
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()

    # Titel
    pdf.set_font("Helvetica", style="B", size=15)

    pdf.cell(
        0,
        8,
        f"Wijk: {wijk}",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.set_font("Helvetica", style="BIU", size=11)

    pdf.cell(
        0,
        6.5,
        naam,
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.ln(3)

    # Twee compacte samenvattingstabellen naast elkaar.
    y_top = pdf.get_y()
    left_x = pdf.l_margin

    table_widths = (40, 20)
    gap = 10

    right_x = left_x + sum(table_widths) + gap

    y_after_a = draw_summary_table(
        pdf,
        x=left_x,
        y=y_top,
        widths=table_widths,
        headers=("Omschrijving", "Aantal"),
        rows=[
            ("Krantjes", newspaper),
            ("Boekjes", booklets),
        ],
    )

    y_after_b = draw_summary_table(
        pdf,
        x=right_x,
        y=y_top,
        widths=table_widths,
        headers=("Aantal leden", ""),
        rows=[
            (status, str(count))
            for status, count in member_dict.items()
        ],
    )

    # De ledenlijst begint onder de langste van de twee tabellen.
    pdf.set_xy(left_x, max(y_after_a, y_after_b) + 6)

    # Titel boven de ledenlijst
    pdf.set_font("Helvetica", style="B", size=12)
    pdf.cell(
        0,
        7,
        "Uw ledenlijst:",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(1.5)

    # Ledenlijst
    header_style = FontFace(
        emphasis="BOLD",
        fill_color=(243, 244, 246),
        color=(17, 17, 17),
    )

    headers = [
        "Geboorte datum",
        "Naam",
        "Adres",
        "Post code",
        "Gemeente",
        "Telefoon",
        WIJK_COLUMN,
        "Status",
    ]

    pdf.set_font("Helvetica", size=7.5)

    with pdf.table(
        headings_style=header_style,
        borders_layout="ALL",
        col_widths=COLUMN_WIDTH,
        line_height=4.5,
        padding=1.2,
    ) as table:
        header_row = table.row()

        for column_name in headers:
            header_row.cell(column_name, align="L")

        for values in df.values:
            row = table.row()

            for index, value in enumerate(values):
                text = "" if pd.isna(value) else str(value)
                align = "R" if index == 3 else "L"
                row.cell(text, align=align)

    pdf.ln(5)

    # Voettekst / legenda
    pdf.set_font("Helvetica", style="B", size=9)

    pdf.cell(
        0,
        5,
        "OKRA boekje voor de A1, A3 en PWZC leden",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.cell(
        0,
        5,
        "OKRA krantje voor A1, A3, PWZC en B1 leden",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.output(str(output_path))


if __name__ == "__main__":
    parse("./content/ledenlijst.xlsx")