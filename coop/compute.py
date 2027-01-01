"""Compute every number and write the CSVs in out/."""
import unicodedata

import numpy as np
import pandas as pd

from . import paper
from .core import Pairs, load, threshold
from .download import CONGRESSES, ROOT

OUT = ROOT / "out"
MIN_SHARED = 0.25  # rate version: ignore pairs sharing fewer than this fraction of votes


def plain(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper()


def congress(c, t1, rule):
    v, m = load(c, rule)
    p = Pairs(v, m)
    own = threshold(p.agree[p.cp], p.agree[p.sp])
    coop = p.cp & (p.agree >= own)
    at_paper = p.cp & (p.agree >= t1.threshold[c]) if c in t1.index else coop
    votes = v.rollnumber.nunique()
    # As in the paper, pairs that never voted the same way are left out of the averages.
    met = p.agree > 0
    ok = p.shared >= MIN_SHARED * votes
    rate = np.rint(1000 * p.agree / np.maximum(p.shared, 1)).astype(int)
    rate_thr = threshold(rate[p.cp & ok], rate[p.sp & ok])
    row = dict(
        congress=c, year=1789 + 2 * (c - 1),
        D=int((m.party == "D").sum()), R=int((m.party == "R").sum()), I=int((m.party == "I").sum()),
        votes=votes, cp=p.agree[p.cp & met].mean(), dd=p.agree[p.dd & met].mean(), rr=p.agree[p.rr & met].mean(),
        threshold=own, coop=int(coop.sum()), cp_pairs=int(p.cp.sum()), sp_pairs=int(p.sp.sum()),
        share=coop.sum() / p.cp.sum(),
        coop_at_paper_threshold=int(at_paper.sum()) if c in t1.index else None,
        members_in_coop=int((p.appearances(coop, len(m)) > 0).sum()),
        cp_disagree=(p.shared - p.agree)[p.cp & met].mean(),
        cp_agree_rate=(p.agree[p.cp & ok] / p.shared[p.cp & ok]).mean(),
        sp_agree_rate=(p.agree[p.sp & ok] / p.shared[p.sp & ok]).mean(),
        rate_share=(rate[p.cp & ok] >= rate_thr).mean(), pairs_below_min_shared=int((~ok).sum()),
    )
    # Per-member appearances use the paper's threshold where it has one.
    n, total = p.appearances(at_paper, len(m)), int(at_paper.sum())
    people = [dict(congress=c, key=m.index[k], name=r.bioname, party=r.party, state=r.state_abbrev,
                   appearances=int(n[k]), total=total, pct=100 * n[k] / total)
              for k, r in enumerate(m.itertuples()) if n[k]]
    arrays = dict(members=m, pairs=p, coop=coop)
    return row, people, arrays


def match_s1(s1, people):
    """Match on Congress, state and surname; report anything not matched exactly once."""
    names = people.name.map(plain)
    out = []
    for r in s1.itertuples():
        hit = people[(people.congress == r.congress) & (people.state == r.state)
                     & names.str.startswith(plain(r.surname) + ",")]
        out.append(dict(congress=r.congress, who=r.who, paper=r.appearances, matches=len(hit),
                        ours=int(hit.appearances.iloc[0]) if len(hit) == 1 else None))
    return pd.DataFrame(out).astype({"ours": "Int64"})


def main():
    OUT.mkdir(exist_ok=True)
    t1, s1 = paper.table1(), paper.s1_table()
    rows, people, arrays, alt = [], [], {}, []
    for c in CONGRESSES:
        row, ppl, arr = congress(c, t1, "first")
        rows.append(row); people += ppl; arrays[c] = arr
        alt.append(congress(c, t1, "majority")[0])
    table = pd.DataFrame(rows).set_index("congress").astype({"coop_at_paper_threshold": "Int64"})
    people = pd.DataFrame(people)
    alt = pd.DataFrame(alt).set_index("congress")

    table.to_csv(OUT / "table1.csv")
    cmp = t1.join(table, lsuffix="_paper", rsuffix="_ours")
    cmp = cmp[[f"{k}_{s}" for k in ("D", "R", "votes", "cp", "dd", "rr", "threshold", "coop")
               for s in ("paper", "ours")] + ["coop_at_paper_threshold"]]
    cmp["gap_pct"] = 100 * (cmp.coop_at_paper_threshold - cmp.coop_paper) / cmp.coop_paper
    cmp["gap_pct_majority_rule"] = 100 * (alt.coop_at_paper_threshold[cmp.index] - cmp.coop_paper) / cmp.coop_paper
    cmp.to_csv(OUT / "table1_vs_paper.csv")
    m = match_s1(s1[s1.congress <= 112], people)
    m.to_csv(OUT / "s1_vs_paper.csv", index=False)
    people[people.pct >= 5].sort_values(["congress", "pct"], ascending=[True, False]).to_csv(
        OUT / "super_cooperators.csv", index=False)

    g, gm = cmp.gap_pct.abs(), cmp.gap_pct_majority_rule.abs()
    print(f"Table 1, {len(cmp)} Congresses, cooperators at paper threshold: median gap {g.median():.1f}%, "
          f"max {g.max():.1f}% ({g.idxmax()}th); majority-party rule: {gm.median():.1f}%, {gm.max():.1f}%")
    ok = m.dropna(subset=["ours"]); e = (ok.ours - ok.paper).abs() / ok.paper
    print(f"S1, {len(m)} entries through 112th: {len(ok)} matched, median gap {100 * e.median():.1f}%, "
          f"{int((e <= .05).sum())} within 5%, {int((e <= .10).sum())} within 10%")
    return dict(table=table, people=people, arrays=arrays, t1=t1, s1=s1, cmp=cmp, s1_match=m)


if __name__ == "__main__":
    main()
