from pathlib import Path

OUTPUT_FOLDER = Path.home() / "Downloads" / "wijken"
WIJK_COLUMN = "Wijk"
YEAR_COLUMN = "sinds jaar"

BIRTH_COLUMN = "Geboorte datum"
WIJKVERANTWOORDELIJKEN_YEAR = "sinds jaar"
SORT_VALUES = ["Gemeente", "Adres"]
COLUMNS_TO_DROP = ["Aansluitings datum", "Huwelijks datum"]
COLUMNS_RELEVANT_TO_WIJKVERANTWOORDELIJKE = ["naam", WIJKVERANTWOORDELIJKEN_YEAR, WIJK_COLUMN.lower()]
FUNCTIE_LEDEN_SHEET_NAME = "FunctieLeden"
TITLE_ABOVE_TABLE_WIJKVERANTWOORDELIJKEN = "Wijkverantwoordelijken"
ALLOWED_MEMBERSHIP_STATUS = ["A1", "A2", "A3", "B1", "B2", "PWZC"]