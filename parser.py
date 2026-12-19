from pathlib import Path
import pandas as pd
from fpdf import FPDF
from fpdf.fonts import FontFace

OUTPUT_FOLDER = Path.home() / "Downloads" / "wijken"
WIJK_COLUMN = "Wijk"
BIRTH_COLUMN = "Geboorte datum"
WIJKVERANTWOORDELIJKEN_YEAR = "sinds jaar"
SORT_VALUES = ["Gemeente", "Adres"]
COLUMNS_TO_DROP = ["Aansluitings datum", "Huwelijks datum"]
COLUMNS_RELEVANT_TO_WIJKVERANTWOORDELIJKE =  ["naam", WIJKVERANTWOORDELIJKEN_YEAR, WIJK_COLUMN.lower()]
# Som = 190 mm: past binnen A4 staand met 10 mm zijmarges.
COLUMN_WIDTH = [22, 36, 44, 15, 24, 23, 12, 14]
ALLOWED_MEMBERSHIP_STATUS = ["A1", "A2", "A3", "B1", "B2", "PWZC"]
FUNCTIE_LEDEN_SHEET_NAME = "FunctieLeden"
TITLE_ABOVE_TABLE_WIJKVERANTWOORDELIJKEN = "Wijkverantwoordelijken"
WIJKVERANTWOORDELIJKEN_NAMES = dict()

def parse(input_path):
    """Leest de gekozen ledenlijst en maakt een pdf per wijk."""
    input_path = Path(input_path)
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

    df = read_excel(input_path)
    df = clean_data(df)
    df_names = read_and_clean_excel(input_path)
    parse_csv(df)


def read_excel(input_path):
    # Voorloopnullen blijven behouden als ze in Excel als tekst zijn opgeslagen.
    return pd.read_excel(input_path, dtype=str)


def clean_data(df):
    df = df.iloc[:, 2:12].copy()
    df = df.drop(columns=COLUMNS_TO_DROP)
    return df

def read_and_clean_excel(input_path):
    df_raw = pd.read_excel(input_path, dtype=str, sheet_name=FUNCTIE_LEDEN_SHEET_NAME, header=None)
    df_wijkverantwoordelijke = getWijkVerantwoordelijkeDF(df_raw)
    generateWijkVerantwoordelijkeNames(df_wijkverantwoordelijke)


def getWijkVerantwoordelijkeDF(df_raw):
    start_idx = df_raw[df_raw[0].str.contains(TITLE_ABOVE_TABLE_WIJKVERANTWOORDELIJKEN, case=False, na=False)].index[0]
    header_idx = df_raw.loc[start_idx + 1:].dropna(how="all").index[0]
    na_header = df_raw.loc[header_idx + 1:]
    lege_rijen = na_header[na_header.isna().all(axis=1)]
    end_idx = lege_rijen.index[0] if not lege_rijen.empty else len(df_raw)
    df_wijk = df_raw.loc[header_idx + 1 : end_idx - 1].copy()
    df_wijk.columns = df_raw.loc[header_idx].str.strip()
    return df_wijk.reset_index(drop=True)

def generateWijkVerantwoordelijkeNames(df):
    global WIJKVERANTWOORDELIJKEN_NAMES
    df = createDubbelRecordIfMoreWijken(df)
    df_temp = df[COLUMNS_RELEVANT_TO_WIJKVERANTWOORDELIJKE].copy()
    df_temp[WIJKVERANTWOORDELIJKEN_YEAR] = pd.to_numeric(df_temp[WIJKVERANTWOORDELIJKEN_YEAR], errors="coerce")
    df_temp = df_temp.sort_values(by=WIJKVERANTWOORDELIJKEN_YEAR, ascending=True, na_position="first")
    WIJKVERANTWOORDELIJKEN_NAMES = dict(zip(df_temp[WIJK_COLUMN.lower()], df_temp["naam"]))

def createDubbelRecordIfMoreWijken(df):
    # 1. Splits op '+' (met eventuele spaties ervoor of erna) en klap uit naar aparte rijen
    df[WIJK_COLUMN.lower()] = (
        df[WIJK_COLUMN.lower()]
        .fillna("")
        .str.split(r"\s*\+\s*", regex=True)
    )

    df = df.explode(WIJK_COLUMN.lower(), ignore_index=True)

    # 2. Schoon spaties op en verwijder eventueel lege wijk-rijen
    df[WIJK_COLUMN.lower()] = df[WIJK_COLUMN.lower()].str.strip()
    return df[df[WIJK_COLUMN.lower()] != ""].reset_index(drop=True)
    
def parse_csv(df):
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
        generate_wijk_pdf(wijk_df, wijk, output_path)


def calculate_members_dict(df):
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


def generate_wijk_pdf(df, wijk, output_path: Path):
    member_dict = calculate_members_dict(df)

    booklets = member_dict.get("A1", 0) + member_dict.get("A3", 0)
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
    naam = WIJKVERANTWOORDELIJKEN_NAMES.get(str(wijk))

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
            ("krantjes", newspaper),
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
        "status",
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
        "OKRA boekje voor de A1 en A3 leden",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.cell(
        0,
        5,
        "OKRA krantje voor A1, A3 en B1 leden",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.output(str(output_path))


if __name__ == "__main__":
    parse("./content/ledenlijst.xlsx")