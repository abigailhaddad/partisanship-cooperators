"""The paper's tables, parsed from the files PLOS publishes (no hand typing)."""
import re, zipfile
import xml.etree.ElementTree as ET

import pandas as pd

from .download import PAPER

COLS = "congress year D R votes cp dd rr threshold coop prob".split()


def table1():
    root = ET.parse(PAPER / "article.xml").getroot()
    wrap = next(t for t in root.iter("table-wrap") if t.get("id", "").endswith("t001"))
    rows = []
    for tr in wrap.iter("tr"):
        cells = ["".join(td.itertext()).strip() for td in tr.findall("td")]
        if len(cells) == len(COLS) and cells[0].isdigit():
            rows.append([float(x) for x in cells])
    t = pd.DataFrame(rows, columns=COLS)
    ints = "congress year D R votes threshold coop".split()
    return t.astype({k: int for k in ints}).set_index("congress")


def s1_table():
    """Supplementary Table S1: super-cooperators (at least 5% of cooperator pairs)."""
    W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(PAPER / "s004.docx") as z:
        root = ET.fromstring(z.read("word/document.xml"))
    rows = []
    for tr in root.iter(W + "tr"):
        cells = ["".join(t.text or "" for t in tc.iter(W + "t")).replace("\xa0", " ").strip()
                 for tc in tr.findall(W + "tc")]
        if len(cells) >= 4 and cells[0].isdigit() and cells[1].startswith("Rep."):
            m = re.match(r"Rep\. (.*?)\s*\[([RDI])-(\w\w)", cells[1])
            words = [w for w in m[1].split() if w.strip(".,") not in ("Jr", "Sr", "II", "III")]
            rows.append(dict(congress=int(cells[0]), who=cells[1], surname=words[-1].strip(","),
                             state=m[3], total=int(cells[2]), appearances=int(cells[3])))
    return pd.DataFrame(rows)
