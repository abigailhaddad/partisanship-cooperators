# Questions about Andris et al. 2015

[Paper](https://doi.org/10.1371/journal.pone.0123507). Our numbers use [Voteview](https://voteview.com/data) data and [this code](coop/questions.py). Quoted text is from the paper.

## 1. Does "above the threshold" include pairs at the threshold?

> Cross-party (CP) pairs above the threshold value (Table 1) are distinguished as cooperators.

| Our count | Exact matches, of 32 | Median gap |
|---|---|---|
| At or above | 8 | 0.9% |
| Strictly above | 0 | 2.4% |

| Congress | Threshold | Table 1 | At or above | Strictly above |
|---|---|---|---|---|
| 81st | 124 | 6383 | 6564 | 6194 |
| 82nd | 76 | 10552 | 11442 | 10852 |
| 83rd | 77 | 6985 | 7005 | 6243 |
| 84th | 80 | 8427 | 9289 | 8306 |
| 85th | 99 | 8903 | 9004 | 8397 |
| 86th | 93 | 6633 | 6633 | 6151 |
| 87th | 125 | 7548 | 7548 | 7140 |
| 88th | 117 | 6376 | 6380 | 5986 |
| 89th | 200 | 7949 | 8076 | 7854 |
| 90th | 257 | 10029 | 10102 | 9850 |
| 91st | 241 | 12672 | 12672 | 12379 |
| 92nd | 340 | 11458 | 11963 | 11763 |
| 93rd | 595 | 12921 | 13639 | 13509 |
| 94th | 712 | 9560 | 10070 | 9983 |
| 95th | 889 | 10850 | 11074 | 10988 |
| 96th | 690 | 11631 | 11773 | 11672 |
| 97th | 482 | 9830 | 9989 | 9795 |
| 98th | 518 | 7939 | 8039 | 7931 |
| 99th | 508 | 5337 | 5391 | 5303 |
| 100th | 563 | 4807 | 4807 | 4758 |
| 101st | 537 | 5630 | 5619 | 5541 |
| 102nd | 516 | 3283 | 3290 | 3226 |
| 103rd | 612 | 1591 | 1595 | 1566 |
| 104th | 763 | 3122 | 3133 | 3108 |
| 105th | 747 | 1501 | 1332 | 1308 |
| 106th | 786 | 2477 | 2295 | 2244 |
| 107th | 659 | 1374 | 1386 | 1341 |
| 108th | 781 | 455 | 455 | 440 |
| 109th | 766 | 280 | 280 | 271 |
| 110th | 1122 | 181 | 181 | 178 |
| 111th | 1094 | 1371 | 1327 | 1315 |
| 112th | 838 | 1508 | 1508 | 1497 |

Code: [`load`](coop/core.py#L13-L34), [`Pairs`](coop/core.py#L37-L56), [`coop_mask`](coop/questions.py#L59-L64)

## 2. Is George Miller (CA-7) a Republican in the counts?

S1 Table:

| Congress | S1 Table entry | S1 total | Our total, Miller D | Our total, Miller R | S1 appearances | Ours, Miller R |
|---|---|---|---|---|---|---|
| 105th | Rep. George Miller [R-CA-7] | 1501 | 1332 | 1503 | 170 | 171 |
| 106th | Rep. George Miller [R-CA-7] | 2477 | 2295 | 2477 | 182 | 182 |

Code: [`s1_table`](coop/paper.py#L25-L39), [`recoded`](coop/questions.py#L67-L73), [`coop_mask`](coop/questions.py#L59-L64)

## 3. Number of pairs

> There are a total of 3,424,343 cross-party (CP) pairs

| Pairs, 81st-112th | Paper | From Table 1's Democrats and Republicans |
|---|---|---|
| Cross-party | 3,424,343 | 1,513,381 |
| Same-party | 2,239,357 | 1,608,632 |

Code: [`table1`](coop/paper.py#L12-L22), [`pair_totals`](coop/questions.py#L40-L44)

## 4. The probability column

> Probability of a CP pair Appearing Above the Threshold

> at least 10% of CP pairs agreed on more issues than SP pairs

| Congress | Cooperators | D x R | Cooperators / (D x R) | Table 1 |
|---|---|---|---|---|
| 93rd | 12921 | 248 x 195 | 26.7% | 13.4% |

All 32 rows are half of cooperators / (D x R).

Code: [`table1`](coop/paper.py#L12-L22), [`cooperator_share`](coop/questions.py#L47-L51)

## 5. Abstentions and Independents

> Abstentions are relatively rare, and are counted as ‘nays’

> Independents are rare and are included as CP with all other non-Independents.

| Our count (at or above) | Exact matches | Median gap |
|---|---|---|
| Yea and nay only, no Independents | 8 | 0.9% |
| Yea and nay only, Independents cross-party | 5 | 1.8% |
| Abstentions as nay, no Independents | 0 | 97.6% |

Code: [`coop_mask`](coop/questions.py#L59-L64), [`abstain_as_nay`](coop/questions.py#L76-L89)

## 6. How was the threshold calculated?

> a threshold value is defined as the crossing point between dueling frequency distributions (i.e. histograms) of CP and SP pair roll call agreements

We match 4 of 32, using the largest gap between the cumulative distributions.

| Congress | Table 1 | Ours |
|---|---|---|
| 81st | 124 | 123 |
| 82nd | 76 | 78 |
| 83rd | 77 | 77 |
| 84th | 80 | 81 |
| 85th | 99 | 100 |
| 86th | 93 | 93 |
| 87th | 125 | 123 |
| 88th | 117 | 118 |
| 89th | 200 | 202 |
| 90th | 257 | 258 |
| 91st | 241 | 238 |
| 92nd | 340 | 340 |
| 93rd | 595 | 606 |
| 94th | 712 | 716 |
| 95th | 889 | 894 |
| 96th | 690 | 704 |
| 97th | 482 | 478 |
| 98th | 518 | 522 |
| 99th | 508 | 509 |
| 100th | 563 | 562 |
| 101st | 537 | 536 |
| 102nd | 516 | 518 |
| 103rd | 612 | 612 |
| 104th | 763 | 765 |
| 105th | 747 | 741 |
| 106th | 786 | 787 |
| 107th | 659 | 662 |
| 108th | 781 | 785 |
| 109th | 766 | 772 |
| 110th | 1122 | 1138 |
| 111th | 1094 | 1080 |
| 112th | 838 | 840 |

Code: [`threshold`](coop/core.py#L59-L67)

## 7. Which vote files?

> as provided by the United States Office of the Clerk of the U.S. House of Representatives via Govtrak

Gaps over 2%, counting at or above:

| Congress | Table 1 | Ours | Gap | Votes, Table 1 | Votes, ours |
|---|---|---|---|---|---|
| 81st | 6383 | 6564 | +2.8% | 274 | 275 |
| 82nd | 10552 | 11442 | +8.4% | 180 | 181 |
| 84th | 8427 | 9289 | +10.2% | 148 | 149 |
| 92nd | 11458 | 11963 | +4.4% | 645 | 649 |
| 93rd | 12921 | 13639 | +5.6% | 1070 | 1078 |
| 94th | 9560 | 10070 | +5.3% | 1264 | 1273 |
| 95th | 10850 | 11074 | +2.1% | 1537 | 1540 |
| 105th | 1501 | 1332 | -11.3% | 1187 | 1166 |
| 106th | 2477 | 2295 | -7.3% | 1214 | 1209 |
| 111th | 1371 | 1327 | -3.2% | 1655 | 1647 |

Code: [`load`](coop/core.py#L13-L34), [`coop_mask`](coop/questions.py#L59-L64)
