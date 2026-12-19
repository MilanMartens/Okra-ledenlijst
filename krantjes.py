from pathlib import Path

import numpy as np

from excel_parser import (
    createDubbelRecordIfMoreWijken,
    getCurrentWijkVerantwoordelijken,
    getWijkVerantwoordelijkeDF,
    read_excel,
    sortWijkColumn,
)
from okra_constants import FUNCTIE_LEDEN_SHEET_NAME

OUTPUT_FILE = Path.home() / "Downloads" / "ledenlijsten"


def exporteer_wijkverantwoordelijken_info(excel_input):
    excel_input = Path(excel_input)
    df = getWijkVerantwoordelijkeDF(read_excel(excel_input,sheet_name=FUNCTIE_LEDEN_SHEET_NAME,header=None))
    df = createDubbelRecordIfMoreWijken(df)
    df = getCurrentWijkVerantwoordelijken(df)
    df = sortWijkColumn(df)
    df = df.iloc[:,[0,4]]
    np.savetxt(OUTPUT_FILE,  df.to_numpy(dtype=str), fmt="%s", delimiter="\t\t")


if __name__ == "__main__":
    exporteer_wijkverantwoordelijken_info("./content/ledenlijst.xlsx")