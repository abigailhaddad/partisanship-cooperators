# Cross-party "cooperators" in the U.S. House

How often do a Democrat and a Republican vote together more than a typical same-party pair?
Reproduces Andris et al. 2015, [The Rise of Partisanship and Super-Cooperators in the U.S. House of Representatives](https://doi.org/10.1371/journal.pone.0123507) (81st-112th Congresses), and extends it through the 119th.

Questions about the paper: [QUESTIONS.md](QUESTIONS.md).

## Run

    uv run python run.py            # download, compute, figures, checks
    uv run python run.py --refresh  # also re-download the newest Congress

Needs `pdftotext` (poppler) on the PATH.

The first run downloads the inputs into `data/`. Results go to `out/`.
A new Congress is added by extending `CONGRESSES` in `coop/download.py`.

## Sources

- Roll calls and members: [Voteview](https://voteview.com/data)
- Paper tables and supplements: PLOS
- Bills, 81st-117th: [Brookings Vital Statistics, Table 6-1](https://www.brookings.edu/wp-content/uploads/2024/11/6-1-Full.pdf)
- Bills, 118th on: [GovInfo bill status](https://www.govinfo.gov/bulkdata/BILLSTATUS), compared with Senate
  [Résumés of Congressional Activity](https://www.senate.gov/legislative/ResumesofCongressionalActivity1947present.htm)
- Spot check: [House Clerk](https://clerk.house.gov/Votes) roll call XML

Inputs are pinned by SHA-256 in `data_sha256.txt`; a changed file stops the run.

## Method

- Recorded yea and nay votes only. Delegates and the President are excluded.
- A pair agrees when both vote yea or both vote nay.
- Cross-party pairs are Democrat-Republican. Independents are in no pair.
- The threshold is where the cross-party and same-party probability densities cross. Pairs at or above
  it are cooperators.
- Pairs that never voted the same way are left out of the averages and Figure 1, as in the paper.
- A party switcher is one person, with the party held at their first vote of that Congress.

## Where this differs from the paper

- The paper says abstentions count as nays. Yea and nay only is what matches its tables.
- Data comes from Voteview, not GovTrak, so member and vote counts differ slightly.
- The paper does not say whether a pair exactly at the threshold counts. It is counted here,
  because that reproduces most of the paper's numbers. A few single-member counts (for example
  Griffith in the 111th) fit "strictly above" better.
- The paper does not apply one rule to party switchers. Each difference is listed by the checks or in `out/table1_vs_paper.csv`.
- Errors in the paper are reproduced as checks in `coop/verify.py`.
- Figure 2 draws only the largest connected group, with a different layout algorithm.
- Figure 4 axes use base-10 logs, which reproduces the paper's printed slopes.

## Weaknesses

- Bill counts come from two sources: Brookings through the 117th, GovInfo after.
- The newest Congress's bill counts may still change.
- Procedural and unanimous votes are counted like any other.
- Agreement counts depend on attendance. `out/table1.csv` also has rate-based columns.
- The Clerk comparison is a sample, and covers only recent Congresses.

## Figures

![fig1_pair_agreement](out/fig1_pair_agreement.png)

![fig2_networks](out/fig2_networks.png)

![fig3_over_time](out/fig3_over_time.png)

![fig4_bills](out/fig4_bills.png)

![fig_agreement_rates](out/fig_agreement_rates.png)
