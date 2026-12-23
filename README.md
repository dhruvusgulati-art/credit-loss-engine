# Credit Loss Engine

An end-to-end credit risk model for US residential mortgages, built on real loan-level data:

```
Freddie Mac loans + FRED macro
   -> application scorecard (WoE / IV / logistic, gradient boosting challenger)
   -> point-in-time PD and prepayment models (macro-driven)
   -> two-stage LGD (cure probability x loss severity) and amortising EAD
   -> lifetime projection under Baseline / Adverse / Severely Adverse scenarios
   -> IFRS 9 staging (SICR test) and ECL, CECL lifetime ECL
   -> Basel IRB capital vs Monte Carlo credit VaR (state factors, PD-LGD correlation)
   -> validation (AUC, Gini, KS, PSI, Hosmer-Lemeshow, Jeffreys, backtests)
   -> charts, Excel workbook, SR 11-7 style model documentation, Streamlit dashboard
```

## Results (reporting date June 2026)

Trained on **400,000 Freddie Mac loans** from the 2005 to 2024 vintages (about 23.6 million
loan-months) with FRED unemployment, mortgage rate and state house price data.

| Model | Metric | Result |
|---|---|---|
| Application scorecard (9 variables) | AUC, development / out-of-time | 0.849 / 0.755 |
| Gradient boosting challenger | AUC, out-of-time | 0.754 |
| Point-in-time PD (12-month) | AUC, development / out-of-time (2019+) | 0.898 / 0.837 |
| LGD: cure model | AUC, holdout | 0.856 |
| LGD: two-stage | Mean actual vs predicted, holdout | 17.3% vs 17.2% |

Default history shows the crisis clearly: 16.7% of 2007 loans went 90+ days delinquent, against
3.5% of 2012 loans. About two-thirds of defaults cure; loans that end in a foreclosure or short
sale lose 48.5% of their balance on average.

**Portfolio at June 2026:** 114,669 active loans, $24.9bn exposure.

| | Loans | Exposure | IFRS 9 ECL | CECL |
|---|---|---|---|---|
| Stage 1 | 110,723 | $24.04bn | $3.5m | $23.3m |
| Stage 2 | 3,099 | $0.69bn | $4.4m | $4.7m |
| Stage 3 | 847 | $0.22bn | $7.7m | $7.7m |
| **Total** | 114,669 | $24.95bn | **$15.7m (0.06%)** | **$35.7m (0.14%)** |

CECL reserves are about 2.3x IFRS 9 because CECL books lifetime losses on every loan from day one,
while IFRS 9 Stage 1 holds only 12 months of expected loss.

**Capital:** one-year Monte Carlo expected loss $11.3m and 99.9% VaR $102.8m, against Basel IRB
capital of $206.8m. The regulatory formula is about twice as conservative, mainly because of the
downturn LGD and the 10% LGD floor.

Scenarios in this run are the built-in illustrative paths, not the Fed's published scenarios.
Full results: [`outputs/model_documentation.md`](outputs/model_documentation.md) and
[`outputs/charts`](outputs/charts).

![PD backtest](outputs/charts/04_pd_backtest.png)
![ECL by scenario](outputs/charts/08_ecl_by_scenario.png)

---

## 1. Set up (Windows + Anaconda)

1. Unzip this folder to `C:\Users\dhruv\Desktop\Quant Projects\credit-loss-engine`
2. Open **Anaconda Prompt** and create a separate environment for the project:

```
conda create -n creditrisk python=3.11 -y
conda activate creditrisk
cd "C:\Users\dhruv\Desktop\Quant Projects\credit-loss-engine"
pip install -r requirements.txt
```

Libraries installed: numpy, pandas, scipy, statsmodels, scikit-learn, matplotlib, openpyxl,
pyyaml, streamlit, plotly. To use Spyder in this environment too: `conda install spyder -y`.

## 2. Self-test (2 minutes, no data needed)

```
python run_pipeline.py --synthetic
```

This generates **synthetic** files in the exact Freddie Mac layout and runs every step. It proves
your setup works. The numbers it produces are fake (every chart is stamped "SYNTHETIC TEST DATA").
Results go to `outputs_synthetic\`.

## 3. Get the real data

**Freddie Mac Single-Family Loan-Level Dataset** (free)
1. Register and log in: https://www.freddiemac.com/research/datasets/sf-loanlevel-dataset
2. Download the **sample** files for 2005 to 2024 (`sample_2005.zip` ... `sample_2024.zip`). Each
   holds 50,000 randomly selected loans with their full monthly history.
3. Unzip them so these files sit directly in `data\freddie\`:
   `sample_orig_2005.txt`, `sample_perf_2005.txt`, `sample_orig_2006.txt`, ...

The full quarterly files (`historical_data_2005Q1.txt` + `historical_data_time_2005Q1.txt`) also
work, but they are very large. Start with the sample files.

**FRED** is downloaded automatically on the first run (unemployment, 30-year mortgage rate, FHFA
national and state house price indices) and cached in `data\cache\fred`. No key is needed. If you
want to use your FRED API key, paste it into `config.yaml` (`fred: api_key:`).

**Fed stress test scenarios (recommended)**: from the Federal Reserve's stress test page, download
the supervisory scenario tables for domestic variables (Baseline and Severely Adverse, CSV), save
them in `data\scenarios\` and set the two paths in `config.yaml` under `scenarios: fed_files:`.
Without them the engine uses built-in illustrative paths and says so on every output.

## 4. Run

```
python run_pipeline.py
```

With `max_loans_per_vintage: 20000` (the default) expect roughly 5 to 15 minutes on a laptop the
first time. Parsed loan data is cached, so later runs are faster. Set it to `null` to use all
50,000 loans per year.

In **Spyder**: open `run_pipeline.py`, make sure the `creditrisk` environment is active, press Run.
For the self-test: Run > Configuration per file > Command line options: `--synthetic`.
In **VS Code**: select the `creditrisk` interpreter, open a terminal in the folder, run the command.

## 5. Outputs (`outputs\`)

| File | What it is |
|---|---|
| `credit_loss_engine_results.xlsx` | ECL by stage / scenario / vintage / state, PD term structure, credit VaR, scorecard points and WoE tables, all model coefficients, validation, backtests, loan-level results |
| `model_documentation.md` | Auto-generated model documentation in SR 11-7 structure with all results filled in |
| `charts\*.png` | ROC, IV, bad rate by score, PD backtest, LGD by LTV, scenarios, PD term structure, ECL by scenario, loss distribution |
| `dashboard\results.pkl` | Data for the dashboard |

Dashboard: `streamlit run dashboard/app.py` (change the scenario weights and switch IFRS 9 / CECL live).

## 6. Methodology in one page

* **Default**: 90+ DPD, REO, or liquidation (third-party sale, short sale, REO disposition, note sale).
* **Scorecard**: 36-month bad flag; monotonic WoE binning, IV screen, correlation filter, logistic
  regression with wrong-sign / p-value elimination; 600 points = 50:1 odds, 20 PDO. Out-of-time
  test on 2015+ vintages. Gradient boosting challenger on raw variables.
* **PD / prepayment**: annual loan snapshots, 12-month outcome (discrete-time hazard). Drivers:
  score, delinquency, mark-to-market LTV (state FHFA index), loan age, forward unemployment and its
  change, state house price growth, refinance incentive, modification. Out-of-time from 2019.
* **LGD**: P(cure) logit x severity fractional logit on Freddie Mac's realised Actual Loss.
* **EAD**: scheduled amortisation; prepayment enters through survival.
* **ECL**: marginal PD x EAD x LGD summed over each loan's remaining life, per scenario, then
  weighted (60 / 30 / 10). 3-year reasonable and supportable period, 2-year reversion to long-run.
* **Staging**: Stage 3 = 90+ DPD; Stage 2 = 30+ DPD, modified, or annualised lifetime PD > 2x
  origination and +20 bps. CECL = lifetime ECL for every loan.
* **Capital**: Basel IRB mortgage formula (rho 0.15, downturn LGD, 10% floor) vs Monte Carlo with a
  national factor plus state factors, where house prices move with the factor so LGD rises in the
  same draws where defaults rise.

All settings live in `config.yaml`.

## 7. Project layout

```
run_pipeline.py          entry point
config.yaml              every assumption in one place
src/cle/
  data_freddie.py        Freddie Mac parser, default flags, snapshots, LGD sample
  data_macro.py          FRED download/cache, monthly alignment, house price ratios
  scenarios.py           Fed / illustrative scenarios, R&S period and reversion
  features.py            shared model features (same code for training and projection)
  scorecard.py           WoE binning, IV, logistic scorecard, points, challenger
  models.py              PD, prepayment, two-stage LGD
  ecl.py                 lifetime projection, staging, IFRS 9 / CECL
  credit_var.py          IRB capital and Monte Carlo credit VaR
  validation.py          AUC/Gini/KS, PSI, calibration, Jeffreys, Hosmer-Lemeshow, backtests
  reporting.py           charts, Excel, model documentation
  synthetic.py           synthetic Freddie-format test data (self-test only)
dashboard/app.py         Streamlit dashboard
```

## 8. Troubleshooting

* **"No Freddie Mac files found"**: the .txt files must be directly inside `data\freddie`, not in
  sub-folders, and unzipped.
* **Parser looks wrong** (e.g. 0% defaults): Freddie Mac occasionally adds columns. Compare
  `ORIG_COLS` / `SVCG_COLS` at the top of `src/cle/data_freddie.py` with the current "File Layout"
  PDF on the Freddie Mac site.
* **Memory errors**: lower `max_loans_per_vintage` or `pd_model: max_rows`.
* **FRED download fails**: check your internet connection; once downloaded, the cache is reused.

## 9. Extensions

* **Corporate PD with WRDS**: Compustat fundamentals + CRSP prices, Merton distance-to-default and a
  Shumway hazard model, defaults from CRSP delisting codes. This adds a corporate and private credit
  angle to the mortgage engine.
* **FactSet**: bond spreads to calibrate market-implied PDs and compare them with model PDs.
* Delinquency roll-rate model, state unemployment, discounted workout LGD.

Do not commit the `data\` folder to GitHub: Freddie Mac's terms do not allow redistributing the
data. The `.gitignore` already excludes it.
