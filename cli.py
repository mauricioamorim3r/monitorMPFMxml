from __future__ import annotations
import argparse, sqlite3
from .parser import parse_pdf, to_dicts
from .sqlite_store import init_db, store
from .excel_writer import write_excel

def main():
    ap=argparse.ArgumentParser(description="Parse Lab Reports (WT/FM) -> SQLite + Excel")
    ap.add_argument("--input", required=True)
    ap.add_argument("--sqlite", required=True)
    ap.add_argument("--excel", required=True)
    args=ap.parse_args()

    report, samples, results, equipment, procedures, notes = parse_pdf(args.input)
    payload = to_dicts(report, samples, results, equipment, procedures, notes)

    conn=sqlite3.connect(args.sqlite)
    init_db(conn)
    store(conn, payload)
    conn.close()

    write_excel(payload, args.excel)
    print("OK")

if __name__=="__main__":
    main()
