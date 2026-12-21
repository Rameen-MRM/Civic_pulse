"""Load the first Tarang monthly export from its original ZIP."""
import sys
import zipfile
import duckdb
import pandas as pd

MONTH = "TB_tickets_2025_11.csv"

def parse_dates(values):
    result = pd.to_datetime(values, format="%d-%m-%Y %H:%M", errors="coerce")
    for fmt in ("%d/%m/%y %I:%M %p", "%Y-%m-%dT%H:%M:%S"):
        result = result.fillna(pd.to_datetime(values, format=fmt, errors="coerce"))
    return result

def load(path, database):
    with zipfile.ZipFile(path) as archive:
        raw = pd.read_csv(archive.open(MONTH), dtype=str, keep_default_na=False,
                          usecols="TICKET_ID CREATED CLOSED ISSUE AREA STATE VIA PLAN".split())
    raw["source_row"] = raw.index + 2
    raw["source_file"] = MONTH
    opened, closed = map(parse_dates, (raw.CREATED, raw.CLOSED))
    reason = pd.Series("", index=raw.index)
    for condition, code in [
        (raw.TICKET_ID.str.strip().eq(""), "missing_id"),
        (opened.isna(), "invalid_created"),
        (raw.CLOSED.ne("") & closed.isna(), "invalid_closed"),
        (closed < opened, "negative_duration"),
        (raw.AREA.str.strip().eq(""), "missing_area"),
        (raw.ISSUE.str.strip().eq(""), "missing_issue")]:
        reason.loc[condition & reason.eq("")] = code
    valid = raw.loc[reason.eq("")]
    reason.loc[valid.index[valid.TICKET_ID.duplicated()]] = "duplicate_id"
    rejected = raw.loc[reason.ne("")].assign(reason=reason)
    accepted = raw.loc[reason.eq("")].assign(CREATED=opened, CLOSED=closed)
    with duckdb.connect(database) as db:
        db.execute("BEGIN")
        for name, frame in [("tickets_nov25", accepted), ("rejects_nov25", rejected)]:
            db.register("incoming", frame)
            db.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM incoming")
        db.execute("""CREATE TABLE IF NOT EXISTS week2_run_log(
            run_at TIMESTAMPTZ, source_file VARCHAR, rows_read BIGINT,
            rows_loaded BIGINT, rows_set_aside BIGINT,
            CHECK(rows_read = rows_loaded + rows_set_aside))""")
        counts = db.execute("""INSERT INTO week2_run_log SELECT now(), ?, ?,
            (SELECT count(*) FROM tickets_nov25), (SELECT count(*) FROM rejects_nov25)
            RETURNING rows_read, rows_loaded, rows_set_aside""",[MONTH,len(raw)]).fetchone()
        db.execute("COMMIT")
        print(MONTH, "read %d | loaded %d | set aside %d" % counts)

if __name__ == "__main__":
    load(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else "week2.duckdb")
