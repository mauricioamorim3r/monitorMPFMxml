\
from __future__ import annotations

import argparse
from pathlib import Path

from .pipeline import ingest_zip_to_sqlite
from .excel_reports import build_report_like_pdf, build_recon_workbook
from .reconcile import compute_reconciliation
from .db import connect_db, ensure_schema


def cmd_ingest(args: argparse.Namespace) -> None:
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    db_path = out_dir / "mpfm.sqlite"
    ensure_schema(str(db_path))

    ingest_zip_to_sqlite(
        zip_path=args.zip_path,
        db_path=str(db_path),
        config_path=args.config,
        ignore_known_hourlies=args.ignore_known_hourlies,
    )

    print(f"[OK] SQLite gerado: {db_path}")


def cmd_report(args: argparse.Namespace) -> None:
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    db_path = Path(args.db).resolve()
    production_date = args.production_date

    # Recon table (dataframe)
    recon_df = compute_reconciliation(str(db_path), production_date)

    # Excel recon
    recon_xlsx = out_dir / f"MPFM_Recon_Daily_vs_SumHourly_{production_date}.xlsx"
    build_recon_workbook(recon_df, str(recon_xlsx))

    # Report-like-PDF
    report_xlsx = out_dir / f"MPFM_Report_like_PDF_{production_date}.xlsx"
    build_report_like_pdf(str(db_path), production_date, str(report_xlsx), config_path=args.config)

    print(f"[OK] Excel gerado: {report_xlsx}")
    print(f"[OK] Recon Excel gerado: {recon_xlsx}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="mpfm", description="MPFM PDF ingestion + SQLite + Excel reports")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_ing = sub.add_parser("ingest", help="Ingerir ZIP (Daily + Hourly) e salvar em SQLite")
    p_ing.add_argument("zip_path", type=str, help="Caminho para o ZIP com PDFs MPFM")
    p_ing.add_argument("--out", type=str, default="./out", help="Diretório de saída (db e logs)")
    p_ing.add_argument("--config", type=str, default="templates/config.json", help="Config JSON (allowlist/tolerâncias)")
    p_ing.add_argument("--ignore-known-hourlies", action="store_true",
                       help="Se ligado, ignora PDFs hourly que já estiverem no DB (por sha256).")
    p_ing.set_defaults(func=cmd_ingest)

    p_rep = sub.add_parser("report", help="Gerar Excel (Daily-like + Recon) a partir do SQLite")
    p_rep.add_argument("--db", type=str, required=True, help="Caminho do mpfm.sqlite")
    p_rep.add_argument("--production-date", type=str, required=True, help="YYYY-MM-DD")
    p_rep.add_argument("--out", type=str, default="./out", help="Diretório de saída")
    p_rep.add_argument("--config", type=str, default="templates/config.json", help="Config JSON")
    p_rep.set_defaults(func=cmd_report)

    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
