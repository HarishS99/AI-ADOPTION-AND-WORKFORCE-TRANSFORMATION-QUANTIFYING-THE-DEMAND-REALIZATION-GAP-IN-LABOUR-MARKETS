"""
Phase 1 - Step 2: Difference-in-Differences + event study  (linearmodels PanelOLS).

Question: After ChatGPT (Nov 2022), did occupations more EXPOSED to LLMs diverge in
employment (and wages) from less-exposed occupations, net of common shocks?

Design: two-way fixed effects (occupation + year), exposure measured pre-shock.
  * Continuous event study: exposure_z x year interactions, base year = 2022 (last pre-ChatGPT OEWS).
      -> 2019 & 2021 coefficients test parallel pre-trends (should be ~0).
      -> 2024 coefficient = differential post-ChatGPT effect per +1 SD exposure.
  * Binary DiD: High vs Low exposure (terciles) x Post(2024).
  * Cluster-robust SE by occupation. Placebo, alt-exposure, wage-tercile heterogeneity.

All data genuine: BLS OEWS + Eloundou et al. (2024, Science) exposure.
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
for d in (FIG, TAB):
    d.mkdir(parents=True, exist_ok=True)
BLUE, ORANGE, GREEN, RED = "#2E75B6", "#D85A30", "#375623", "#C00000"

df = pd.read_csv(PROC / "occ_panel.csv")
df["post"] = (df["year"] >= 2023).astype(int)
for k in (2019, 2021, 2023, 2024):
    df[f"b_{k}"] = df["exp_beta_z"] * (df["year"] == k)
    df[f"a_{k}"] = df["exp_alpha_z"] * (df["year"] == k)

log = open(TAB / "phase1_results.txt", "w", encoding="utf-8")
def out(*a):
    line = " ".join(str(x) for x in a)
    print(line); log.write(line + "\n")


def panel_fit(data, dep, regs):
    d = data.dropna(subset=[dep] + regs).set_index(["soc", "year"])
    mod = PanelOLS(d[dep], d[regs], entity_effects=True, time_effects=True, drop_absorbed=True)
    return mod.fit(cov_type="clustered", cluster_entity=True)


out("=" * 78)
out("PHASE 1  |  Occupation-level AI-exposure DiD / event study around ChatGPT")
out("Genuine data: BLS OEWS 2019/2021/2022/2023/2024  x  Eloundou et al. (2024) LLM exposure")
out("=" * 78)
out(f"Panel: {df['soc'].nunique()} occupations x {df['year'].nunique()} years = {len(df)} obs")
out(f"Employment covered (2024): {df[df.year==2024]['tot_emp'].sum():,.0f} jobs")

# ------------------------------------------------------------------ descriptive
out("\n" + "-" * 78)
out("A. DESCRIPTIVE: raw employment & wage growth by pre-shock (2022) exposure tercile")
out("-" * 78)
base = df[df.year == 2022].copy()
base["exp_tercile"] = pd.qcut(base["exp_beta"], 3, labels=["Low", "Mid", "High"])
base["wage_tercile"] = pd.qcut(base["a_mean"], 3, labels=["LowWage", "MidWage", "HighWage"])
d2 = df.merge(base[["soc", "exp_tercile", "wage_tercile"]], on="soc")
wide = d2.pivot_table(index="exp_tercile", columns="year", values="tot_emp", aggfunc="sum", observed=True)
out("\nTotal employment by exposure tercile (millions):")
for t in ["Low", "Mid", "High"]:
    g = (wide.loc[t, 2024] / wide.loc[t, 2022] - 1) * 100
    out(f"  {t:<5} 2019={wide.loc[t,2019]/1e6:5.2f}  2022={wide.loc[t,2022]/1e6:5.2f}  "
        f"2024={wide.loc[t,2024]/1e6:5.2f}   growth 2022->2024: {g:+5.1f}%")
wage_w = d2.pivot_table(index="exp_tercile", columns="year", values="a_mean", aggfunc="mean", observed=True)
out("\nMean annual wage by exposure tercile ($):")
for t in ["Low", "Mid", "High"]:
    wg = (wage_w.loc[t, 2024] / wage_w.loc[t, 2022] - 1) * 100
    out(f"  {t:<5} 2022=${wage_w.loc[t,2022]:>7,.0f}  2024=${wage_w.loc[t,2024]:>7,.0f}   wage growth: {wg:+4.1f}%")

# ------------------------------------------------------------------ event study
def event_study(dep, pre="b"):
    regs = [f"{pre}_{k}" for k in (2019, 2021, 2023, 2024)]
    res = panel_fit(df, dep, regs)
    rows = [(k, res.params[f"{pre}_{k}"], res.std_errors[f"{pre}_{k}"], res.pvalues[f"{pre}_{k}"])
            for k in (2019, 2021, 2023, 2024)]
    return pd.DataFrame(rows, columns=["year", "coef", "se", "p"])

out("\n" + "-" * 78)
out("B. EVENT STUDY (TWFE occ+year, base 2022, cluster-robust SE by occupation)")
out("   coef = differential change per +1 SD LLM exposure vs 2022 base")
out("   2019/2021 = pre-trend (placebo);  2023/2024 = post-ChatGPT (two post points)")
out("-" * 78)
es_emp = event_study("log_emp")
out("\nOutcome = log employment:")
for _, r in es_emp.iterrows():
    tag = "  <- pre-trend (placebo, want ~0)" if r.year < 2022 else "  <- POST-ChatGPT effect"
    out(f"  exp x {int(r.year):<4} beta={r.coef:+.4f} se={r.se:.4f} p={r.p:.3f}{'  *' if r.p<0.05 else '   '}{tag}")
es_wage = event_study("log_wage")
out("\nOutcome = log mean wage:")
for _, r in es_wage.iterrows():
    tag = "  <- pre-trend (placebo, want ~0)" if r.year < 2022 else "  <- POST-ChatGPT effect"
    out(f"  exp x {int(r.year):<4} beta={r.coef:+.4f} se={r.se:.4f} p={r.p:.3f}{'  *' if r.p<0.05 else '   '}{tag}")

# ------------------------------------------------------------------ binary DiD
out("\n" + "-" * 78)
out("C. BINARY DiD  (High vs Low exposure tercile) x Post(2023-24), TWFE + cluster SE")
out("-" * 78)
dd = d2[d2.exp_tercile.isin(["Low", "High"])].copy()
dd["high_post"] = (dd.exp_tercile == "High").astype(int) * dd["post"]
for dep, lbl in [("log_emp", "log employment"), ("log_wage", "log wage")]:
    res = panel_fit(dd, dep, ["high_post"])
    b, se, p = res.params["high_post"], res.std_errors["high_post"], res.pvalues["high_post"]
    out(f"  {lbl:<15}: DiD = {b:+.4f}  ({(np.exp(b)-1)*100:+.1f}%)  se={se:.4f}  p={p:.3f}  "
        f"{'SIGNIFICANT*' if p<0.05 else 'n.s.'}")

# ------------------------------------------------------------------ placebo
out("\n" + "-" * 78)
out("D. PLACEBO: fake shock in 2021, pre-period only (2019/2021/2022)")
out("-" * 78)
pre = df[df.year.isin([2019, 2021, 2022])].copy()
pre["fake"] = pre["exp_beta_z"] * (pre.year >= 2021)
res = panel_fit(pre, "log_emp", ["fake"])
b, p = res.params["fake"], res.pvalues["fake"]
out(f"  placebo exp x fake_post(2021): beta={b:+.4f}  p={p:.3f}  {'(good: n.s.)' if p>0.05 else '(WARN sig.)'}")

# ------------------------------------------------------------------ robustness
out("\n" + "-" * 78)
out("E. ROBUSTNESS: alternative exposure (2024 post effect on log emp)")
out("-" * 78)
for pre_, lbl in [("b", "beta / human labels (primary)"), ("a", "alpha = direct LLM only")]:
    es = event_study("log_emp", pre_)
    r = es[es.year == 2024].iloc[0]
    out(f"  {lbl:<32}: 2024 beta={r.coef:+.4f}  p={r.p:.3f}")

# ------------------------------------------------------------------ heterogeneity
out("\n" + "-" * 78)
out("F. HETEROGENEITY: exposure effect by wage tercile (binary DiD, log emp)")
out("-" * 78)
for wt in ["LowWage", "MidWage", "HighWage"]:
    sub = dd[dd.wage_tercile == wt]
    if sub.exp_tercile.nunique() < 2:
        out(f"  {wt:<9}: insufficient overlap"); continue
    res = panel_fit(sub, "log_emp", ["high_post"])
    out(f"  {wt:<9}: DiD(log emp)={res.params['high_post']:+.4f}  p={res.pvalues['high_post']:.3f}  (n_occ={sub.soc.nunique()})")

# ------------------------------------------------------------------ clean window + weighted
out("\n" + "-" * 78)
out("G. COVID-CLEAN WINDOW (drop 2019) + EMPLOYMENT-WEIGHTED robustness")
out("   window 2021/2022/2023/2024; base 2022; pre-trend=2021; post=2023 & 2024")
out("-" * 78)
clean = df[df.year.isin([2021, 2022, 2023, 2024])].copy()
w22 = df[df.year == 2022].set_index("soc")["tot_emp"]
clean["w"] = clean["soc"].map(w22)
def es_clean(dep, wcol=None):
    regs = ["b_2021", "b_2023", "b_2024"]
    d = clean.dropna(subset=[dep] + regs).set_index(["soc", "year"])
    kw = dict(weights=d[wcol]) if wcol else {}
    return PanelOLS(d[dep], d[regs], entity_effects=True, time_effects=True,
                    drop_absorbed=True, **kw).fit(cov_type="clustered", cluster_entity=True)
for dep, lbl in [("log_emp", "log employment"), ("log_wage", "log wage")]:
    r = es_clean(dep)
    out(f"\n  {lbl} (unweighted):")
    out(f"    2021 pre-trend: {r.params['b_2021']:+.4f} (p={r.pvalues['b_2021']:.3f})   "
        f"2023: {r.params['b_2023']:+.4f} (p={r.pvalues['b_2023']:.3f})   "
        f"2024: {r.params['b_2024']:+.4f} (p={r.pvalues['b_2024']:.3f})")
    rw = es_clean(dep, "w")
    out(f"  {lbl} (employment-weighted):")
    out(f"    2021 pre-trend: {rw.params['b_2021']:+.4f} (p={rw.pvalues['b_2021']:.3f})   "
        f"2023: {rw.params['b_2023']:+.4f} (p={rw.pvalues['b_2023']:.3f})   "
        f"2024: {rw.params['b_2024']:+.4f} (p={rw.pvalues['b_2024']:.3f})")

# ------------------------------------------------------------------ figures
plt.rcParams.update({"figure.facecolor": "white", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": .3, "font.size": 11})
fig, ax = plt.subplots(figsize=(9, 5.2))
for es, col, lbl, mk in [(es_emp, BLUE, "Employment", "o"), (es_wage, ORANGE, "Mean wage", "s")]:
    pts = pd.concat([es, pd.DataFrame([{"year": 2022, "coef": 0, "se": 0, "p": 1}])]).sort_values("year")
    ax.errorbar(pts.year, pts.coef, yerr=1.96 * pts.se, marker=mk, color=col, capsize=4, linewidth=2, label=lbl)
ax.axhline(0, color="k", lw=.8); ax.axvline(2022.5, color="goldenrod", ls="--", lw=1.5)
ax.text(2022.55, ax.get_ylim()[1]*.86, "ChatGPT\n(Nov 2022)", color="goldenrod", fontsize=9)
ax.set_xticks([2019, 2021, 2022, 2023, 2024]); ax.set_xlabel("Year (OEWS May snapshot)")
ax.set_ylabel("Differential change per +1 SD LLM exposure\n(log points, base 2022)")
ax.set_title("Event study: LLM-exposed occupations after ChatGPT\n(TWFE, 708 US occupations, 95% CI)", fontweight="bold")
ax.legend(); fig.tight_layout(); fig.savefig(FIG / "fig1_event_study.png", dpi=150); plt.close(fig)

g = df[df.year.isin([2022, 2024])].pivot_table(index="soc", columns="year", values="tot_emp")
g = g.join(df[df.year == 2022].set_index("soc")[["exp_beta"]])
g["growth"] = (g[2024] / g[2022] - 1) * 100
g["dec"] = pd.qcut(g.exp_beta, 10, labels=False, duplicates="drop")
gd = g.groupby("dec").agg(growth=("growth", "median")).reset_index()
fig, ax = plt.subplots(figsize=(9, 5.2))
ax.bar(gd.dec, gd.growth, color=[RED if v < 0 else BLUE for v in gd.growth], alpha=.85)
ax.axhline(0, color="k", lw=.8)
ax.set_xlabel("LLM-exposure decile (0 = least, 9 = most exposed)")
ax.set_ylabel("Median employment growth 2022->2024 (%)")
ax.set_title("The AI-exposure employment gradient\nMedian job growth by occupation exposure decile", fontweight="bold")
fig.tight_layout(); fig.savefig(FIG / "fig2_exposure_gradient.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(9, 5.2))
s = df[(df.year == 2024)].dropna(subset=["a_mean", "exp_beta", "tot_emp"])
ax.scatter(s.exp_beta, s.a_mean/1000, s=np.sqrt(s.tot_emp)/12, alpha=.4, color=BLUE, edgecolor="none")
z = np.polyfit(s.exp_beta, s.a_mean/1000, 1); xs = np.linspace(s.exp_beta.min(), s.exp_beta.max(), 50)
rho = np.corrcoef(s.exp_beta, s.a_mean)[0, 1]
ax.plot(xs, np.polyval(z, xs), color=RED, lw=2, label=f"slope +${z[0]*1000:,.0f}/unit exposure  (r={rho:.2f})")
ax.set_xlabel("LLM exposure (Eloundou beta)"); ax.set_ylabel("Mean annual wage 2024 ($000)")
ax.set_title("LLM exposure concentrates in high-wage occupations\n(bubble = employment)", fontweight="bold")
ax.legend(); fig.tight_layout(); fig.savefig(FIG / "fig3_wage_exposure.png", dpi=150); plt.close(fig)

es_emp.to_csv(TAB / "event_study_employment.csv", index=False)
es_wage.to_csv(TAB / "event_study_wage.csv", index=False)
out("\nFigures -> outputs/figures/   Tables -> outputs/tables/")
log.close()
