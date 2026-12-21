# CivicPulse | Week 2 | November 2025
From this folder, install dependencies once with python -m pip install -r requirements-week2.txt
Run with the original private LogicVeda ZIP:
    python load_week2.py "TB_tickets_Nov25_Oct26.zip"

The default output is week2.duckdb. An optional second argument selects another database.
This replaces only tickets_nov25 and rejects_nov25 and appends one week2_run_log entry per successful transaction.
Keep raw files and databases private. No customer names, phone numbers or customer IDs are imported.
Repeat-customer analysis will require a separate privacy-safe key.

Verified on the original November file: 2552 read = 2372 loaded + 180 set aside.
2372 distinct accepted ticket IDs. One log entry in a fresh database.
Provisional rules: day-first local dates or ISO, blank close allowed, blank plan allowed.
The first applicable validation failure wins. Keep the first valid occurrence of each ID.
98 missing areas, 26 negative durations, 56 additional valid occurrences of an ID.
source_row is the original CSV record number counting the header as 1.
Use it to inspect the original privately. Rejects retain the unparsed non-customer fields.

Verification SQL:
    SELECT *, rows_read = rows_loaded + rows_set_aside AS balanced FROM week2_run_log;
    SELECT reason, count(*) FROM rejects_nov25 GROUP BY reason;
    SELECT count(*), count(DISTINCT ticket_id) FROM tickets_nov25;
