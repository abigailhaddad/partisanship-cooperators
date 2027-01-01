# What has changed since the paper

The paper stops at the 112th Congress (2011-12). The newest here is the 119th (2025-26), with votes through 2026-12-21.

| Congress | Same party agree | Cross party agree | Pairs that are cooperators | Members in a cooperator pair |
|---|---|---|---|---|
| 91st, 1969-70 | 76% | 68% | 27.3% | 377 |
| 112th, 2011-12 | 87% | 30% | 3.0% | 250 |
| 119th, 2025-26 | 94% | 31% | 0.2% | 99 |

Agreement is the share of votes both members cast. Pairs who both voted on fewer than 25% of votes are left out. Each Congress holds different votes.

Pairs that are cooperators is cooperators / (Democrats x Republicans), using thresholds I calculated. The paper prints half of that share ([question 4](QUESTIONS.md#4-the-probability-column)).

A member who switched parties keeps the party of their first vote that Congress. This explains several of the high dots in the third chart, such as in 1995-96.

![Agreement over time](out/changes_agreement.png)

![Three snapshots](out/changes_snapshots.png)

![Every member](out/changes_members.png)

![Cooperators over time](out/changes_cooperators.png)

## Most frequent cooperators, 119th Congress

| Member | Party | State | Cooperator pairs |
|---|---|---|---|
| CUELLAR, Henry | D | TX | 90 of 118 |
| DAVIS, Don | D | NC | 14 of 118 |
| FITZPATRICK, Brian K. | R | PA | 9 of 118 |
| PEREZ, Marie Gluesenkamp | D | WA | 6 of 118 |
| BACON, Donald J. | R | NE | 4 of 118 |
| LAWLER, Michael | R | NY | 4 of 118 |
| BRESNAHAN, Robert P., Jr. | R | PA | 3 of 118 |
| GOLDEN, Jared | D | ME | 3 of 118 |
| KILEY, Kevin | R | CA | 3 of 118 |
| LALOTA, Nicholas | R | NY | 3 of 118 |

Kiley later appears in Voteview as an Independent and is counted here as a Republican.

How these are counted: [README](README.md#method). Code: [`coop/changes.py`](coop/changes.py).
