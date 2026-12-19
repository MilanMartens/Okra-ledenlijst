from pathlib import Path
import pandas as pd
import numpy as np
from excel_parser import read_excel, getWijkVerantwoordelijkeDF, getCurrentWijkVerantwoordelijken
from okra_constants import FUNCTIE_LEDEN_SHEET_NAME

OUTPUT_FILE = Path.home() / "Downloads" / "ledenlijsten"


def main(excel_input):
    excel_input = Path(excel_input)
    df = getWijkVerantwoordelijkeDF(read_excel(excel_input,sheet_name=FUNCTIE_LEDEN_SHEET_NAME,header=None))
    df = getCurrentWijkVerantwoordelijken(df)
    df = df.iloc[:,[0,4]]
    np.savetxt(OUTPUT_FILE,  df.to_numpy(dtype=str), fmt="%s", delimiter="\t\t")


if __name__ == "__main__":
    main("./content/ledenlijst.xlsx")