"""Rebuild everything: uv run python run.py  .

--offline  skip the House Clerk XML check
--refresh  re-download the newest Congress from Voteview and GovInfo
"""
import sys
from coop import bills, changes, compute, download, figures, questions, verify

download.main(refresh="--refresh" in sys.argv)
results = compute.main()
results.update(bills.main(refresh="--refresh" in sys.argv))
results["bills"].to_csv(compute.OUT / "bills.csv")
figures.main(results)
questions.main(results)
changes.main(results)
verify.main(results, online="--offline" not in sys.argv)
