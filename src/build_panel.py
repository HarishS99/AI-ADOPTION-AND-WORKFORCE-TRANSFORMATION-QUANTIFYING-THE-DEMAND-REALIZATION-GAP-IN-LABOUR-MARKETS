"""
Phase 1 - Step 1: Build a genuine occupation x year panel.

Data (all genuine, citable):
  * BLS OEWS national files, May 2019/2021/2022/2024  -> employment + wages by SOC occupation
  * Eloundou, Manning, Mishkin & Rock (2024, Science) LLM occupational exposure (alpha/beta)
    via OpenAI 'GPTs-are-GPTs' repo (occ_level.csv)

Output: data/processed/occ_panel.csv  (balanced SOC x year panel with exposure)
"""
import glob
import numpy as np
import pandas as pd
from pathlib import Path

ROOT = Path(r"C:\Users\haril\Downloads\Capstone")
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
PROC.mkdir(parents=True, exist_ok=True)

YEARS = {2016: "M2016", 2017: "M2017", 2018: "M2018", 2019: "M2019",
         2021: "M2021", 2022: "M2022", 2023: "M2023", 2024: "M2024"}


def clean_num(s):
    """OEWS numeric fields: strings with commas, and special codes (*, **, #)."""
    return pd.to_numeric(
        s.astype(str).str.replace(",", "", regex=False).str.strip()
        .replace({"*": np.nan, "**": np.nan, "#": np.nan, "nan": np.nan, "": np.nan}),
        errors="coerce",
    )


def load_oews_year(year, tag):
    path = glob.glob(str(RAW / "oews" / "**" / f"national_{tag}_dl.xlsx"), recursive=True)
    if not path:
        raise FileNotFoundError(f"OEWS {year} not found")
    df = pd.read_excel(path[0])
    df.columns = [c.strip().upper() for c in df.columns]
    grp_col = "O_GROUP" if "O_GROUP" in df.columns else "OCC_GROUP"
    df = df.rename(columns={grp_col: "OCC_GROUP"})
    df = df[df["OCC_GROUP"].astype(str).str.lower() == "detailed"].copy()
    out = pd.DataFrame({
        "soc": df["OCC_CODE"].astype(str).str.strip(),
        "title": df["OCC_TITLE"].astype(str).str.strip(),
        "year": year,
        "tot_emp": clean_num(df["TOT_EMP"]),
        "a_mean": clean_num(df["A_MEAN"]),
        "a_median": clean_num(df["A_MEDIAN"]),
    })
    out = out[out["soc"].str.match(r"^\d{2}-\d{4}$")]
    return out


def load_exposure():
    e = pd.read_csv(RAW / "occ_level.csv")
    e.columns = [c.strip() for c in e.columns]
    # O*NET-SOC "11-1011.00" -> 6-digit SOC "11-1011"
    e["soc"] = e["O*NET-SOC Code"].astype(str).str[:7]
    agg = e.groupby("soc").agg(
        exp_beta=("human_rating_beta", "mean"),    # E2: exposure incl. LLM-powered tools (preferred, human labels)
        exp_alpha=("human_rating_alpha", "mean"),  # E1: direct LLM exposure
        exp_beta_gpt=("dv_rating_beta", "mean"),   # GPT-4 labels (robustness)
        n_onet=("O*NET-SOC Code", "size"),
    ).reset_index()
    return agg


def load_telework():
    """Dingel & Neiman (2020) teleworkability by BLS/SOC occupation = COVID/remote-work exposure control."""
    t = pd.read_csv(RAW / "telework_blscodes.csv")
    t.columns = [c.strip() for c in t.columns]
    t = t.rename(columns={"OCC_CODE": "soc", "teleworkable": "telework"})
    return t[["soc", "telework"]].drop_duplicates("soc")


def main():
    frames = [load_oews_year(y, t) for y, t in YEARS.items()]
    oews = pd.concat(frames, ignore_index=True)
    print(f"OEWS rows (all yrs, detailed): {len(oews):,}")
    print(oews.groupby("year")["soc"].nunique().to_string())

    exp = load_exposure()
    print(f"\nExposure SOCs: {len(exp):,}")

    tele = load_telework()
    print(f"Teleworkability SOCs: {len(tele):,}")

    panel = oews.merge(exp, on="soc", how="inner").merge(tele, on="soc", how="left")

    # Keep occupations present in ALL years with valid employment + exposure
    panel = panel.dropna(subset=["tot_emp", "exp_beta"])
    counts = panel.groupby("soc")["year"].nunique()
    keep = counts[counts == len(YEARS)].index
    panel = panel[panel["soc"].isin(keep)].copy()

    panel["log_emp"] = np.log(panel["tot_emp"])
    panel["log_wage"] = np.log(panel["a_mean"])
    # standardized exposure (per 1 SD), computed on the base-year (2022) cross-section
    b = panel[panel.year == 2022]
    mu_b, sd_b = b["exp_beta"].mean(), b["exp_beta"].std()
    mu_a, sd_a = b["exp_alpha"].mean(), b["exp_alpha"].std()
    panel["exp_beta_z"] = (panel["exp_beta"] - mu_b) / sd_b
    panel["exp_alpha_z"] = (panel["exp_alpha"] - mu_a) / sd_a

    panel = panel.sort_values(["soc", "year"]).reset_index(drop=True)
    out = PROC / "occ_panel.csv"
    panel.to_csv(out, index=False)

    print(f"\nBalanced panel: {panel['soc'].nunique()} occupations x {panel['year'].nunique()} years = {len(panel):,} rows")
    print(f"Total employment covered (2024): {panel[panel.year==2024]['tot_emp'].sum():,.0f}")
    print(f"Exposure(beta) range: {panel['exp_beta'].min():.2f}-{panel['exp_beta'].max():.2f}")
    print(f"Saved -> {out}")

    # quick descriptive: mean wage by exposure tercile (2024)
    p24 = panel[panel.year == 2024].copy()
    p24["exp_tercile"] = pd.qcut(p24["exp_beta"], 3, labels=["Low", "Mid", "High"])
    print("\n2024 mean annual wage by AI-exposure tercile:")
    print(p24.groupby("exp_tercile", observed=True)["a_mean"].mean().round(0).to_string())


if __name__ == "__main__":
    main()
