from pathlib import Path

import pandas as pd

from okra_constants import *


def parse(input_path):
    input_path = Path(input_path)
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    df = read_excel(input_path)
    df = clean_data(df)
    wijkverantwoordelijken_names = read_and_clean_excel(input_path)
    return (df, wijkverantwoordelijken_names)

def read_excel(input_path, sheet_name=0, header=0):
    # Voorloopnullen blijven behouden als ze in Excel als tekst zijn opgeslagen.
    return pd.read_excel(input_path, dtype=str, sheet_name=sheet_name, header=header)


def clean_data(df):
    df = df.iloc[:, 2:12].copy()
    df = df.drop(columns=COLUMNS_TO_DROP)
    return df


def read_and_clean_excel(input_path):
    df_raw = pd.read_excel(
        input_path,
        dtype=str,
        sheet_name=FUNCTIE_LEDEN_SHEET_NAME,
        header=None,
    )
    df_wijkverantwoordelijke = getWijkVerantwoordelijkeDF(df_raw)
    return generateWijkVerantwoordelijkeNames(df_wijkverantwoordelijke)


def getWijkVerantwoordelijkeDF(df_raw):
    start_idx = df_raw[
        df_raw[0].str.contains(
            TITLE_ABOVE_TABLE_WIJKVERANTWOORDELIJKEN,
            case=False,
            na=False,
        )
    ].index[0]

    header_idx = df_raw.loc[start_idx + 1:].dropna(how="all").index[0]

    na_header = df_raw.loc[header_idx + 1:]
    lege_rijen = na_header[na_header.isna().all(axis=1)]

    end_idx = lege_rijen.index[0] if not lege_rijen.empty else len(df_raw)

    df_wijk = df_raw.loc[header_idx + 1:end_idx - 1].copy()
    df_wijk.columns = df_raw.loc[header_idx].str.strip()

    return df_wijk.reset_index(drop=True)


def generateWijkVerantwoordelijkeNames(df):
    df = createDubbelRecordIfMoreWijken(df)
    df_temp = df[COLUMNS_RELEVANT_TO_WIJKVERANTWOORDELIJKE].copy()
    df_temp = getCurrentWijkVerantwoordelijken(df_temp)
    return dict(zip(df_temp[WIJK_COLUMN.lower()], df_temp["naam"]))

def getCurrentWijkVerantwoordelijken(df):
    wijk_col = WIJK_COLUMN.lower()
    df_out = df.copy()

    df_out[YEAR_COLUMN] = pd.to_numeric(df_out[YEAR_COLUMN], errors="coerce")
    df_out[wijk_col] = pd.to_numeric(df_out[wijk_col], errors="coerce")

    return (
        df_out.sort_values(by=YEAR_COLUMN, ascending=True, na_position="first")
        .drop_duplicates(subset=[wijk_col], keep="last")
        .sort_values(by=wijk_col, na_position="last")
        .reset_index(drop=True)
    )

    # # df_temp[WIJKVERANTWOORDELIJKEN_YEAR] = pd.to_numeric(
    # #     df_temp[WIJKVERANTWOORDELIJKEN_YEAR],
    # #     errors="coerce",
    # # )

    # # return df_temp.sort_values(
    # #     by=WIJKVERANTWOORDELIJKEN_YEAR,
    # #     ascending=True,
    # #     na_position="first",
    # # )
    
    # df[YEAR_COLUMN] = pd.to_numeric(df[YEAR_COLUMN], errors="coerce")
    # df[WIJK_COLUMN.lower()] = pd.to_numeric(df[WIJK_COLUMN.lower()], errors="coerce")

    # return (
    #     df.sort_values(by=YEAR_COLUMN, ascending=True, na_position="first")
    #     .drop_duplicates(subset=[WIJK_COLUMN.lower()], keep="last")
    #     .sort_values(by=WIJK_COLUMN.lower(), na_position="last")
    #     .reset_index(drop=True)
    # )
def sortWijkColumn(df):
    col = WIJK_COLUMN.lower()
    df[col] = pd.to_numeric(df[col], errors="coerce")
    return df.sort_values(by=col, na_position="last")

def createDubbelRecordIfMoreWijken(df):
    df = df.copy()

    # Splits wijken zoals "1 + 2" op in aparte rijen.
    df[WIJK_COLUMN.lower()] = (
        df[WIJK_COLUMN.lower()]
        .fillna("")
        .str.split(r"\s*\+\s*", regex=True)
    )

    df = df.explode(WIJK_COLUMN.lower(), ignore_index=True)

    df[WIJK_COLUMN.lower()] = df[WIJK_COLUMN.lower()].str.strip()

    return df[df[WIJK_COLUMN.lower()] != ""].reset_index(drop=True)


def calculate_members_dict(df):
    status_column = df.iloc[:, -1]
    member_dict = {status: 0 for status in ALLOWED_MEMBERSHIP_STATUS}

    for status in status_column:
        if status in member_dict:
            member_dict[status] += 1

    return member_dict
