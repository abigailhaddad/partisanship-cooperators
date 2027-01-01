"""Checks. Each one guards against a specific problem found while reproducing the paper.

Any FAIL stops the run with a non-zero exit. NOTE lines are differences from the
paper that are reported, not fixed.
"""
import collections, csv, random, re

import numpy as np

import pandas as pd

from . import bills, paper
from .core import NONSTATE, load, threshold
from .download import DATA, PAPER, VOTEVIEW, fetch

failures = []


def check(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        failures.append(what)


def inputs(t1, s1):
    frozen = pd.read_csv(PAPER / "table1.csv").set_index("congress")
    check(list(t1.index) == list(range(81, 113)), "paper Table 1 parsed: 32 Congresses, 81-112")
    check(all((t1[c] == frozen[c]).all() for c in frozen.columns),
          "Table 1 from article XML equals the earlier transcription, every cell")
    check(len(s1) == 86 and (s1.congress <= 112).sum() == 78,
          f"paper Table S1 parsed: {len(s1)} rows, {(s1.congress <= 112).sum()} through the 112th")


def loading(res):
    t, arrays = res["table"], res["arrays"]
    bad_pres = [c for c, a in arrays.items() if (a["members"].state_abbrev == "USA").any()]
    check(not bad_pres, "the President is not a member in any Congress")
    check(not any(a["members"].state_abbrev.isin(NONSTATE).any() for a in arrays.values()), "no delegates")
    check(all(a["members"].index.is_unique for a in arrays.values()), "one row per person (switchers merged)")
    check(t.I.max() <= 5 and all(not (a["pairs"].cp & a["pairs"].sp).any() for a in arrays.values()),
          "Independents are in neither cross-party nor same-party pairs")
    parties = {c: arrays[c]["members"].set_index("bioname").party for c in (104, 111)}
    check(parties[104]["TAUZIN, Wilbert Joseph (Billy)"] == "D" and parties[111]["GRIFFITH, Parker"] == "D",
          "switchers take the party held at their first vote")
    check(((t.cp_pairs == t.D * t.R) & (t.coop <= t.cp_pairs)).all(), "cross-party pairs equal D x R")


def paper_errors(res):
    t1 = res["t1"]
    half = (t1.prob - t1.coop / (t1.D * t1.R) / 2).abs() <= 0.0006
    check(half.all(), f"paper's probability column = half of coop/(D*R) in {half.sum()} of {len(t1)} rows")
    cp, sp = (t1.D * t1.R).sum(), (t1.D * (t1.D - 1) // 2 + t1.R * (t1.R - 1) // 2).sum()
    check(3_424_343 + 2_239_357 > cp + sp,
          f"paper states {3_424_343 + 2_239_357:,} pairs; its own Table 1 memberships allow {cp + sp:,}")
    # "expect" differs from the printed count where pairs exactly at the threshold fall
    # differently: these two fit "strictly above" better than the totals do.
    for c, printed, expect, who, state in ((105, 170, 171, "MILLER, George", "CA"),
                                           (106, 182, 182, "MILLER, George", "CA"),
                                           (111, 131, 135, "GRIFFITH, Parker", "AL")):
        a = res["arrays"][c]
        m, p = a["members"], a["pairs"]
        k = [n for n, r in enumerate(m.itertuples()) if r.bioname.startswith(who) and r.state_abbrev == state]
        assert len(k) == 1 and m.party.iloc[k[0]] == "D"
        party = m.party.copy(); party.iloc[k[0]] = "R"
        pi, pj = party.values[p.i], party.values[p.j]
        coop = (((pi == "D") & (pj == "R")) | ((pi == "R") & (pj == "D"))) & (p.agree >= t1.threshold[c])
        got = int(p.appearances(coop, len(m))[k[0]])
        check(got == expect, f"{c}th: coding {who} ({state}, here D) as R gives {got} pairs; paper prints {printed}")


def paper_rule(res):
    """Guards against going back to "strictly above": these published counts only
    come out exactly when a pair at the threshold is a cooperator."""
    cmp = res["cmp"]
    exact = [86, 87, 91, 100, 108, 109, 110, 112]
    off = [c for c in exact if cmp.coop_at_paper_threshold[c] != cmp.coop_paper[c]]
    check(not off, f"paper's cooperator counts reproduce exactly in {len(exact) - len(off)} of {len(exact)} Congresses {off or ''}")


def averages(res):
    """Guards against pairs with no agreements slipping back into the averages."""
    cmp = res["cmp"]
    err = pd.concat([(cmp[f"{k}_ours"] / cmp[f"{k}_paper"] - 1).abs() for k in ("cp", "dd", "rr")]).median()
    check(err < .004, f"average agreements vs paper: median gap {100 * err:.2f}%")


def recount(res):
    """Second implementation with the standard library only, every Congress."""
    t = res["table"]
    wrong = []
    for c in t.index:
        with open(DATA / f"H{c:03d}_members.csv") as f:
            mem = {str(int(float(r["icpsr"]))): r for r in csv.DictReader(f)
                   if r["chamber"] == "House" and r["state_abbrev"] not in NONSTATE}
        who = {k: r["bioguide_id"] or k for k, r in mem.items()}
        yes, no, start = collections.defaultdict(set), collections.defaultdict(set), {}
        with open(DATA / f"H{c:03d}_votes.csv") as f:
            for r in csv.DictReader(f):
                k = str(int(float(r["icpsr"])))  # some files write 20301.0
                if r["chamber"] != "House" or k not in mem or float(r["cast_code"]) not in (1, 6):
                    continue
                roll = int(float(r["rollnumber"]))
                (yes if float(r["cast_code"]) == 1 else no)[who[k]].add(roll)
                start[k] = min(start.get(k, roll), roll)
        party = {}
        for k in sorted(mem, key=lambda k: start.get(k, 10 ** 9)):
            party.setdefault(who[k], int(float(mem[k]["party_code"])))
        ids = sorted(party)
        cp, sp = [], []
        for x, a in enumerate(ids):
            for b in ids[x + 1:]:
                g = len(yes[a] & yes[b]) + len(no[a] & no[b])
                if {party[a], party[b]} == {100, 200}:
                    cp.append(g)
                elif party[a] == party[b] and party[a] in (100, 200):
                    sp.append(g)
        hc, hs = collections.Counter(cp), collections.Counter(sp)
        F = G = 0
        best = (-1, 0)
        for x in range(max(max(cp), max(sp)) + 1):
            F += hc[x]; G += hs[x]
            d = F / len(cp) - G / len(sp)
            if d > best[0] + 1e-12:
                best = (d, x)
        got = (best[1], sum(g >= best[1] for g in cp), len(cp))
        if got != (t.threshold[c], t.coop[c], t.cp_pairs[c]):
            wrong.append((int(c), got))
    check(not wrong, f"stdlib recount of threshold, cooperators, pair count: {len(t) - len(wrong)} of {len(t)} agree {wrong or ''}")


def bill_counts(res):
    t1, b, g, table = res["t1"], res["brookings"], res["govinfo"], res["bills"]
    check(list(b.index) == list(range(80, 118)) and ((b.passed / b.introduced - b.ratio).abs() < .0006).all(),
          "Brookings Table 6-1 parsed: 80th-117th, each printed ratio equals passed / introduced")
    printed = dict(introduced=(4.14e-5, .62), passed=(1.84e-5, .17), ratio=(-2.30e-5, .24))
    for col, (slope, r2) in printed.items():
        y = np.log10((b.passed / b.introduced if col == "ratio" else b[col]).loc[t1.index])
        got = np.polyfit(t1.coop, y, 1)[0], np.corrcoef(t1.coop, y)[0, 1] ** 2
        check(abs(got[0] / slope - 1) < .006 and abs(got[1] - r2) < .006,
              f"Figure 4 {col}: paper's slope {slope:.2e}, R² {r2}; refit {got[0]:.2e}, {got[1]:.3f}")
    both = b.index.intersection(g.index)
    for col in ("introduced", "passed"):
        gap = (g.loc[both, col] / b.loc[both, col] - 1).abs().max()
        check(gap < .005, f"GovInfo vs Brookings, {col}, {both.min()}th-{both.max()}th: largest gap {100 * gap:.2f}%")
    for s in bills.RESUMES:
        c, session = map(int, s.split("_"))
        start = 1789 + 2 * (c - 1)
        ours = bills.govinfo(c, f"{start + 1}-01-03") if session == 1 else bills.govinfo(c)
        theirs = bills.resume(s)
        if session == 2:
            theirs = tuple(map(sum, zip(theirs, bills.resume(f"{c}_1"))))
        got = ours["introduced"], ours["passed"]
        label = f"{c}th first session" if session == 1 else f"{c}th both sessions"
        check(all(abs(a / t - 1) < .005 for a, t in zip(got, theirs)),
              f"GovInfo vs Senate Resume, {label}: introduced {got[0]} vs {theirs[0]}, passed {got[1]} vs {theirs[1]}")
    last = table.index[-1]
    print(f"NOTE  {last}th bill counts run through {table.last_action[last]}")


def clerk(congresses=(113, 116, 117, 119), per=5):
    """Random roll calls compared member by member with the House Clerk's XML."""
    codes = {"Yea": 1, "Aye": 1, "Nay": 6, "No": 6}
    total, bad = 0, []
    for c in congresses:
        rc = pd.read_csv(DATA / f"H{c}_rollcalls.csv").dropna(subset=["clerk_rollnumber"])
        v = pd.read_csv(DATA / f"H{c}_votes.csv")
        m = pd.read_csv(DATA / f"H{c}_members.csv")
        # Voteview lists the President's positions as a member; the Clerk does not.
        ids = m[(m.chamber == "House")].set_index("icpsr").bioguide_id
        random.seed(20270101 + c)
        for k in random.sample(range(len(rc)), per):
            r = rc.iloc[k]
            name = f"{str(r.date)[:4]}_roll{int(r.clerk_rollnumber):03d}.xml"
            path = DATA / "clerk" / name
            fetch(f"https://clerk.house.gov/evs/{str(r.date)[:4]}/{name[5:]}", path)
            theirs = {b: codes[x] for b, x in re.findall(
                r'name-id="(\w+)".*?<vote>(.*?)</vote>', path.read_text(), re.S) if x in codes}
            sub = v[(v.rollnumber == r.rollnumber) & (v.chamber == "House") & v.cast_code.isin([1, 6])]
            ours = {ids[i]: int(x) for i, x in zip(sub.icpsr, sub.cast_code) if i in ids.index}
            assert len(theirs) > 300, name
            keys = set(theirs) | set(ours)
            total += len(keys)
            bad += [(name, b, theirs.get(b), ours.get(b)) for b in keys if theirs.get(b) != ours.get(b)]
    check(not bad, f"Clerk XML sample: {len(congresses) * per} roll calls, {total} member-votes, {len(bad)} disagree {bad[:4] or ''}")


def notes(res):
    cmp = res["cmp"]
    for col in ("D", "R", "votes"):
        d = cmp[f"{col}_ours"] - cmp[f"{col}_paper"]
        print(f"NOTE  {col}: matches paper in {(d == 0).sum()} of {len(d)} Congresses, largest difference {d.abs().max()}")
    big = cmp[cmp.gap_pct.abs() > 5]
    print("NOTE  cooperator gaps over 5%: " + ", ".join(f"{c}th {g:+.0f}%" for c, g in big.gap_pct.items()))
    m = res["s1_match"]
    off = m[m.ours.isna() | ((m.ours - m.paper).abs() > .1 * m.paper).fillna(False)]
    print(f"NOTE  S1 rows unmatched or off by over 10%: {len(off)}")
    if len(off):
        print(off[["congress", "who", "paper", "ours"]].to_string(index=False))


def main(res, online=True):
    failures.clear()
    inputs(res["t1"], res["s1"])
    loading(res)
    paper_errors(res)
    paper_rule(res)
    averages(res)
    recount(res)
    bill_counts(res)
    if online:
        clerk()
    else:
        print("SKIP  Clerk XML sample (--offline)")
    notes(res)
    if failures:
        raise SystemExit(f"{len(failures)} check(s) failed")
    print("all checks passed")
