"""
COVID CONTAMINATION DIAGNOSTICS
-------------------------------
Concern: AI-exposed occupations are also the remote-capable / COVID-resilient ones.
Could our "post-ChatGPT" effect actually be lingering COVID/remote-work dynamics?

We test this head-on using GENUINE data:
  * Dingel & Neiman (2020, J.Public Econ) teleworkability = exogenous COVID/remote exposure
  * Realized COVID employment shock (log emp 2019->2021), each occupation's own trajectory
  * NEW: OEWS May 2023 added -> a clean post-COVID window 2022->2023->2024 (all post acute-COVID)

Strategy:
  A. Quantify the confound (correlations, tercile COVID trajectories)
  B. Improved event study with the 2023 point (base 2022)
  C. HORSE RACE: exposure x year vs teleworkability x year in the same TWFE model
  D. CLEAN post-COVID window (2022/2023/2024) -- COVID acute phase excluded
  E. Control for each occupation's realized COVID shock x post
All TWFE (occupation + year FE), cluster-robust SE by occupation.
"""
import numpy as np
import pandas as pd
from linearmodels.panel import PanelOLS
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

ROOT = Path(r"C:\Users\haril\Downloads\Capstone")
PROC = ROOT / "data" / "processed"
FIG = ROOT / "outputs" / "figures"
TAB = ROOT / "outputs" / "tables"
BLUE, ORANGE, GREEN, RED, PURPLE = "#2E75B6", "#D85A30", "#375623", "#C00000", "#7030A0"

df = pd.read_csv(PROC / "occ_panel.csv")

# ---- build standardized confounders on the 2022 cross-section --------------
b22 = df[df.year == 2022].copy()
tw = b22.set_index("soc")["telework"]
tw_z = ((tw - tw.mean()) / tw.std())
df["telework_z"] = df["soc"].map(tw_z)

# realized COVID shock = log employment change 2019 -> 2021 (each occupation's own)
w = df.pivot_table(index="soc", columns="year", values="tot_emp")
covid_shock = (np.log(w[2021]) - np.log(w[2019]))
cs_z = (covid_shock - covid_shock.mean()) / covid_shock.std()
df["covid_z"] = df["soc"].map(cs_z)

# year-interaction dummies (base year = 2022)
POST = [2023, 2024]
PRE = [2019, 2021]
for k in PRE + POST:
    df[f"b_{k}"] = df["exp_beta_z"] * (df["year"] == k)   # AI exposure
    df[f"t_{k}"] = df["telework_z"] * (df["year"] == k)    # teleworkability (COVID/remote)
    df[f"c_{k}"] = df["covid_z"] * (df["year"] == k)       # realized COVID shock

log = open(TAB / "covid_diagnostics.txt", "w", encoding="utf-8")
def out(*a):
    s = " ".join(str(x) for x in a); print(s); log.write(s + "\n")


def fit(data, dep, regs):
    d = data.dropna(subset=[dep] + regs).set_index(["soc", "year"])
    return PanelOLS(d[dep], d[regs], entity_effects=True, time_effects=True,
                    drop_absorbed=True).fit(cov_type="clustered", cluster_entity=True)

def show(res, keys, labels=None):
    labels = labels or {k: k for k in keys}
    for k in keys:
        star = "*" if res.pvalues[k] < 0.05 else " "
        out(f"    {labels.get(k,k):<26} {res.params[k]:+.4f}  se={res.std_errors[k]:.4f}  p={res.pvalues[k]:.3f} {star}")


out("=" * 80)
out("COVID CONTAMINATION DIAGNOSTICS")
out("Does the post-ChatGPT AI signal survive controls for COVID / remote-work?")
out("=" * 80)

# ---------------------------------------------------------------- A. confound
out("\n" + "-" * 80)
out("A. IS THERE A CONFOUND?  (AI exposure vs COVID/remote exposure)")
out("-" * 80)
jj = pd.concat([b22.set_index("soc")["exp_beta"].rename("exp"),
                tw.rename("tele"), covid_shock.rename("covid")], axis=1).dropna()
out(f"  corr(AI exposure, teleworkable)         = {jj['exp'].corr(jj['tele']):+.3f}   <- strong overlap")
out(f"  corr(AI exposure, COVID shock 2019->21) = {jj['exp'].corr(jj['covid']):+.3f}")
jj["t"] = pd.qcut(jj["exp"], 3, labels=["Low", "Mid", "High"])
out("  Realized COVID employment shock 2019->2021 by AI-exposure tercile:")
for t, v in (jj.groupby("t", observed=True)["covid"].mean() * 100).items():
    out(f"      {t:<5}: {v:+.1f}%")
out("  => high-AI-exposure occupations were the COVID-resilient (remote) ones.")
out("     If uncontrolled, COVID recovery could masquerade as an AI effect. We now test that.")

# ---------------------------------------------------------------- B. event study w/ 2023
out("\n" + "-" * 80)
out("B. BASELINE EVENT STUDY, now with the 2023 post-point (base 2022)")
out("   coef = differential change per +1 SD AI exposure vs 2022")
out("-" * 80)
for dep, lbl in [("log_emp", "log EMPLOYMENT"), ("log_wage", "log WAGE")]:
    res = fit(df, dep, [f"b_{k}" for k in PRE + POST])
    out(f"\n  {lbl}:")
    show(res, [f"b_{k}" for k in PRE + POST],
         {f"b_{k}": f"exp x {k}" + ("  (pre)" if k in PRE else "  (POST)") for k in PRE + POST})

# ---------------------------------------------------------------- C. horse race
out("\n" + "-" * 80)
out("C. HORSE RACE:  AI exposure x year  VS  teleworkability x year  (same model)")
out("   If the AI coef at 2024 survives adding telework x year, it is NOT just COVID/remote.")
out("-" * 80)
for dep, lbl in [("log_emp", "log EMPLOYMENT"), ("log_wage", "log WAGE")]:
    out(f"\n  {lbl}:")
    base = fit(df, dep, [f"b_{k}" for k in PRE + POST])
    out(f"    AI-only model     : exp x 2024 = {base.params['b_2024']:+.4f} (p={base.pvalues['b_2024']:.3f})")
    hr = fit(df, dep, [f"b_{k}" for k in PRE + POST] + [f"t_{k}" for k in PRE + POST])
    out(f"    + telework x year : exp x 2024 = {hr.params['b_2024']:+.4f} (p={hr.pvalues['b_2024']:.3f})"
        f"   telework x 2024 = {hr.params['t_2024']:+.4f} (p={hr.pvalues['t_2024']:.3f})")
    keep = abs(hr.params['b_2024']) / abs(base.params['b_2024']) * 100 if base.params['b_2024'] else float('nan')
    out(f"    => AI effect retains {keep:.0f}% of its size after controlling for remote-work.")

# ---------------------------------------------------------------- D. clean window
out("\n" + "-" * 80)
out("D. CLEAN POST-COVID WINDOW  (2022 -> 2023 -> 2024 only; acute COVID excluded)")
out("   Cleanest identification: all 3 points are post the acute 2020-21 disruption.")
out("-" * 80)
clean = df[df.year.isin([2022, 2023, 2024])].copy()
for dep, lbl in [("log_emp", "log EMPLOYMENT"), ("log_wage", "log WAGE")]:
    out(f"\n  {lbl}:")
    r1 = fit(clean, dep, ["b_2023", "b_2024"])
    out("    AI only:")
    show(r1, ["b_2023", "b_2024"], {"b_2023": "exp x 2023", "b_2024": "exp x 2024"})
    r2 = fit(clean, dep, ["b_2023", "b_2024", "t_2023", "t_2024"])
    out("    + telework x year control:")
    show(r2, ["b_2023", "b_2024"], {"b_2023": "exp x 2023", "b_2024": "exp x 2024"})

# ---------------------------------------------------------------- E. covid-shock control
out("\n" + "-" * 80)
out("E. CONTROL FOR EACH OCCUPATION'S OWN REALIZED COVID SHOCK (x post)")
out("-" * 80)
for dep, lbl in [("log_emp", "log EMPLOYMENT"), ("log_wage", "log WAGE")]:
    r = fit(df, dep, [f"b_{k}" for k in PRE + POST] + ["c_2023", "c_2024"])
    out(f"  {lbl}: exp x 2024 = {r.params['b_2024']:+.4f} (p={r.pvalues['b_2024']:.3f})  "
        f"[covid_shock x 2024 = {r.params['c_2024']:+.4f}, p={r.pvalues['c_2024']:.3f}]")

# ---------------------------------------------------------------- figure
plt.rcParams.update({"figure.facecolor": "white", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": .3, "font.size": 11})
fig, axes = plt.subplots(1, 2, figsize=(15, 5.4))
for ax, dep, lbl in [(axes[0], "log_emp", "Employment"), (axes[1], "log_wage", "Mean wage")]:
    ai = fit(df, dep, [f"b_{k}" for k in PRE + POST])
    hr = fit(df, dep, [f"b_{k}" for k in PRE + POST] + [f"t_{k}" for k in PRE + POST])
    yrs = PRE + [2022] + POST
    def series(res):
        pts = {2022: (0, 0)}
        for k in PRE + POST:
            pts[k] = (res.params[f"b_{k}"], res.std_errors[f"b_{k}"])
        xs = sorted(pts); return xs, [pts[x][0] for x in xs], [1.96 * pts[x][1] for x in xs]
    x, y, e = series(ai)
    ax.errorbar(x, y, yerr=e, marker="o", color=BLUE, capsize=4, lw=2, label="AI exposure (raw)")
    x, y, e = series(hr)
    ax.errorbar([xx + .05 for xx in x], y, yerr=e, marker="s", color=RED, capsize=4, lw=2,
                label="AI exposure (net of remote-work)")
    ax.axhline(0, color="k", lw=.8); ax.axvline(2022.5, color="goldenrod", ls="--", lw=1.5)
    ax.text(2022.55, ax.get_ylim()[1] * .85, "ChatGPT", color="goldenrod", fontsize=9)
    ax.set_title(f"{lbl}: AI-exposure effect, raw vs COVID-adjusted", fontweight="bold")
    ax.set_xlabel("Year (OEWS May)"); ax.set_xticks(yrs)
    ax.set_ylabel("Diff. change per +1 SD exposure (log pts, base 2022)")
    ax.legend(fontsize=9)
fig.tight_layout(); fig.savefig(FIG / "fig4_covid_robustness.png", dpi=150); plt.close(fig)
out("\nFigure -> outputs/figures/fig4_covid_robustness.png")
log.close()
