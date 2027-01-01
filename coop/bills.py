"""Bills introduced and passed in the House, for Figure 4.

81st-117th: Brookings Vital Statistics Table 6-1, the paper's source.
118th on: counted from GovInfo bill status records with the rule that matches Brookings:
  introduced = H.R. + H.J.Res., without numbers marked "Reserved for ..."
  passed     = bills and joint resolutions (House and Senate) the House passed
Senate Resume of Congressional Activity PDFs are a third source for the checks.
GovInfo rebuilds its zips, so they are not pinned; --refresh re-downloads the newest Congress.
"""
import re, subprocess, zipfile
import xml.etree.ElementTree as ET

import pandas as pd

from .download import CONGRESSES, DATA, PAPER, fetch

BILLS = DATA / "billstatus"
TYPES = ("hr", "hjres", "s", "sjres")
GOVINFO = "https://www.govinfo.gov/bulkdata/BILLSTATUS"
FIRST_GOVINFO = 113  # 113th-117th overlap Brookings and test the counting rule
RESUMES = ("118_1", "118_2", "119_1")


def text(path):
    return subprocess.run(["pdftotext", "-layout", str(path), "-"],
                          capture_output=True, text=True, check=True).stdout


def brookings():
    rows = []
    for line in text(PAPER / "brookings_6-1.pdf").splitlines():
        m = re.match(r"\s*(\d+)(?:st|nd|rd|th) \(\d{4}-\d{4}\)d?\s+([\d,]+)\s+[\d.]+\s+([\d,]+)\s+([\d.]+)", line)
        if m:
            c, intro, passed, ratio = (x.replace(",", "") for x in m.groups())
            rows.append(dict(congress=int(c), introduced=int(intro), passed=int(passed), ratio=float(ratio)))
    return pd.DataFrame(rows).set_index("congress")


def govinfo(c, before="9999"):
    """Count one Congress, using only introductions and passages dated before `before`."""
    introduced, passed, last = 0, 0, ""
    for kind in TYPES:
        name = f"BILLSTATUS-{c}-{kind}.zip"
        fetch(f"{GOVINFO}/{c}/{kind}/{name}", BILLS / name)
        with zipfile.ZipFile(BILLS / name) as z:
            for f in z.namelist():
                b = ET.fromstring(z.read(f)).find("bill")
                reserved = (b.findtext("title") or "").startswith("Reserved for")
                if kind.startswith("h") and not reserved and b.findtext("introducedDate") < before:
                    introduced += 1
                acts = b.findall("actions/item")
                # Code 8000 covers both passage and failure in the House.
                passed += any(a.findtext("actionCode") == "8000" and a.findtext("text").startswith("Passed")
                              and a.findtext("actionDate") < before for a in acts)
                last = max([last] + [a.findtext("actionDate") for a in acts])
    return dict(congress=c, introduced=introduced, passed=int(passed), last_action=last)


def resume(session):
    """House bills and joint resolutions introduced and passed, one session."""
    lines = text(PAPER / f"resume_{session}.pdf").splitlines()

    def block(head, wanted):
        start = next(k for k, x in enumerate(lines) if head in x)
        got = {}
        for x in lines[start + 1:]:
            m = re.search(rf"({'|'.join(wanted)}) \.+\s+([\d,]+|\.\.)\s+([\d,]+|\.\.)", x)
            if m and m[1] not in got:
                got[m[1]] = 0 if m[3] == ".." else int(m[3].replace(",", ""))  # House column
            if len(got) == len(wanted):
                return sum(got.values())
        raise ValueError(f"resume {session}: {head}: found only {got}")

    return (block("Measures introduced, total", ["Bills", "Joint resolutions"]),
            block("Measures passed, total", ["Senate bills", "House bills",
                                             "Senate joint resolutions", "House joint resolutions"]))


def main(refresh=False):
    if refresh:
        for p in BILLS.glob(f"BILLSTATUS-{CONGRESSES[-1]}-*"):
            p.unlink()
    b = brookings()
    g = pd.DataFrame([govinfo(c) for c in CONGRESSES if c >= FIRST_GOVINFO]).set_index("congress")
    table = b.loc[b.index.isin(CONGRESSES), ["introduced", "passed"]].assign(source="Brookings", last_action="")
    new = g[g.index > b.index.max()].assign(source="GovInfo")
    table = pd.concat([table, new[table.columns]])
    table["ratio"] = table.passed / table.introduced
    assert list(table.index) == list(CONGRESSES), "a Congress has no bill counts"
    return dict(bills=table, brookings=b, govinfo=g)
