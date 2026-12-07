import pandas as pd, numpy as np
from pathlib import Path
pd.set_option("display.width", 200); pd.set_option("display.max_columns", 40)
RAW = Path(r"C:\Users\haril\Downloads\Capstone\data\raw")

print("#"*80)
print("# OEWS 2024 national file — structure")
print("#"*80)
o = pd.read_excel(RAW/"oews"/"24"/"oesm24nat"/"national_M2024_dl.xlsx")
print("rows:", len(o), "| cols:", len(o.columns))
print("\nALL COLUMNS:")
print(list(o.columns))
print("\nO_GROUP value counts (aggregation level):")
print(o["O_GROUP"].value_counts())
print("\nSample DETAILED occupation rows (key fields):")
cols = ["OCC_CODE","OCC_TITLE","O_GROUP","TOT_EMP","EMP_PRSE","H_MEAN","A_MEAN","A_MEDIAN","A_PCT10","A_PCT90"]
det = o[o.O_GROUP=="detailed"]
print(det[cols].head(6).to_string(index=False))
print("\nHow many detailed occupations:", (o.O_GROUP=="detailed").sum())
print("Special-code cells in A_MEAN (e.g. '*','#'): ",
      det["A_MEAN"].astype(str).isin(["*","**","#"]).sum())

print("\n\n"+"#"*80)
print("# Eloundou et al. (2024) exposure — occ_level.csv structure")
print("#"*80)
e = pd.read_csv(RAW/"occ_level.csv")
print("rows:", len(e), "| cols:", len(e.columns))
print("\nALL COLUMNS:", list(e.columns))
print("\nFirst 6 rows:")
print(e.head(6).to_string(index=False))
print("\nValue ranges for the six rating columns (share of tasks, 0-1):")
rate = ["dv_rating_alpha","dv_rating_beta","dv_rating_gamma",
        "human_rating_alpha","human_rating_beta","human_rating_gamma"]
print(e[rate].describe().round(3).to_string())
print("\nCheck ordering alpha <= beta <= gamma (should hold by construction):")
print("  human: alpha<=beta:", (e.human_rating_alpha<=e.human_rating_beta+1e-9).mean(),
      "| beta<=gamma:", (e.human_rating_beta<=e.human_rating_gamma+1e-9).mean())
print("\nMean exposure across occupations (unweighted):")
print("  human alpha (E1 only)      :", round(e.human_rating_alpha.mean(),3))
print("  human beta  (E1 + 0.5*E2)  :", round(e.human_rating_beta.mean(),3))
print("  human gamma (E1 + E2)      :", round(e.human_rating_gamma.mean(),3))
