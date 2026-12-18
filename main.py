from pathlib import Path
import pandas as pd
from fpdf import FPDF
from fpdf.fonts import FontFace

INPUT_PATH_CSV = Path("./content/ledenlijst_example.csv")
INPUT_PATH_EXCEL = Path("./content/ledenlijst.xlsx")
WIJK_COLUMN = "Wijk"
SORT_VALUES = ["Gemeente", "Adres"]
COUMNS_TO_DROP = ["Aansluitings datum", "Huwelijks datum"]
COLUMN_WIDTH = [18, 30, 35, 12, 20, 18, 10, 10]
ALLOWED_MEMBERSHIP_STATUS = ["A1", "A2", "A3", "B1", "B2", "PWZC"]
OUPUT_FOLDER = Path("./output/")


def main():
    OUPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    Path("./bin/csv").mkdir(parents=True, exist_ok=True)

    readExcel()
    df = cleanRawCsv(INPUT_PATH_CSV)
    parseCSV(df)


def readExcel():
    df = pd.read_excel(INPUT_PATH_EXCEL)
    df.to_csv(INPUT_PATH_CSV, index=False, encoding="utf-8-sig", sep=";")


def cleanRawCsv(inputPath):
    df = pd.read_csv(inputPath, delimiter=";", dtype=str, index_col=False)
    df = df.iloc[:, 2:12]
    df = df.drop(columns=COUMNS_TO_DROP)
    df.to_csv("./bin/csv/intermediate.csv", index=False)
    return df


def parseCSV(df):
    df[WIJK_COLUMN] = df[WIJK_COLUMN].astype("int64")
    df_copy = df.copy(deep=True)

    for wijk in range(1, df[WIJK_COLUMN].max() + 1):
        df_copy = df_copy.where(df_copy[WIJK_COLUMN] == wijk)

        if df_copy.isna().all(axis=1).any():
            df_copy = df_copy.dropna(how="all")

        if df_copy.size == 0:
            df_copy = df.copy(deep=True)
            continue

        df_copy = df_copy.fillna("/")
        df_copy = df_copy.sort_values(by=SORT_VALUES)
        df_copy.to_csv(f"./bin/csv/ledenlijst_{int(wijk)}.csv", index=False)

        generateWijkPdf(df_copy, int(wijk), OUPUT_FOLDER / f"{int(wijk)}.pdf")
        df_copy = df.copy(deep=True)


def calculateMembersDict(df):
    status_column = df.iloc[:, -1]
    member_dict = {status: 0 for status in ALLOWED_MEMBERSHIP_STATUS}
    for status in status_column:
        if status in member_dict:
            member_dict[status] += 1
    return member_dict


def draw_summary_table(
    pdf: FPDF,
    x: float,
    y: float,
    widths: tuple[float, float],
    headers: tuple[str, str],
    rows: list[tuple[str, str]],
    row_h: float = 6.0,
) -> float:
    w_left, w_right = widths

    # Header
    pdf.set_xy(x, y)
    pdf.set_fill_color(243, 244, 246)
    pdf.set_font("Helvetica", style="B", size=9.5)
    pdf.cell(w_left, row_h, headers[0], border=1, align="L", fill=True)
    pdf.cell(w_right, row_h, headers[1], border=1, align="R", fill=True)

    # Rijen
    cur_y = y + row_h
    pdf.set_font("Helvetica", size=9.5)
    for label, value in rows:
        pdf.set_xy(x, cur_y)
        pdf.cell(w_left, row_h, str(label), border=1, align="L")
        pdf.cell(w_right, row_h, str(value), border=1, align="R")
        cur_y += row_h

    return cur_y


def generateWijkPdf(df, wijk, output_path: Path):
    member_dict = calculateMembersDict(df)
    booklets = member_dict.get("A1", 0) + member_dict.get("A3", 0)
    newspaper = booklets + member_dict.get("B1", 0)

    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()

    # Titel
    pdf.set_font("Helvetica", style="B", size=16)
    pdf.cell(0, 9, f"Wijk: {wijk}", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", style="BIU", size=12)
    pdf.cell(0, 7, "TODO NAME", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Twee aparte samenvattingstabellen naast elkaar: [Tabel A]     [Tabel B]
    y_top = pdf.get_y()
    left_x = pdf.l_margin
    table_widths = (65, 25)  # totaal 90 mm
    gap = 16
    right_x = left_x + sum(table_widths) + gap

    y_after_a = draw_summary_table(
        pdf,
        x=left_x,
        y=y_top,
        widths=table_widths,
        headers=("Omschrijving", "Aantal"),
        rows=[("krantjes", newspaper), ("Boekjes", booklets)],
    )

    y_after_b = draw_summary_table(
        pdf,
        x=right_x,
        y=y_top,
        widths=table_widths,
        headers=("Aantal leden", ""),
        rows=[(status, str(count)) for status, count in member_dict.items()],
    )

    pdf.set_xy(left_x, max(y_after_a, y_after_b) + 7)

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
        "Wijk",
        "status",
    ]
    pdf.set_font("Helvetica", size=8.5)
    with pdf.table(
        headings_style=header_style,
        borders_layout="ALL",
        col_widths=COLUMN_WIDTH,
        line_height=5,
        padding=1.5,
    ) as table:
        hdr = table.row()
        for col_name in headers:
            hdr.cell(col_name, align="L")

        for values in df.values:
            row = table.row()
            for val in values:
                text = "" if pd.isna(val) else str(val)
                row.cell(text, align="L")

    pdf.ln(6)

    # Voettekst / legenda
    pdf.set_font("Helvetica", style="B", size=9.5)
    pdf.cell(0, 5.5, "OKRA boekje voor de A1 en A3 leden", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 5.5, "OKRA krantje voor A1, A3 en B1 leden", new_x="LMARGIN", new_y="NEXT")

    pdf.output(str(output_path))


if __name__ == "__main__":
    main()
