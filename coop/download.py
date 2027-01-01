"""Fetch inputs and check them against pinned SHA-256 hashes.

Voteview revises its files, so a hash mismatch stops the run instead of silently
changing numbers. Delete the line from data_sha256.txt to accept a new version.
"""
import hashlib, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA, PAPER = ROOT / "data", ROOT / "paper"
CONGRESSES = range(81, 120)
VOTEVIEW = "https://voteview.com/static/data/out"
PLOS = "https://journals.plos.org/plosone/article"
DOI = "10.1371/journal.pone.0123507"
SENATE = "https://www.senate.gov/reference/resources/pdf/Resumes"
PAPER_FILES = {
    "article.xml": f"{PLOS}/file?id={DOI}&type=manuscript",
    "t001.png": f"{PLOS}/figure/image?size=large&id={DOI}.t001",
    "t002.png": f"{PLOS}/figure/image?size=large&id={DOI}.t002",
    "s003.docx": f"{PLOS}/file?type=supplementary&id={DOI}.s003",
    "s004.docx": f"{PLOS}/file?type=supplementary&id={DOI}.s004",
    "g004.png": f"{PLOS}/figure/image?size=large&id={DOI}.g004",
    "brookings_6-1.pdf": "https://www.brookings.edu/wp-content/uploads/2024/11/6-1-Full.pdf",
    **{f"resume_{s}.pdf": f"{SENATE}/{s}.pdf" for s in ("118_1", "118_2", "119_1")},
}


def fetch(url, path):
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research-script)"})
    with urllib.request.urlopen(req, timeout=300) as r:
        body = r.read()
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_bytes(body)
    tmp.rename(path)


def main(refresh=False):
    """refresh=True re-downloads the newest Congress and pins whatever Voteview has now."""
    pins = ROOT / "data_sha256.txt"
    if refresh:
        latest = f"H{CONGRESSES[-1]:03d}_"
        keep = [x for x in pins.read_text().splitlines(True) if latest not in x]
        pins.write_text("".join(keep))
        for path in DATA.glob(latest + "*.csv"):
            path.unlink()
    want = dict(line.split()[::-1] for line in pins.read_text().splitlines())
    files = {f"H{c:03d}_{k}.csv": f"{VOTEVIEW}/{k}/H{c:03d}_{k}.csv"
             for c in CONGRESSES for k in ("members", "rollcalls", "votes")}
    targets = [(n, u, DATA / n) for n, u in files.items()]
    targets += [(n, u, PAPER / n) for n, u in PAPER_FILES.items()]
    new = []
    for name, url, path in targets:
        fetch(url, path)
        got = hashlib.sha256(path.read_bytes()).hexdigest()
        if name not in want:
            new.append(f"{got}  {name}\n")
        elif want[name] != got:
            raise SystemExit(f"{name}: hash {got[:12]} differs from pinned {want[name][:12]}")
    if new:
        with pins.open("a") as f:
            f.writelines(new)
    print(f"inputs: {len(targets)} files, {len(targets) - len(new)} matched pins, {len(new)} newly pinned")
