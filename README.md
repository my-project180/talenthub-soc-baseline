# talenthub-soc-baseline

SOC onboarding exercise for the fictional company TalentHub Recruiters. All data is synthetic: no real people, hosts or networks.

Layout:
- `scripts/generate_logs.py` generates `logs/auth.log`, `logs/access.log` and `logs/windows_events.csv` (seeded, reproducible).
- `scripts/baseline_queries.sh` runs the grep/awk queries used for the baseline.
- `notes/baseline.md` is the baseline note (what normal looks like per source).
- `notes/query_output.txt` is the raw output of the queries.

Reproduce:

    python3 scripts/generate_logs.py logs
    bash scripts/baseline_queries.sh logs
