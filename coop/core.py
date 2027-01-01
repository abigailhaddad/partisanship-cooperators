"""Loading and the paper's method."""
import numpy as np
import pandas as pd

from .download import DATA

PARTY = {100: "D", 200: "R"}
# Delegates and the Resident Commissioner: not counted by the paper.
NONSTATE = {"DC", "PR", "GU", "VI", "AS", "MP", "PI", "AK_T", "HI_T"}
YEA, NAY = 1, 6


def load(c, switcher_rule="first"):
    """Return (votes, members) with one row per person.

    Votes are recorded yea/nay only. The President's positions and delegates are
    dropped. Party switchers have two Voteview records; they are merged on
    bioguide_id and take the party they held at their first vote ("first") or
    cast the most votes under ("majority").
    """
    v = pd.read_csv(DATA / f"H{c:03d}_votes.csv", usecols=["chamber", "rollnumber", "icpsr", "cast_code"])
    m = pd.read_csv(DATA / f"H{c:03d}_members.csv")
    m = m[(m.chamber == "House") & ~m.state_abbrev.isin(NONSTATE)].drop_duplicates("icpsr", keep="last")
    m = m.set_index("icpsr")
    v = v[(v.chamber == "House") & v.icpsr.isin(m.index) & v.cast_code.isin([YEA, NAY])].copy()
    m["key"] = m.bioguide_id.fillna(m.index.to_series().astype(str))
    seen = v.groupby("icpsr").rollnumber.agg(["min", "size"]).reindex(m.index)
    m["first"], m["cast"] = seen["min"], seen["size"].fillna(0)
    order = m.sort_values("first") if switcher_rule == "first" else m.sort_values("cast", ascending=False)
    people = order.drop_duplicates("key").set_index("key")
    v["key"] = v.icpsr.map(m.key)
    assert not v.duplicated(["rollnumber", "key"]).any(), f"{c}: one person voted twice on a roll call"
    people["party"] = people.party_code.map(PARTY).fillna("I")
    return v[["rollnumber", "key", "cast_code"]], people.sort_index()


class Pairs:
    """Every unordered pair of members, with the number of votes cast the same way."""

    def __init__(self, votes, members):
        wide = votes.pivot(index="key", columns="rollnumber", values="cast_code").reindex(members.index)
        Y = (wide.values == YEA).astype(np.float32)
        N = (wide.values == NAY).astype(np.float32)
        self.i, self.j = np.triu_indices(len(wide), 1)
        self.agree = (Y @ Y.T + N @ N.T)[self.i, self.j].astype(int)
        cast = Y + N
        self.shared = (cast @ cast.T)[self.i, self.j].astype(int)
        party = members.party.values
        pi, pj = party[self.i], party[self.j]
        self.dd = (pi == "D") & (pj == "D")
        self.rr = (pi == "R") & (pj == "R")
        self.sp = self.dd | self.rr
        self.cp = ((pi == "D") & (pj == "R")) | ((pi == "R") & (pj == "D"))  # no Independents

    def appearances(self, mask, n_members):
        return np.bincount(np.r_[self.i[mask], self.j[mask]], minlength=n_members)


def threshold(cp, sp):
    """Where the cross-party and same-party probability densities cross: the cut
    that maximizes CDF(cross-party) minus CDF(same-party). A pair counts as a cooperator
    when its agreements are at or above it: the
    paper's cooperator counts only come out that way."""
    top = max(cp.max(), sp.max()) + 2
    F = np.cumsum(np.bincount(cp, minlength=top)) / len(cp)
    G = np.cumsum(np.bincount(sp, minlength=top)) / len(sp)
    return int(np.argmax(F - G))
