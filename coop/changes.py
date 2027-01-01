"""Write CHANGES.md and its charts: what has changed since the paper's last Congress."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .compute import MIN_SHARED, OUT
from .download import DATA, ROOT

PARTY = {"D": "#2a78d6", "R": "#e34948"}
CROSS, SAME = "#4a3aa7", "#008300"
LAST = 112  # the paper's last Congress
SNAPSHOTS = (91, LAST)  # plus the newest
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"

# Applied only while these charts are drawn, so the other figures keep their own style.
STYLE = {"font.size": 11, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlelocation": "left", "axes.titlesize": 13}


def save(fig, name):
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def years(c):
    start = 1789 + 2 * (c - 1)
    return f"{start}-{str(start + 1)[2:]}"


def nth(c):
    return f"{c}{'th' if 10 <= c % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(c % 10, 'th')}"


def since_paper(ax, table):
    """Shade the Congresses the paper did not have."""
    ax.axvspan(table.year[LAST] + 1, table.year.iloc[-1] + 1, color="#f1f0ec", zorder=0)
    ax.text(table.year[LAST] + 2, .98, "since the paper", transform=ax.get_xaxis_transform(),
            va="top", fontsize=9, color=MUTED)
    ax.set_xlim(table.year.iloc[0] - 1, table.year.iloc[-1] + 1)
    ax.grid(axis="y", color=GRID, lw=.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def percent(ax):
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))


def agreement(table):
    fig, ax = plt.subplots(figsize=(10, 4.8))
    since_paper(ax, table)
    for col, color, label in (("sp_agree_rate", SAME, "Same party"), ("cp_agree_rate", CROSS, "Cross party")):
        ax.plot(table.year, table[col], "o-", color=color, lw=2, ms=4, label=label)
        ax.annotate(f"{table[col].iloc[-1]:.0%}", (table.year.iloc[-1], table[col].iloc[-1]),
                    xytext=(8, 0), textcoords="offset points", va="center", fontsize=10)
    ax.set_ylim(0, 1)
    percent(ax)
    ax.legend(frameon=False, loc="lower left")
    ax.set_title("How often a pair of members voted the same way")
    save(fig, "changes_agreement.png")


def pair_rates(a, votes):
    p = a["pairs"]
    ok = p.shared >= MIN_SHARED * votes
    rate = p.agree / np.maximum(p.shared, 1)
    return rate[p.cp & ok], rate[p.sp & ok]


def snapshots(table, arrays):
    shown = [*SNAPSHOTS, table.index[-1]]
    fig, axes = plt.subplots(len(shown), 1, figsize=(10, 7), sharex=True, sharey=True)
    bins = np.linspace(0, 1, 51)
    for ax, c in zip(axes, shown):
        cross, same = pair_rates(arrays[c], table.votes[c])
        for x, color, label in ((same, SAME, "Same party"), (cross, CROSS, "Cross party")):
            ax.hist(x, bins, weights=np.full(len(x), 1 / len(x)), color=color, alpha=.65, label=label)
        ax.set_title(f"{nth(c)} Congress, {years(c)}" + (" (paper's last)" if c == LAST else ""), fontsize=11)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.tick_params(length=0)
    axes[0].legend(frameon=False)
    fig.supylabel("Share of that group's pairs (same scale in each panel)", fontsize=10, color=MUTED)
    axes[-1].xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    axes[-1].set_xlabel("Share of votes on which a pair agreed")
    fig.tight_layout()
    save(fig, "changes_snapshots.png")


def member_rates(a, votes):
    """Each member's average agreement with members of the other party."""
    m, p = a["members"], a["pairs"]
    ok = p.cp & (p.shared >= MIN_SHARED * votes)
    rate = p.agree[ok] / p.shared[ok]
    ends = np.r_[p.i[ok], p.j[ok]]
    total = np.bincount(ends, weights=np.r_[rate, rate], minlength=len(m))
    n = np.bincount(ends, minlength=len(m))
    has = n > 0
    return total[has] / n[has], m.party.values[has]


def members(table, arrays):
    fig, ax = plt.subplots(figsize=(10, 5.5))
    since_paper(ax, table)
    rng = np.random.default_rng(1)
    for party, name, shift in (("D", "Democrats", -.45), ("R", "Republicans", .45)):
        xs, ys = [], []
        for c, a in arrays.items():
            rate, who = member_rates(a, table.votes[c])
            y = rate[who == party]
            ys.append(y)
            xs.append(table.year[c] + shift + rng.uniform(-.35, .35, len(y)))
        ax.scatter(np.concatenate(xs), np.concatenate(ys), s=3, color=PARTY[party], alpha=.35, lw=0, label=name)
    ax.set_ylim(0, 1)
    percent(ax)
    ax.legend(frameon=False, loc="lower left", markerscale=3)
    ax.set_title("Each member's average agreement with the other party")
    save(fig, "changes_members.png")


def cooperators(table):
    fig, ax = plt.subplots(figsize=(10, 4.2))
    since_paper(ax, table)
    ax.bar(table.year, table.share, width=1.6, color=CROSS)
    percent(ax)
    ax.set_title("Share of cross-party pairs that are cooperators")
    save(fig, "changes_cooperators.png")


@matplotlib.rc_context(STYLE)
def main(res, top=10):
    table, arrays, people = res["table"], res["arrays"], res["people"]
    new = table.index[-1]
    last_vote = pd.read_csv(DATA / f"H{new:03d}_rollcalls.csv").date.max()
    agreement(table)
    snapshots(table, arrays)
    members(table, arrays)
    cooperators(table)

    def row(c):
        t = table.loc[c]
        return (f"| {nth(c)}, {years(c)} | {t.sp_agree_rate:.0%} | {t.cp_agree_rate:.0%} | "
                f"{t.share:.1%} | {int(t.members_in_coop)} |")

    best = people[people.congress == new].sort_values(["appearances", "name"], ascending=[False, True]).head(top)
    parts = [
        "# What has changed since the paper",
        f"The paper stops at the {nth(LAST)} Congress ({years(LAST)}). The newest here is the {nth(new)} "
        f"({years(new)}), with votes through {last_vote}.",
        "\n".join(["| Congress | Same party agree | Cross party agree | Pairs that are cooperators | "
                   "Members in a cooperator pair |", "|---|---|---|---|---|", *(row(c) for c in (*SNAPSHOTS, new))]),
        f"Agreement is the share of votes both members cast. Pairs who both voted on fewer than "
        f"{MIN_SHARED:.0%} of votes are left out. Each Congress holds different votes.",
        "Pairs that are cooperators is cooperators / (Democrats x Republicans), using thresholds I calculated. "
        "The paper prints half of that share ([question 4](QUESTIONS.md#4-the-probability-column)).",
        "A member who switched parties keeps the party of their first vote that Congress. This explains several "
        "of the high dots in the third chart, such as in 1995-96.",
        "![Agreement over time](out/changes_agreement.png)",
        "![Three snapshots](out/changes_snapshots.png)",
        "![Every member](out/changes_members.png)",
        "![Cooperators over time](out/changes_cooperators.png)",
        f"## Most frequent cooperators, {nth(new)} Congress",
        "\n".join(["| Member | Party | State | Cooperator pairs |", "|---|---|---|---|",
                   *(f"| {r.name} | {r.party} | {r.state} | {r.appearances} of {r.total} |"
                     for r in best.itertuples(index=False))]),
        *(["Kiley later appears in Voteview as an Independent and is counted here as a Republican."]
          if (best.name.str.startswith("KILEY,") & (best.congress == 119)).any() else []),
        "How these are counted: [README](README.md#method). Code: [`coop/changes.py`](coop/changes.py).",
    ]
    (ROOT / "CHANGES.md").write_text("\n\n".join(parts) + "\n")
    print("CHANGES.md written")
