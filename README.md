# Treasury yield-curve factor stability

Research repository for a study of whether fixed factor loadings describe the U.S. Treasury yield curve. The primary analysis is the **full-sample** Su–Wang (2017) stability test, with Monte Carlo checks of its size and power at Treasury-like dimensions. Because Treasury residuals are strongly persistent, the current method is **BT-GLS J**: the Su–Wang test built on Breitung and Tenhofen's (2011) GLS estimator for factor models with autocorrelated errors. Locating a break is a secondary step and is not yet part of the results.

> **Current result (1 December 2026).** Embedding BT's two GLS steps in the Su–Wang test removes the false rejections caused by persistent errors. With AR(0.6) errors and constant loadings, the original test rejects 100% of panels and BT-GLS J 3–4%. When error volatility rises unevenly across maturities, the BT factor step cuts JKV false rejections from 26–30% to 5–8.5%. Power at equal size is the same or higher. On real data, constant three-factor loadings are robustly rejected across regimes (1970–2009, 1982–2007, 2010–2026) but not within 1990–2009.

> **Manuscript status:** [AI-written working draft](paper/working_draft.pdf), not peer reviewed; numerical results and interpretations require author and adviser verification. Its Section 7 describes the week-12 sieve-AR GLS-J test and has **not yet been updated** to BT-GLS J; the notebook and slides are current. Open limits of BT-GLS J: size 8.5–16.5% under ARMA or measurement-error noise, a theory sketch with two missing steps, and exploratory (not pre-registered) empirics.

## Start here

| Item | Content |
| --- | --- |
| [Research notebook](notebook/research_notebook.ipynb) | **Main working record.** Every step from the week-9 benchmark to the final BT-GLS J test (Section 13, weeks 13–14), with figures, tables and conclusions, in order. Reads committed results and runs short live examples. |
| [Main slides: full storyline](slides/Research_Update_Full_Storyline.pptx) | 30 slides in four parts: question and benchmark, why persistent errors break the test, the final BT-GLS J (size and power in separate tables), real data and open questions. |
| [Weekly report, 1 Dec 2026](slides/Weekly_Report_2026-12-01.pptx) | The current 5-slide mentor report (weeks 13–14). |
| [Weekly quick take, 25 Nov 2026](slides/Weekly_Quick_Take_2026-11-25.pptx) | The previous seven-page weekly update, kept as a record. |
| [Paper PDF](paper/working_draft.pdf) · [LaTeX](paper/working_draft.tex) | Full research argument; Section 7 is the serial-correlation-robust test. Explicitly marked as an AI-written draft. |
| [Key findings](results/key_findings.md) · [week-9 tables](results/final_tables.md) · [serial-correlation tables](results/serial_robust_tables.md) | Results in prose and frozen tables. |
| [Figure guide](figures/README.md) | Fourteen figures, their data sources, and how to read them. |
| [Data](data/README.md) · [calibration](calibration/) | Public H.15 monthly yields, a labeled synthetic panel, and fitted calibration parameters. |
| [Reference](references/README.md) | Su and Wang (2017) and the literature used by the new test. |
| [Week 9 handover slides](slides/Week_9_handover.pptx) | The original 24-slide week-9 deck, kept for the record. |

## Five Python files

| File | Purpose |
| --- | --- |
| [`sw_test.py`](code/sw_test.py) | Local and global PCA, test statistic, paper-style independent-month covariance bootstrap, and early stopping. This is an equation-based implementation, not the authors' MATLAB program. |
| [`simulation.py`](code/simulation.py) | Calibrated three-factor null and three-to-four-factor DGPs, fixed seed blocks, full-sample experiment runner, size/power/dating metrics. |
| [`dating.py`](code/dating.py) | Sequential scan, rolling windows, split methods, and two experimental AR(1) bootstraps. |
| [`serial_robust.py`](code/serial_robust.py) | The final **BT-GLS J** test (`bt_gls_j_test`; `--method bt` in `run.py`), the week-12 sieve-AR GLS-J test (`gls_j_test`), the 33 serial-error DGP scenarios, a resumable Monte Carlo runner, and the Treasury empirical samples. |
| [`run.py`](code/run.py) | Command line entry point: benchmarks, synthetic panel, all fourteen figures, and the new serial-error benchmark and empirical commands. |

`serial_robust.py` is a consolidation of the exploratory serial-correlation code. On 40 simulated panels (two calibrations, ten scenarios) it reproduces the exploratory code exactly: identical bootstrap p-values, 5% decisions, numbers of bootstrap draws and AR orders ([check](results/serial/port_equivalence.csv)). The week-9 refactor was checked the same way against the old weekly scripts.

## Reproduce

```bash
python -m pip install -r requirements.txt
python code/run.py figures
python code/run.py synthetic-data --dataset jkv --setup break --tau 240 --seed 100000
python code/run.py benchmark --dataset jkv --reps 10 --bootstrap 49 --jobs 1
python code/run.py serial-benchmark --scenarios null_ar06,alt_load_ar06 --reps 10 --bootstrap 199 --jobs 4
python code/run.py serial-empirical --bootstrap 999
jupyter nbconvert --to notebook --execute --inplace notebook/research_notebook.ipynb
```

The small benchmarks are smoke runs; they do **not** reproduce the frozen 250- and 500-panel tables. `serial-benchmark` uses the same seeds as the summarised runs, so `--reps 250` reproduces a cell of [`results/serial/final_method_size_power.csv`](results/serial/final_method_size_power.csv) at a computational cost. Benchmarks write resumable per-replication files in ignored `results/cells/`. `python code/run.py figures` uses committed tables and public input data only. The slides are rebuilt with `python slides/build_slides.py`.

## Interpretation and data boundary

Under independent simulated monthly errors, the final-seed full-sample 5% test has **3.8% size** on no-break panels and **100% power** against the calibrated full-strength fourth factor at three planted dates. Su and Wang's published power designs keep the factor count fixed and vary loadings; our three-to-four-factor power values are therefore not numerically comparable with theirs.

The JKV-based residuals have median lag-one autocorrelation about 0.63 (0.73 for the Treasury CMT panel). With AR(0.3) errors and no change, the original bootstrap rejects 62–95% of panels; the same happens in Su and Wang's own DGP 1 (2% → 88%). Narrowing the bandwidth reduces residual autocorrelation but raises false rejections, and AR(1) bootstraps restore size only by losing most power.

**Week 12: sieve-AR GLS-J.** Filtering each maturity's errors with an AIC-chosen AR model before the Su–Wang comparison (Breitung–Tenhofen's loading step) brought size to 0.8–7.6% in 27 of 32 null cells. Its bootstrap was later found to be too cautious (below), and its exploratory 1990–2009 rejections are superseded.

**Weeks 13–14: BT-GLS J (final).** The test adds Breitung–Tenhofen's factor step (cross-section WLS with weights 1/mean(e²), eqs. 18 and 21 of their working paper) and a centred, standardised GLS form of the Su–Wang statistic. The wild sieve bootstrap now repeats the demeaning and standardisation of the data; without that step the bootstrap null sat about 0.75 s.d. to the right and every earlier bootstrap test was conservative. Each BT step was assessed on its own on the same panels: the loading step takes AR(0.6) size from 100% (original test) to 3.0% / 4.0% (JKV / Treasury); the factor step takes JKV size under uneven volatility change from 26–30% (principal-component factors) to 5–8.5%. Final method: size 2–7.5% in 18 of 28 null cells; 8.5–16.5% under ARMA or measurement-error errors, true rank 4 with iid errors (JKV) and maturity-specific volatility change on the eight-maturity panel, where leave-one-out factors are the robustness check. Raw power is 10–30 points above week 12. At the 1% level every null cell is at most 3.5% (JKV) / 5.5% (Treasury), so p < 0.01 is the robust-rejection rule. On standardised data, constant three-factor loadings are rejected robustly over 1970–2009, 1982–2007 and 2010–2026, but not within 1990–2009 (JKV p = 0.13; Treasury p = 0.032, leave-one-out 0.056). An interim week-13 version (wrong factor weights, uncentred data, conservative bootstrap) reported different numbers; they are withdrawn. See Table T in [serial_robust_tables.md](results/serial_robust_tables.md).

The raw CRSP/Fama–Bliss yield panel is not redistributed; JKV empirical p-values are frozen results. Treasury results are rerun from the committed H.15 file. Source details and the H.15 sample boundary are in [data/README.md](data/README.md).
