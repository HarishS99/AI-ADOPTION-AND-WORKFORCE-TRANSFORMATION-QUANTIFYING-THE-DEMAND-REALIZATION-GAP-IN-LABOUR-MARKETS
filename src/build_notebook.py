"""
Generator for the interactive, annotated Phase-1 notebook.
Builds Capstone_Phase1_AI_Workforce.ipynb with rich markdown + runnable code cells.
"""
import nbformat as nbf
from pathlib import Path

ROOT = Path(r"C:\Users\haril\Downloads\Capstone")
nb = nbf.v4.new_notebook()
cells = []

def md(t):
    cells.append(nbf.v4.new_markdown_cell(t.strip("\n")))

def code(t):
    cells.append(nbf.v4.new_code_cell(t.strip("\n")))

# ============================================================== TITLE
md(r"""
# AI Adoption & Workforce Transformation — Phase 1 (US occupation-level causal core)

### IIM-Ahmedabad · PGD-ABA 2025-26 · Capstone
**Question addressed here:** *After ChatGPT (Nov 2022), did occupations more **exposed** to large language
models (LLMs) diverge in **employment** and **wages** from less-exposed occupations — net of common shocks?*

This notebook is the **rigorous, genuine-data causal core** of the project. Every dataset is real, public and
citable (no simulated data). It is written to be run **top-to-bottom** and to be **read** — each analytical
step is preceded by the reasoning behind it.

---
#### The three genuine datasets used
| Data | What it gives us | Citation |
|---|---|---|
| **BLS OEWS** national files, May **2019 / 2021 / 2022 / 2023 / 2024** | Employment + wages for ~830 US occupations/yr | U.S. Bureau of Labor Statistics, Occupational Employment & Wage Statistics |
| **LLM occupational exposure** (`occ_level.csv`) | Share of each occupation's tasks an LLM can substantially speed up (α/β/γ) | Eloundou, Manning, Mishkin & Rock (2024), *Science* **384**:1306 |
| **Teleworkability** (`telework_blscodes.csv`) | Whether a job can be done from home = COVID/remote-work exposure (a control) | Dingel & Neiman (2020), *J. Public Economics* **189**:104235 |

> **Why this design at all?** We cannot see "AI adoption" directly in official statistics. But we *can* measure,
> for every occupation, how **technically exposed** it is to LLMs (Eloundou et al.), and then watch whether the
> labour market treated high- vs low-exposure occupations differently once ChatGPT made LLMs mainstream. That
> comparison — the **difference-in-differences / event-study** logic — is the heart of Phase 1.
""")

# ============================================================== 0. SETUP
md(r"""
## 0 · Setup

We use `pandas` for data handling, `linearmodels.PanelOLS` for the fixed-effects panel regressions (it does the
"within" transformation and cluster-robust standard errors correctly and fast), and `matplotlib` for figures.
""")
code(r"""
import numpy as np
import pandas as pd
from linearmodels.panel import PanelOLS
import matplotlib.pyplot as plt
from pathlib import Path
import warnings; warnings.filterwarnings("ignore")

ROOT = Path.cwd()
if (ROOT / "data").exists() is False and (ROOT.parent / "data").exists():
    ROOT = ROOT.parent            # allow running from /src or project root
RAW  = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"; PROC.mkdir(parents=True, exist_ok=True)

# house style
BLUE, ORANGE, GREEN, RED, PURPLE = "#2E75B6", "#D85A30", "#375623", "#C00000", "#7030A0"
plt.rcParams.update({"figure.facecolor":"white","axes.spines.top":False,"axes.spines.right":False,
                     "axes.grid":True,"grid.alpha":.3,"font.size":11,"figure.figsize":(9,5.2)})
print("Project root:", ROOT)
print("Raw data folder exists:", RAW.exists())
""")

# ============================================================== 1. RAW DATA
md(r"""
## 1 · Meet the raw data

Before building anything, we look at each source so the cleaning choices later make sense.
""")

md(r"""
### 1.1 BLS OEWS — employment & wages by occupation

OEWS is a huge **employer survey**. Each annual *"May 20XX"* release reports, for ~830 detailed occupations
(6-digit SOC codes), the **total employment** and **wage distribution**. We load the national file for one year
to inspect its structure.

**Key columns we will use:** `OCC_CODE` (occupation id), `OCC_TITLE`, `O_GROUP` (aggregation level),
`TOT_EMP` (headcount), `A_MEAN` (mean annual wage), `A_MEDIAN`.

⚠️ **Two things to notice** (they drive the cleaning):
1. Rows come at several aggregation levels in `O_GROUP` (`total`, `major`, `minor`, `broad`, `detailed`). We keep
   only **`detailed`** — the real occupations — and drop the roll-ups so we don't double-count.
2. Numeric fields are **text with commas** and use **special codes**: `*` = wage not available,
   `**` = employment not available, `#` = wage ≥ $239,200 (top-coded). These must become proper missing values.
""")
code(r"""
import glob
def oews_path(tag):
    return glob.glob(str(RAW / "oews" / "**" / f"national_{tag}_dl.xlsx"), recursive=True)[0]

oews_2024 = pd.read_excel(oews_path("M2024"))
print("Shape:", oews_2024.shape)
print("\nAggregation levels (O_GROUP):")
print(oews_2024["O_GROUP"].value_counts())
oews_2024[oews_2024.O_GROUP=="detailed"][
    ["OCC_CODE","OCC_TITLE","TOT_EMP","A_MEAN","A_MEDIAN"]].head(6)
""")

md(r"""
> **Is OEWS a reliable *time series*?** For any single year it is the gold-standard US source. But BLS **pools 3
> years of survey panels** into each release, so adjacent years share sample and BLS warns against using it to
> measure change over time. This has one convenient implication for us: because even the "2024" figure contains
> some **pre-ChatGPT** panel data, any true AI effect is **diluted toward zero** — so our estimates are
> *conservative*. Our fixed-effects design (below) also never uses OEWS as a raw trend; it only reads the
> **relative** movement of high- vs low-exposure occupations within each year.
""")

md(r"""
### 1.2 LLM occupational exposure — Eloundou et al. (2024, *Science*)

For each occupation the authors scored **every O*NET task** on whether an LLM cuts the time to do it by ≥50%,
then aggregated to the occupation as the **fraction of exposed tasks**, under three assumptions:

| Column | Symbol | Meaning |
|---|---|---|
| `human_rating_alpha` | **α** | *Lower bound* — tasks the LLM **alone** can do (direct exposure, E1) |
| `human_rating_beta`  | **β** | *Mid* = α + ½·(tasks needing **LLM-powered software**, E2). **← our primary measure** |
| `human_rating_gamma` | **γ** | *Upper bound* = α + full E2 |
| `dv_rating_*`         |   | same three, but scored by **GPT-4** instead of humans (robustness) |

Each score is in **[0, 1]**. Codes are 8-digit O*NET (`11-1011.00`); we later average up to the 6-digit SOC used
by OEWS. We use **β** as primary (human-labelled, balanced) and **α** as a conservative robustness check.
""")
code(r"""
exp = pd.read_csv(RAW / "occ_level.csv")
print("Occupations scored:", len(exp))
display(exp.head(4))
print("Average exposure across occupations (unweighted):")
print(exp[["human_rating_alpha","human_rating_beta","human_rating_gamma"]].mean().round(3))
print("\nMost LLM-exposed occupations (beta):")
print(exp.nlargest(6,"human_rating_beta")[["Title","human_rating_beta"]].to_string(index=False))
print("\nLeast LLM-exposed occupations:")
print(exp.nsmallest(6,"human_rating_beta")[["Title","human_rating_beta"]].to_string(index=False))
""")

md(r"""
The rankings are a good **face-validity** check: language/knowledge/clerical work (translators, writers, PR,
statisticians) is highly exposed; physical work (dishwashers, cooks, foundry workers) is not. Exactly what an
LLM-exposure measure *should* say.
""")

md(r"""
### 1.3 Teleworkability — Dingel & Neiman (2020)

This is our **COVID/remote-work control**. `teleworkable = 1` if a job can plausibly be done entirely from home.
We introduce it now because — as we'll show in §8 — remote-capable jobs and LLM-exposed jobs are largely the
**same jobs**, which is the single biggest threat to a naïve "AI effect" story.
""")
code(r"""
tele = pd.read_csv(RAW / "telework_blscodes.csv")
tele.columns = [c.strip() for c in tele.columns]
print(tele.head(4).to_string(index=False))
print("\nShare of occupations classified teleworkable:", round(tele["teleworkable"].mean(),3))
""")

# ============================================================== 2. BUILD PANEL
md(r"""
## 2 · Build the occupation × year panel

Now we turn the raw files into one tidy **panel**: one row per *(occupation, year)*, carrying employment, wages
and the (time-invariant, pre-shock) exposure & telework scores. The steps and the reasoning:

1. **Load 5 OEWS years**, keep only `detailed` occupations, clean the numeric/special-code fields.
2. **Collapse exposure** from 8-digit O*NET to 6-digit SOC by averaging (so it merges with OEWS).
3. **Merge** OEWS × exposure × telework on the SOC code.
4. **Balance the panel** — keep only occupations present in **all 5 years** with valid data. A balanced panel
   means the same occupations are compared over time, so results aren't driven by occupations appearing/vanishing.
5. **Derive** `log_emp`, `log_wage` (logs → coefficients read as ~% changes) and **standardized exposure**
   (`exp_beta_z`, mean 0 / SD 1 on the 2022 cross-section → coefficients read as "per +1 SD of exposure").
""")
code(r"""
YEARS = {2019:"M2019", 2021:"M2021", 2022:"M2022", 2023:"M2023", 2024:"M2024"}

def clean_num(s):
    return pd.to_numeric(
        s.astype(str).str.replace(",","",regex=False).str.strip()
         .replace({"*":np.nan,"**":np.nan,"#":np.nan,"nan":np.nan,"":np.nan}), errors="coerce")

def load_oews_year(year, tag):
    d = pd.read_excel(oews_path(tag)); d.columns=[c.strip().upper() for c in d.columns]
    d = d.rename(columns={("O_GROUP" if "O_GROUP" in d.columns else "OCC_GROUP"):"OCC_GROUP"})
    d = d[d["OCC_GROUP"].str.lower()=="detailed"]
    out = pd.DataFrame({"soc":d["OCC_CODE"].str.strip(), "title":d["OCC_TITLE"].str.strip(), "year":year,
                        "tot_emp":clean_num(d["TOT_EMP"]), "a_mean":clean_num(d["A_MEAN"]),
                        "a_median":clean_num(d["A_MEDIAN"])})
    return out[out["soc"].str.match(r"^\d{2}-\d{4}$")]

oews = pd.concat([load_oews_year(y,t) for y,t in YEARS.items()], ignore_index=True)

# exposure: 8-digit O*NET -> 6-digit SOC (average)
e = pd.read_csv(RAW/"occ_level.csv"); e["soc"]=e["O*NET-SOC Code"].astype(str).str[:7]
exp_soc = e.groupby("soc").agg(exp_beta=("human_rating_beta","mean"),
                               exp_alpha=("human_rating_alpha","mean")).reset_index()
# telework -> SOC
tw = tele.rename(columns={"OCC_CODE":"soc","teleworkable":"telework"})[["soc","telework"]].drop_duplicates("soc")

panel = oews.merge(exp_soc, on="soc", how="inner").merge(tw, on="soc", how="left")

# balance: present in ALL years with valid emp + exposure
panel = panel.dropna(subset=["tot_emp","exp_beta"])
keep = panel.groupby("soc")["year"].nunique().pipe(lambda s: s[s==len(YEARS)].index)
panel = panel[panel.soc.isin(keep)].copy()

# transforms
panel["log_emp"]  = np.log(panel["tot_emp"])
panel["log_wage"] = np.log(panel["a_mean"])
b22 = panel[panel.year==2022]
panel["exp_beta_z"]  = (panel.exp_beta  - b22.exp_beta.mean())  / b22.exp_beta.std()
panel["exp_alpha_z"] = (panel.exp_alpha - b22.exp_alpha.mean()) / b22.exp_alpha.std()

panel = panel.sort_values(["soc","year"]).reset_index(drop=True)
panel.to_csv(PROC/"occ_panel.csv", index=False)
print(f"Balanced panel: {panel.soc.nunique()} occupations x {panel.year.nunique()} years = {len(panel)} rows")
print(f"Employment covered (2024): {panel[panel.year==2024].tot_emp.sum():,.0f} jobs "
      f"(~{panel[panel.year==2024].tot_emp.sum()/1.5e8:.0%} of US employment)")
panel.head(5)
""")

# ============================================================== 3. DESCRIPTIVE
md(r"""
## 3 · Descriptive picture (before any regression)

A good habit: *look at the raw tercile averages before modelling.* We split occupations into **Low / Mid / High**
LLM-exposure terciles (using the pre-shock 2022 score) and compare their employment and wage trajectories.
""")
code(r"""
df = panel.copy()
base = df[df.year==2022].copy()
base["exp_tercile"]  = pd.qcut(base["exp_beta"], 3, labels=["Low","Mid","High"])
base["wage_tercile"] = pd.qcut(base["a_mean"], 3, labels=["LowWage","MidWage","HighWage"])
df = df.merge(base[["soc","exp_tercile","wage_tercile"]], on="soc")

emp = df.pivot_table(index="exp_tercile", columns="year", values="tot_emp", aggfunc="sum", observed=True)
wage= df.pivot_table(index="exp_tercile", columns="year", values="a_mean",  aggfunc="mean", observed=True)
print("Total employment by exposure tercile (millions) and 2022->2024 growth:")
for t in ["Low","Mid","High"]:
    g=(emp.loc[t,2024]/emp.loc[t,2022]-1)*100
    print(f"  {t:<5} 2022={emp.loc[t,2022]/1e6:5.2f}M  2024={emp.loc[t,2024]/1e6:5.2f}M   growth {g:+.1f}%")
print("\nMean annual wage by exposure tercile:")
for t in ["Low","Mid","High"]:
    wg=(wage.loc[t,2024]/wage.loc[t,2022]-1)*100
    print(f"  {t:<5} 2022=${wage.loc[t,2022]:>7,.0f}  2024=${wage.loc[t,2024]:>7,.0f}   wage growth {wg:+.1f}%")
""")
md(r"""
**Read this carefully — two facts jump out:**
- **Exposure is a high-wage phenomenon** ($52k → $71k → $84k across Low→Mid→High in 2022). This already *reverses*
  the historical automation pattern, which hit low-wage routine work. LLMs point at **cognitive, well-paid** work.
- **The most-exposed tercile grew *slower*** on both jobs (+2.6% vs +4.1%) and pay (+6.6% vs +8.6%). Suggestive —
  but "suggestive" isn't "causal". That's what the fixed-effects design below is for.
""")
code(r"""
fig, ax = plt.subplots()
s = df[df.year==2024]
ax.scatter(s.exp_beta, s.a_mean/1000, s=np.sqrt(s.tot_emp)/12, alpha=.4, color=BLUE, edgecolor="none")
z=np.polyfit(s.exp_beta, s.a_mean/1000,1); xs=np.linspace(s.exp_beta.min(),s.exp_beta.max(),50)
rho=np.corrcoef(s.exp_beta,s.a_mean)[0,1]
ax.plot(xs,np.polyval(z,xs),color=RED,lw=2,label=f"slope +${z[0]*1000:,.0f}/unit exposure  (r={rho:.2f})")
ax.set_xlabel("LLM exposure (Eloundou beta)"); ax.set_ylabel("Mean annual wage 2024 ($000)")
ax.set_title("LLM exposure concentrates in high-wage occupations (bubble = employment)", fontweight="bold")
ax.legend(); plt.show()
""")

# ============================================================== 4. IDENTIFICATION
md(r"""
## 4 · The identification strategy (how we get to *causal*)

We use a **two-way fixed-effects (TWFE) event study**. In words:

$$\; y_{i,t} \;=\; \alpha_i \;+\; \delta_t \;+\; \sum_{k\neq 2022}\beta_k\,\big(\text{Exposure}_i \times \mathbb{1}[t=k]\big) \;+\; \varepsilon_{i,t}$$

- $y_{i,t}$ = log employment (or log wage) of occupation $i$ in year $t$.
- $\alpha_i$ **occupation fixed effects** — absorb every *fixed* difference between occupations (a translator is
  always a translator). So we never compare a translator to a dishwasher in *levels*; only their *changes*.
- $\delta_t$ **year fixed effects** — absorb whatever hit the *whole* labour market each year (macro, inflation,
  business cycle). This is the "difference-in-differences" control group logic, generalised.
- $\beta_k$ — the numbers we care about: the **differential** movement of a +1 SD-more-exposed occupation in year
  $k$ **relative to the 2022 base year**. $\beta_{2019},\beta_{2021}$ should be ~0 if pre-trends are parallel
  (a *placebo*); $\beta_{2023},\beta_{2024}$ are the **post-ChatGPT effects**.
- **Standard errors clustered by occupation** — allows each occupation's errors to be correlated over time.

**Base year = 2022** (last OEWS before ChatGPT). Everything is measured *relative to 2022*.
""")
code(r"""
# build exposure x year interaction columns (base year 2022 omitted)
for k in (2019,2021,2023,2024):
    df[f"b_{k}"] = df["exp_beta_z"]  * (df.year==k)   # primary exposure (beta)
    df[f"a_{k}"] = df["exp_alpha_z"] * (df.year==k)   # robustness exposure (alpha)
df["post"] = (df.year>=2023).astype(int)

def panel_fit(data, dep, regs):
    d = data.dropna(subset=[dep]+regs).set_index(["soc","year"])
    return PanelOLS(d[dep], d[regs], entity_effects=True, time_effects=True,
                    drop_absorbed=True).fit(cov_type="clustered", cluster_entity=True)

def event_study(dep, pre="b"):
    regs=[f"{pre}_{k}" for k in (2019,2021,2023,2024)]
    r=panel_fit(df,dep,regs)
    return pd.DataFrame([(k,r.params[f"{pre}_{k}"],r.std_errors[f"{pre}_{k}"],r.pvalues[f"{pre}_{k}"])
                         for k in (2019,2021,2023,2024)], columns=["year","coef","se","p"])
print("Helper functions ready.")
""")

# ============================================================== 5. EVENT STUDY
md(r"""
## 5 · Event-study results — employment and wages

`coef` = differential change per **+1 SD** of LLM exposure, versus 2022. Because the outcome is in logs, a coef of
`-0.009` ≈ **-0.9%**. Stars mark p < 0.05.
""")
code(r"""
es_emp  = event_study("log_emp")
es_wage = event_study("log_wage")
def show(es, name):
    print(f"Outcome = {name}")
    for _,r in es.iterrows():
        tag = "pre-trend (want ~0)" if r.year<2022 else "POST-ChatGPT"
        print(f"  exp x {int(r.year)}  beta={r.coef:+.4f}  se={r.se:.4f}  p={r.p:.3f}"
              f"{'  *' if r.p<0.05 else '   '}  <- {tag}")
show(es_emp,"log EMPLOYMENT"); print(); show(es_wage,"log WAGE")
""")
code(r"""
fig, ax = plt.subplots()
for es,col,lbl,mk in [(es_emp,BLUE,"Employment","o"),(es_wage,ORANGE,"Mean wage","s")]:
    pts=pd.concat([es,pd.DataFrame([{"year":2022,"coef":0,"se":0}])]).sort_values("year")
    ax.errorbar(pts.year, pts.coef, yerr=1.96*pts.se, marker=mk, color=col, capsize=4, lw=2, label=lbl)
ax.axhline(0,color="k",lw=.8); ax.axvline(2022.5,color="goldenrod",ls="--",lw=1.5)
ax.text(2022.55, ax.get_ylim()[1]*.86,"ChatGPT\n(Nov 2022)",color="goldenrod",fontsize=9)
ax.set_xticks([2019,2021,2022,2023,2024]); ax.set_xlabel("Year (OEWS May snapshot)")
ax.set_ylabel("Diff. change per +1 SD LLM exposure\n(log points, base 2022)")
ax.set_title("Event study: LLM-exposed occupations after ChatGPT\n(TWFE, 708 US occupations, 95% CI)",fontweight="bold")
ax.legend(); plt.show()
""")
md(r"""
**How to read the figure**
- **Employment (blue):** the post-2022 points sit ~0 and are not significant → **no employment-displacement
  signal** at the occupation level through May 2024. (The strongly negative 2019 point is a *pre-trend* — a COVID
  artefact — which we deal with in §7–8.)
- **Wage (orange):** a **monotone decline** after 2022 (2023 ≈ −0.3%, 2024 ≈ −0.9%, significant). More-exposed
  occupations see **slower wage growth**. This is the "**repricing, not removing**" story: through mid-2024, AI
  shows up in *pay*, not *headcount*.
""")

# ============================================================== 6. BINARY DID + ROBUSTNESS
md(r"""
## 6 · Binary DiD, placebo, and robustness

Three quick checks that examiners always ask for:
- **Binary DiD** — the simplest form: High vs Low exposure tercile, before vs after. Easy to explain in a deck.
- **Placebo** — invent a *fake* ChatGPT in 2021 using only pre-period data. A real effect should **not** show up
  before the real event. (Spoiler: it *does* here — because of the 2019 COVID pre-trend — which is exactly why the
  COVID diagnostics in §7–8 matter.)
- **Alternative exposure** — swap β (primary) for α (direct-LLM-only). Conclusions shouldn't hinge on the choice.
""")
code(r"""
# Binary DiD (High vs Low tercile) x Post
dd = df[df.exp_tercile.isin(["Low","High"])].copy()
dd["high_post"] = (dd.exp_tercile=="High").astype(int)*dd["post"]
print("BINARY DiD (High vs Low exposure) x Post(2023-24):")
for dep,lbl in [("log_emp","log employment"),("log_wage","log wage")]:
    r=panel_fit(dd,dep,["high_post"]); b,p=r.params["high_post"],r.pvalues["high_post"]
    print(f"  {lbl:<15}: DiD={b:+.4f} ({(np.exp(b)-1)*100:+.1f}%)  p={p:.3f}  {'*' if p<0.05 else 'n.s.'}")

# Placebo: fake shock in 2021, pre-period only
pre=df[df.year.isin([2019,2021,2022])].copy(); pre["fake"]=pre.exp_beta_z*(pre.year>=2021)
rp=panel_fit(pre,"log_emp",["fake"])
print(f"\nPLACEBO (fake 2021 shock): beta={rp.params['fake']:+.4f}  p={rp.pvalues['fake']:.3f}  "
      f"{'(good: n.s.)' if rp.pvalues['fake']>0.05 else '(WARN significant -> pre-trend! see 7-8)'}")

# Alternative exposure
print("\nROBUSTNESS - 2024 employment effect under alternative exposure:")
for pre_,lbl in [("b","beta / human labels (primary)"),("a","alpha = direct-LLM only")]:
    r=event_study("log_emp",pre_); rr=r[r.year==2024].iloc[0]
    print(f"  {lbl:<32}: 2024 beta={rr.coef:+.4f}  p={rr.p:.3f}")
""")

# ============================================================== 7. COVID
md(r"""
## 7 · The COVID confound — the most important robustness section

The placebo just failed: something was already diverging **before** ChatGPT. The prime suspect is **COVID**.
Here's the worry, stated plainly:

> The occupations LLMs expose (knowledge / desk work) are largely the **same** occupations that could go **remote**
> and therefore **survived COVID** the best. So a "high-exposure did better/worse after 2022" pattern might just be
> the **continuing COVID recovery**, mislabelled as an AI effect.

We test this directly with the **Dingel–Neiman teleworkability** measure and with each occupation's **realized
COVID shock** (its own log-employment change 2019→2021).
""")
code(r"""
# standardized telework + realized covid shock, as of the 2022 cross-section
tw22 = base.set_index("soc")["telework"]
df["telework_z"] = df["soc"].map((tw22-tw22.mean())/tw22.std())
w = df.pivot_table(index="soc",columns="year",values="tot_emp")
covid = np.log(w[2021])-np.log(w[2019])          # 2019->2021 employment change
df["covid_z"] = df["soc"].map((covid-covid.mean())/covid.std())

jj = pd.concat([base.set_index("soc")["exp_beta"].rename("exp"),
                tw22.rename("tele"), covid.rename("covid")], axis=1).dropna()
print(f"corr(AI exposure, teleworkable)          = {jj.exp.corr(jj.tele):+.3f}   <- the overlap")
print(f"corr(AI exposure, COVID shock 2019->21)  = {jj.exp.corr(jj.covid):+.3f}")
jj["t"]=pd.qcut(jj.exp,3,labels=["Low","Mid","High"])
print("\nRealized COVID employment shock 2019->2021 by AI-exposure tercile:")
for t,v in (jj.groupby("t",observed=True)["covid"].mean()*100).items():
    print(f"   {t:<5}: {v:+.1f}%")
""")
md(r"""
`corr ≈ 0.64` confirms the overlap, and the tercile table shows high-exposure jobs lost far fewer jobs in COVID
(−6.6% vs −12.0%). The confound is **real**. So the decisive test is a **horse race**: put *both*
`exposure × year` **and** `telework × year` in the same model. If the AI wage effect survives, it isn't merely
remote-work recovery; if it collapses, we must be honest that the two can't be separated.
""")
code(r"""
for k in (2019,2021,2023,2024):
    df[f"t_{k}"] = df["telework_z"]*(df.year==k)
    df[f"c_{k}"] = df["covid_z"]*(df.year==k)

print("HORSE RACE — does the 2024 effect survive adding telework x year?\n")
for dep,lbl in [("log_emp","log EMPLOYMENT"),("log_wage","log WAGE")]:
    base_m = panel_fit(df, dep, [f"b_{k}" for k in (2019,2021,2023,2024)])
    hr     = panel_fit(df, dep, [f"b_{k}" for k in (2019,2021,2023,2024)]+[f"t_{k}" for k in (2019,2021,2023,2024)])
    keep = abs(hr.params['b_2024'])/abs(base_m.params['b_2024'])*100
    print(f"  {lbl}:")
    print(f"     AI only         : exp x 2024 = {base_m.params['b_2024']:+.4f} (p={base_m.pvalues['b_2024']:.3f})")
    print(f"     + telework x yr  : exp x 2024 = {hr.params['b_2024']:+.4f} (p={hr.pvalues['b_2024']:.3f})"
          f"   -> retains {keep:.0f}% of size\n")

# control for each occupation's own realized COVID shock
print("CONTROL FOR REALIZED COVID SHOCK (x post):")
for dep,lbl in [("log_emp","log EMPLOYMENT"),("log_wage","log WAGE")]:
    r=panel_fit(df,dep,[f"b_{k}" for k in (2019,2021,2023,2024)]+["c_2023","c_2024"])
    print(f"  {lbl}: exp x 2024 = {r.params['b_2024']:+.4f} (p={r.pvalues['b_2024']:.3f})   "
          f"[covid_shock x 2024 = {r.params['c_2024']:+.4f}, p={r.pvalues['c_2024']:.3f}]")
""")
md(r"""
**What the horse race tells us (the honest bottom line):**
- **Employment:** there was no effect to begin with, and once we control for the realized COVID shock, the tiny
  residual AI coefficient goes to **exactly zero**. Post-2022 employment differences across occupations are **COVID
  recovery, not AI**. Clean, defensible null.
- **Wage:** the wage-compression effect is real on its own and has a clean dose-response — **but** because exposure
  and teleworkability are 0.64 collinear, in the joint model the AI coefficient **loses about half its size and its
  significance**. We therefore **cannot cleanly attribute** the wage effect to LLMs specifically rather than to a
  broader repricing of remote/cognitive knowledge work.

This limitation is not a failure — it's the key scientific result of Phase 1, and it is exactly *why* the project
then moves to **micro, job-posting-level** evidence (India), where AI-skill demand is observed **directly** in the
text of the ad, giving variation that isn't just "remote vs not".
""")

# ============================================================== 8. SUMMARY
md(r"""
## 8 · Summary & honest limitations

**Findings (tiered by how strongly the data supports them)**
- 🟢 **Robust:** LLM exposure is concentrated in **high-wage, cognitive** occupations (reverses historical
  automation). ρ(exposure, wage) ≈ 0.49.
- 🟢 **Robust null:** **No employment-displacement** signal from AI exposure through May 2024; the little that
  appears is COVID-recovery, which fully absorbs it.
- 🟡 **Real but not cleanly "AI":** more-exposed occupations show **slower wage growth** (−0.9%/SD by 2024, monotone
  dose-response) — but this can't be separated from remote/cognitive-work repricing (exposure ⟂ telework are 0.64
  collinear).

**One-line thesis:** *Through mid-2024, US aggregate data shows AI **repricing** cognitive work (wages), not
**removing** it (employment) — but at the occupation level "AI exposure" and "remote knowledge work" are
inseparable, which motivates the job-posting-level India analysis in the next phase.*

**Limitations to disclose in the report**
1. OEWS is not designed for year-to-year change (3-year pooled panels) → effects are attenuated/conservative.
2. Only annual snapshots; two post-ChatGPT points (2023, 2024) — early days for a technology still diffusing.
3. Exposure ≠ adoption ≠ outcome; it is *technical potential* measured on US tasks at GPT-4-era capability.
4. **US, not India.** The mechanism is general; the India relevance comes in later phases.

*Every number in this notebook is reproducible from the genuine files in `data/raw/`.*
""")

nb["cells"] = cells
nb.metadata["kernelspec"] = {"display_name":"Python 3 (Capstone .venv)","language":"python","name":"capstone"}
out = ROOT / "Capstone_Phase1_AI_Workforce.ipynb"
nbf.write(nb, out)
print("Wrote", out, "with", len(cells), "cells")
