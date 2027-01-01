"""Write QUESTIONS.md: each question about the paper with the numbers behind it.

Every number is computed here or parsed from the published files. Quotes are
checked against the article text, so a misquote stops the run.
"""
import html
import inspect
import re
from pathlib import Path

import numpy as np
import pandas as pd

from . import paper
from .core import Pairs, load, threshold as crossing
from .download import DATA, DOI, PAPER, ROOT

RECODE = {105: ("MILLER, George", "CA"), 106: ("MILLER, George", "CA")}


def quote(text, q):
    assert q in text, f"not in the article: {q}"
    return f"> {q}"


def nth(c):
    return f"{c}{'th' if 10 <= c % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(c % 10, 'th')}"


def code(*functions):
    """Links to the exact lines of each function, recomputed on every run."""
    out = []
    for f in functions:
        lines, start = inspect.getsourcelines(f)
        path = Path(inspect.getsourcefile(f)).resolve().relative_to(ROOT).as_posix()
        out.append(f"[`{f.__name__}`]({path}#L{start}-L{start + len(lines) - 1})")
    return "Code: " + ", ".join(out)


def pair_totals(t1):
    """Cross-party and same-party pairs implied by Table 1's Democrats and Republicans."""
    cross = int((t1.D * t1.R).sum())
    same = int((t1.D * (t1.D - 1) // 2 + t1.R * (t1.R - 1) // 2).sum())
    return cross, same


def cooperator_share(t1):
    """Cooperators / (D x R), and a check that Table 1 prints half of it in every row."""
    share = t1.coop / (t1.D * t1.R)
    assert ((t1.prob - share / 2).abs() <= 0.0006).all()
    return share


def md(rows, head):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(out + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def coop_mask(p, party, threshold, strict=False, independents=False):
    pi, pj = party[p.i], party[p.j]
    cp = ((pi == "D") & (pj == "R")) | ((pi == "R") & (pj == "D"))
    if independents:
        cp |= (pi == "I") != (pj == "I")
    return cp & ((p.agree > threshold) if strict else (p.agree >= threshold))


def recoded(m, c):
    name, state = RECODE[c]
    hit = m.bioname.str.startswith(name) & (m.state_abbrev == state)
    assert hit.sum() == 1 and m.party[hit].iloc[0] == "D", (c, name)
    party = m.party.copy()
    party[hit] = "R"
    return party.values, int(np.flatnonzero(hit)[0])


def abstain_as_nay(c, m, threshold):
    """Cooperators if every sitting member who did not vote yea counts as nay."""
    v = pd.read_csv(DATA / f"H{c:03d}_votes.csv")
    ids = pd.read_csv(DATA / f"H{c:03d}_members.csv")
    key = dict(zip(ids.icpsr, ids.bioguide_id.fillna(ids.icpsr.astype(str))))
    v = v[(v.chamber == "House") & (v.cast_code != 0)].assign(key=lambda d: d.icpsr.map(key))
    wide = v.pivot_table(index="key", columns="rollnumber", values="cast_code", aggfunc="min").reindex(m.index).values
    yea = (wide == 1).astype(np.float32)
    nay = (~np.isnan(wide) & (wide != 1)).astype(np.float32)
    i, j = np.triu_indices(len(m), 1)
    agree = (yea @ yea.T + nay @ nay.T)[i, j]
    party = m.party.values
    cp = ((party[i] == "D") & (party[j] == "R")) | ((party[i] == "R") & (party[j] == "D"))
    return int((cp & (agree >= threshold)).sum())


def main(res):
    t1, s1, table = res["t1"], res["s1"], res["table"]
    article = (PAPER / "article.xml").read_text()
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", "", article)).split())
    names = ("strict", "at", "independents", "abstain")
    counts = {k: {} for k in names}
    for c in t1.index:
        a = res["arrays"][c]
        m, p, T = a["members"], a["pairs"], t1.threshold[c]
        party = m.party.values
        counts["strict"][c] = int(coop_mask(p, party, T, strict=True).sum())
        counts["at"][c] = int(coop_mask(p, party, T).sum())
        counts["independents"][c] = int(coop_mask(p, party, T, independents=True).sum())
        counts["abstain"][c] = abstain_as_nay(c, m, T)
    n = pd.DataFrame(counts)
    paper_n = t1.coop

    def fit(col):
        gap = (n[col] / paper_n - 1).abs()
        return int((n[col] == paper_n).sum()), f"{100 * gap.median():.1f}%"

    miller = []
    for c in RECODE:
        a = res["arrays"][c]
        m, p, T = a["members"], a["pairs"], t1.threshold[c]
        party, k = recoded(m, c)
        row = s1[(s1.congress == c) & (s1.surname == "Miller") & (s1.state == "CA")].iloc[0]
        as_r = coop_mask(p, party, T)
        miller.append((nth(c), row.who, paper_n[c], counts["at"][c], int(as_r.sum()),
                       row.appearances, int(p.appearances(as_r, len(m))[k])))

    cross, same = pair_totals(t1)
    share = cooperator_share(t1)
    top = share.loc[[c for c in t1.index if t1.prob[c] == t1.prob.max()]].index[0]

    parts = [
        "# Questions about Andris et al. 2015",
        f"[Paper](https://doi.org/{DOI}). Our numbers use [Voteview](https://voteview.com/data) data and "
        "[this code](coop/questions.py). Quoted text is from the paper.",

        "## 1. Does \"above the threshold\" include pairs at the threshold?",
        quote(text, "Cross-party (CP) pairs above the threshold value (Table 1) are distinguished as cooperators."),
        md([("At or above", *fit("at")), ("Strictly above", *fit("strict"))],
           ("Our count", f"Exact matches, of {len(t1)}", "Median gap")),
        md([(nth(c), t1.threshold[c], paper_n[c], n["at"][c], n["strict"][c]) for c in t1.index],
           ("Congress", "Threshold", "Table 1", "At or above", "Strictly above")),
        code(load, Pairs, coop_mask),

        "## 2. Is George Miller (CA-7) a Republican in the counts?",
        "S1 Table:",
        md(miller, ("Congress", "S1 Table entry", "S1 total", "Our total, Miller D", "Our total, Miller R",
                    "S1 appearances", "Ours, Miller R")),
        code(paper.s1_table, recoded, coop_mask),

        "## 3. Number of pairs",
        quote(text, "There are a total of 3,424,343 cross-party (CP) pairs"),
        md([("Cross-party", "3,424,343", f"{cross:,}"), ("Same-party", "2,239,357", f"{same:,}")],
           ("Pairs, 81st-112th", "Paper", "From Table 1's Democrats and Republicans")),
        code(paper.table1, pair_totals),

        "## 4. The probability column",
        quote(text, "Probability of a CP pair Appearing Above the Threshold"),
        quote(text, "at least 10% of CP pairs agreed on more issues than SP pairs"),
        md([(nth(top), t1.coop[top], f"{t1.D[top]} x {t1.R[top]}", f"{100 * share[top]:.1f}%",
             f"{100 * t1.prob[top]:.1f}%")],
           ("Congress", "Cooperators", "D x R", "Cooperators / (D x R)", "Table 1")),
        f"All {len(t1)} rows are half of cooperators / (D x R).",
        code(paper.table1, cooperator_share),

        "## 5. Abstentions and Independents",
        quote(text, "Abstentions are relatively rare, and are counted as \u2018nays\u2019"),
        quote(text, "Independents are rare and are included as CP with all other non-Independents."),
        md([("Yea and nay only, no Independents", *fit("at")),
            ("Yea and nay only, Independents cross-party", *fit("independents")),
            ("Abstentions as nay, no Independents", *fit("abstain"))],
           ("Our count (at or above)", "Exact matches", "Median gap")),
        code(coop_mask, abstain_as_nay),

        "## 6. How was the threshold calculated?",
        quote(text, "a threshold value is defined as the crossing point between dueling frequency "
                    "distributions (i.e. histograms) of CP and SP pair roll call agreements"),
        f"We match {int((table.threshold[t1.index] == t1.threshold).sum())} of {len(t1)}, using the largest "
        "gap between the cumulative distributions.",
        md([(nth(c), t1.threshold[c], table.threshold[c]) for c in t1.index], ("Congress", "Table 1", "Ours")),
        code(crossing),

        "## 7. Which vote files?",
        quote(text, "as provided by the United States Office of the Clerk of the U.S. House of Representatives via Govtrak"),
        "Gaps over 2%, counting at or above:",
        md([(nth(c), paper_n[c], n["at"][c], f"{100 * (n['at'][c] / paper_n[c] - 1):+.1f}%",
             t1.votes[c], table.votes[c]) for c in t1.index if abs(n["at"][c] / paper_n[c] - 1) > .02],
           ("Congress", "Table 1", "Ours", "Gap", "Votes, Table 1", "Votes, ours")),
        code(load, coop_mask),
    ]
    (ROOT / "QUESTIONS.md").write_text("\n\n".join(parts) + "\n")
    print("QUESTIONS.md written")
