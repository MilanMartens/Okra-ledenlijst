from pathlib import Path
import pandas as pd


INPUTPATH = Path("./content/ledenlijst_example.csv")
WIJKCOLUMN = "Wijk"
SORTVALUES = ["Gemeente", "Adres"]
COUMNSTODROP = ["Aansluitings datum", "Huwelijks datum"]
COLUMNwIDTH = [18, 30, 35, 12, 20, 18, 10, 10]

def main():
    df = cleanRawCsv(INPUTPATH)
    createTextFiles(df)

def cleanRawCsv(inputPath):
    df = pd.read_csv(inputPath, delimiter=";", dtype=str, index_col=False)
    df = df.iloc[:,2:12]
    df = df.drop(columns=COUMNSTODROP)
    return df
def createTextFiles(df):
    df[WIJKCOLUMN] = df[WIJKCOLUMN].astype("int64")
    df_copy = df.copy(deep=True)
    for wijk in range(1, df[WIJKCOLUMN].max()+1):
        df_copy = df_copy.where(df_copy["Wijk"] == wijk)


        if df_copy.isna().all(axis=1).any():
            df_copy = df_copy.dropna(how="all")

        if df_copy.size == 0: 
            df_copy = df.copy(deep=True)
            continue
        df_copy = df_copy.fillna("/")
        df_copy = df_copy.sort_values(by=SORTVALUES)
        
        df_copy.to_csv(f"./bin/ledenlijst_{int(wijk)}.csv", index=False)
        df_copy = df.copy(deep=True)
     

if __name__ == "__main__":
    main()