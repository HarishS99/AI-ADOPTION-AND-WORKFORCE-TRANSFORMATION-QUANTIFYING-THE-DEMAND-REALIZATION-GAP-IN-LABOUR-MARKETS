"""
Follow-up: (1) full 8-year event study base 2019 for BOTH outcomes, raw + purified;
(2) pre-trend-robust test: exposure x linear-year trend + post-ChatGPT break dummies.
This tells us whether there is a genuine BREAK at ChatGPT beyond any pre-existing trend.
"""
import numpy as np, pandas as pd, statsmodels.formula.api as smf
from linearmodels.panel import PanelOLS
from pathlib import Path
PROC = Path(r"C:\Users\haril\Downloads\Capstone\data\processed")
TAB = Path(r"C:\Users\haril\Downloads\Capstone\outputs\tables")

df = pd.read_csv(PROC / "occ_panel.csv")
YEARS = sorted(df.year.unique())
b22 = df[df.year == 2022]
df["telework_z"] = df["soc"].map(((b22.set_index("soc")["telework"] - b22.telework.mean()) / b22.telework.std()))
# purified exposure (orthogonal to telework), on 2022 cross-section
cs = df[df.year == 2022][["soc", "exp_beta", "telework"]].dropna()
cs["r"] = smf.ols("exp_beta ~ telework", data=cs).fit().resid
df = df.merge(((cs.set_index("soc")["r"] - cs.r.mean()) / cs.r.std()).rename("exp_ai_z"), on="soc", how="left")

log = open(TAB / "break_test.txt", "w", encoding="utf-8")
def out(*a): s = " ".join(str(x) for x in a); print(s); log.write(s + "\n")

def fit(data, dep, regs):
    d = data.dropna(subset=[dep] + regs).set_index(["soc", "year"])
    return PanelOLS(d[dep], d[regs], entity_effects=True, time_effects=True,
                    drop_absorbed=True).fit(cov_type="clustered", cluster_entity=True)

# ---- 1) event study base 2019 (clean pre-COVID base) ----
out("=" * 78)
out("A. EVENT STUDY, base = 2019 (last clean pre-COVID year)")
out("   pre-period 2016-2018 tests parallel trends; 2021 = COVID; 2023-24 = post-ChatGPT")
out("=" * 78)
reg_years = [y for y in YEARS if y != 2019]
for exposure, name in [("exp_beta_z", "RAW exposure"), ("exp_ai_z", "PURIFIED (AI-specific)")]:
    for k in reg_years:
        df[f"e_{k}"] = df[exposure] * (df.year == k)
    for dep, lbl in [("log_emp", "log EMPLOYMENT"), ("log_wage", "log WAGE")]:
        r = fit(df, dep, [f"e_{k}" for k in reg_years])
        out(f"\n  [{name}] {lbl} (base 2019):")
        for k in reg_years:
            tag = "pre" if k < 2019 else ("COVID" if k == 2021 else "POST")
            st = "*" if r.pvalues[f"e_{k}"] < 0.05 else " "
            out(f"     {k}: {r.params[f'e_{k}']:+.4f} (p={r.pvalues[f'e_{k}']:.3f}) {st} {tag}")

# ---- 2) pre-trend-robust BREAK test ----
out("\n" + "=" * 78)
out("B. PRE-TREND-ROBUST BREAK TEST")
out("   Model: outcome ~ occ FE + year FE + exposure*trend + exposure*Post(2023-24)")
out("   exposure*trend absorbs any smooth pre-existing divergence;")
out("   exposure*Post = the ChatGPT BREAK beyond that trend. THIS is the causal test.")
out("=" * 78)
df["trend"] = df["year"] - 2019
df["post"] = (df["year"] >= 2023).astype(int)
for exposure, name in [("exp_beta_z", "RAW exposure"), ("exp_ai_z", "PURIFIED (AI-specific)")]:
    df["x_trend"] = df[exposure] * df["trend"]
    df["x_post"] = df[exposure] * df["post"]
    out(f"\n  [{name}]")
    for dep, lbl in [("log_emp", "log EMPLOYMENT"), ("log_wage", "log WAGE")]:
        # exclude COVID year 2021 to keep trend clean; keep 2016-2019 + 2022-2024
        d = df[df.year != 2021]
        r = fit(d, dep, ["x_trend", "x_post"])
        bt, pt = r.params["x_trend"], r.pvalues["x_trend"]
        bp, pp = r.params["x_post"], r.pvalues["x_post"]
        verdict = "BREAK (real)" if pp < 0.05 else "no break beyond trend"
        out(f"     {lbl}: pre-trend/yr={bt:+.4f}(p={pt:.3f})   ChatGPT BREAK={bp:+.4f}(p={pp:.3f}) -> {verdict}")
out("\nsaved -> outputs/tables/break_test.txt")
log.close()

# ---- 3) money figure: full 8-yr trajectory (base 2019), both outcomes ----
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
FIG = Path(r"C:\Users\haril\Downloads\Capstone\outputs\figures")
plt.rcParams.update({"figure.facecolor": "white", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": .3, "font.size": 11})
for k in [y for y in YEARS if y != 2019]:
    df[f"e_{k}"] = df["exp_beta_z"] * (df.year == k)
fig, axes = plt.subplots(1, 2, figsize=(15, 5.4))
for ax, dep, lbl, col in [(axes[0], "log_emp", "Employment", "#2E75B6"),
                          (axes[1], "log_wage", "Mean wage", "#D85A30")]:
    r = fit(df, dep, [f"e_{k}" for k in [y for y in YEARS if y != 2019]])
    xs = [2019] + [y for y in YEARS if y != 2019]
    ys = {2019: 0.0}; es = {2019: 0.0}
    for k in [y for y in YEARS if y != 2019]:
        ys[k] = r.params[f"e_{k}"]; es[k] = 1.96 * r.std_errors[f"e_{k}"]
    xo = sorted(xs)
    ax.errorbar(xo, [ys[x] for x in xo], yerr=[es[x] for x in xo], marker="o", color=col, capsize=3, lw=2)
    ax.axhline(0, color="k", lw=.8)
    ax.axvspan(2019.5, 2021.5, color="grey", alpha=.12); ax.text(2020.5, ax.get_ylim()[1]*.85, "COVID", ha="center", color="grey", fontsize=9)
    ax.axvline(2022.5, color="goldenrod", ls="--", lw=1.5); ax.text(2022.55, ax.get_ylim()[1]*.85, "ChatGPT", color="goldenrod", fontsize=9)
    ax.set_title(f"{lbl}: no visible BREAK at ChatGPT\n(effects are pre-trend + COVID, not AI)", fontweight="bold")
    ax.set_xlabel("Year (base 2019)"); ax.set_ylabel("Diff. per +1 SD exposure (log pts)")
fig.tight_layout(); fig.savefig(FIG / "fig6_long_trends.png", dpi=150); plt.close(fig)
print("figure -> outputs/figures/fig6_long_trends.png")
