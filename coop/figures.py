"""Figures 1-4 of the paper, extended through the 119th Congress."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

from .compute import OUT

COLORS = {"D": "#2166ac", "R": "#b2182b", "I": "#777777"}
CP, SP = "#7b3294", "#008837"
LAST_IN_PAPER = 112


def grid(n):
    cols = 5
    fig, axes = plt.subplots(int(np.ceil(n / cols)), cols, figsize=(16, 2.6 * np.ceil(n / cols)))
    for a in axes.flat[n:]:
        a.axis("off")
    return fig, axes.flat


def save(fig, name):
    fig.savefig(OUT / name, dpi=130, bbox_inches="tight")
    plt.close(fig)


def fig1(table, arrays):
    fig, axes = grid(len(arrays))
    for ax, (c, a) in zip(axes, arrays.items()):
        p = a["pairs"]
        # Whole-vote bin widths: uneven bins over integer counts draw false spikes.
        width = int(np.ceil((table.votes[c] + 1) / 80))
        bins = np.arange(-.5, table.votes[c] + width, width)
        ax.hist(p.agree[p.sp & (p.agree > 0)], bins, density=True, color=SP, alpha=.6, label="same party")
        ax.hist(p.agree[p.cp & (p.agree > 0)], bins, density=True, color=CP, alpha=.6, label="cross party")
        ax.axvline(table.threshold[c], color="black", lw=.8)
        ax.set_title(f"{c}th, {table.year[c]}, {table.votes[c]} votes", fontsize=9)
        ax.set_yticks([])
    axes[0].legend(fontsize=7)
    fig.tight_layout()
    save(fig, "fig1_pair_agreement.png")


def fig2(table, arrays):
    """Only the largest connected group is drawn: unlinked members would otherwise
    set the scale. Each title says how many members are left out."""
    fig, axes = grid(len(arrays))
    for ax, (c, a) in zip(axes, arrays.items()):
        m, p = a["members"], a["pairs"]
        above = p.agree >= table.threshold[c]
        G = nx.Graph()
        G.add_edges_from(zip(p.i[above].tolist(), p.j[above].tolist()))
        G = G.subgraph(max(nx.connected_components(G), key=len))
        nodes = sorted(G)
        pos = nx.spring_layout(G, seed=1, iterations=60)
        segs = [(pos[i], pos[j]) for i, j in G.edges]
        ax.add_collection(matplotlib.collections.LineCollection(segs, colors="#999999", linewidths=.1, alpha=.08))
        ax.scatter(*np.array([pos[k] for k in nodes]).T, s=4, c=[COLORS[m.party.iloc[k]] for k in nodes])
        ax.set_title(f"{c}th, {table.year[c]} ({len(m) - len(nodes)} not drawn)", fontsize=9)
        ax.axis("off")
    fig.tight_layout()
    save(fig, "fig2_networks.png")


def expfit(years, y):
    b, a = np.polyfit(years, np.log(y), 1)
    resid = np.log(y) - (a + b * years)
    return a, b, 1 - (resid ** 2).sum() / ((np.log(y) - np.log(y).mean()) ** 2).sum()


def fig3(table, people):
    fig, ax = plt.subplots(2, 2, figsize=(13, 9))
    (a, b), (c, d) = ax
    old = table[table.index <= LAST_IN_PAPER]
    a.plot(table.year, table.cp_disagree, "o", ms=4)
    k, g, r2 = expfit(old.year.values, old.cp_disagree.values)
    a.plot(table.year, np.exp(k + g * table.year), "k--", lw=.8,
           label=f"fit 1949-2011: {100 * g:.1f}%/yr, R² {r2:.2f} (log scale)")
    a.legend(fontsize=8)
    a.set_title("(a) Mean disagreements per cross-party pair")
    b.plot(table.year, table.coop, "o-", ms=4)
    b.set_title("(b) Cooperator pairs")
    c.plot(table.year, table.members_in_coop, "o-", ms=4)
    c.set_title("(c) Members in at least one cooperator pair")
    d.scatter(1789 + 2 * (people.congress - 1), people.pct, s=5, c=[COLORS[x] for x in people.party])
    d.set_title("(d) Each member's share of cooperator pairs (%)")
    for x in ax.flat:
        x.axvline(2012, color="#bbbbbb", lw=.8)
    fig.tight_layout()
    save(fig, "fig3_over_time.png")
    return g, r2


def fig4(table, bills):
    """Bill output against cooperator pairs. The line is the paper's span only, 81st-112th."""
    fig, axes = plt.subplots(3, 1, figsize=(6.5, 13), sharex=True)
    x = table.coop
    old, new = x.index <= LAST_IN_PAPER, x.index > LAST_IN_PAPER
    labels = dict(introduced="Bills introduced", passed="Bills passed", ratio="Passed / introduced")
    fits = {}
    for ax, (col, label) in zip(axes, labels.items()):
        y = bills[col]
        slope, icept = np.polyfit(x[old], np.log10(y[old]), 1)
        fits[col] = slope, np.corrcoef(x[old], np.log10(y[old]))[0, 1] ** 2
        grid_x = np.array([0, x.max()])
        ax.plot(grid_x, 10 ** (icept + slope * grid_x), color="black", lw=.8)
        ax.scatter(x[old], y[old], facecolors="none", edgecolors="black", label="81st-112th (in the paper)")
        ax.scatter(x[new], y[new], color=CP, label="113th-119th (added)")
        for c in x.index[new]:
            ax.annotate(c, (x[c], y[c]), fontsize=7, xytext=(4, 0), textcoords="offset points")
        ax.set_yscale("log")
        ax.set_ylabel(label)
        ax.set_title(f"fit 81st-112th: slope {fits[col][0]:.2e}, R² {fits[col][1]:.2f}", fontsize=9)
    axes[0].legend(fontsize=8)
    axes[-1].set_xlabel("Cooperator pairs")
    fig.tight_layout()
    save(fig, "fig4_bills.png")
    return fits


def fig_rates(table):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(table.year, table.cp_agree_rate, "o-", color=CP, ms=4, label="cross party")
    ax.plot(table.year, table.sp_agree_rate, "o-", color=SP, ms=4, label="same party")
    ax.set_ylim(0, 1)
    ax.set_title("Share of shared yea/nay votes on which a pair agreed")
    ax.legend()
    save(fig, "fig_agreement_rates.png")


def main(res):
    table, arrays, people = res["table"], res["arrays"], res["people"]
    fig1(table, arrays)
    fig2(table, arrays)
    g, r2 = fig3(table, people)
    fig4(table, res["bills"])
    fig_rates(table)
    print(f"figures: 5 written; disagreement growth 1949-2011 {100 * g:.1f}%/yr, R² {r2:.2f}")
