# Cross-party voting in the U.S. House

How often do a Democrat and a Republican vote together as much as two members of the same party?

This tries to reproduce [Andris et al. 2015](https://doi.org/10.1371/journal.pone.0123507), which covers 1949-2012, and adds the Congresses since.

- What has changed since the paper: [CHANGES.md](CHANGES.md)
- Questions about the paper: [QUESTIONS.md](QUESTIONS.md)

## Method

- For each Congress, count how often each pair of members voted the same way (yea or nay).
- Find the threshold: the number of agreements where the cross-party and same-party distributions cross.
- A Democrat and a Republican at or above it are "cooperators."

Choices that affect the numbers:

- Delegates and the President are left out. Independents are in no pair.
- A member who switched parties keeps the party of their first vote that Congress.
- Pairs that never voted the same way are left out of the averages and Figure 1.

## Run

    uv run python run.py

This downloads the data, writes results to `out/`, writes `QUESTIONS.md` and runs the checks.
It needs [uv](https://docs.astral.sh/uv/) and `pdftotext`.
Add `--refresh` to get the newest data.

## Data

- Votes and members: [Voteview](https://voteview.com/data)
- Bills through 2022: [Brookings](https://www.brookings.edu/wp-content/uploads/2024/11/6-1-Full.pdf)
- Bills since 2023: [GovInfo](https://www.govinfo.gov/bulkdata/BILLSTATUS)

## Limits

- My numbers do not match the paper's in every Congress.
- Procedural and unanimous votes count like any other.
- Members who miss votes agree with others less often.
- The newest bill counts may still change.

## Figures

![Agreements per pair](out/fig1_pair_agreement.png)

![Cooperator networks](out/fig2_networks.png)

![Disagreement and cooperators over time](out/fig3_over_time.png)

![Bills and cooperators](out/fig4_bills.png)

![Agreement rates](out/fig_agreement_rates.png)
