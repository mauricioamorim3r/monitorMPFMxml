# MPFM PDF (Topside/Subsea) — Ingestão, Extração, SQLite e Relatórios Excel (Replit-ready)

Este projeto é um **pacote mínimo executável** para:
1) Ler PDFs **Daily** e **Hourly** do MPFM (Topside/Subsea)
2) Extrair **todos os dados** (inclui zeros; preserva "-" e branco como NULLs distintos)
3) Armazenar em **SQLite** (modelo normalizado)
4) Gerar relatórios Excel:
   - "Daily-like-PDF" (layout próximo do PDF)
   - "Reconciliação" (Daily vs Soma das 24 Hourly por TAG/métrica/fase)

## Estrutura
- `src/` código principal
- `schema/` DDL SQLite
- `docs/` regras e PRD
- `sample_data/` ZIP de exemplo (dia 24/01)
- `examples/` outputs de referência gerados aqui (para validação visual)

## Quickstart (Replit)
1) Crie um Repl Python
2) Faça upload do conteúdo deste ZIP (projeto)
3) Instale dependências:
   ```bash
   pip install -r requirements.txt
   ```
4) Execute ingestão do exemplo:
   ```bash
   python -m src.main ingest sample_data/24-01_MPFM.zip --out ./out
   ```
5) Gere relatório Excel (Daily-like + recon):
   ```bash
   python -m src.main report --db ./out/mpfm.sqlite --production-date 2026-01-24 --out ./out
   ```

## Saídas esperadas
- `out/mpfm.sqlite`
- `out/MPFM_Report_like_PDF_2026-01-24.xlsx`
- `out/MPFM_Recon_Daily_vs_SumHourly_2026-01-24.xlsx`

## Observações
- O parser é baseado em `pdfplumber` + parsing de texto (linhas), pois os PDFs são consistentes e extraem bem via `extract_text()`.
- O parser não depende de contagens fixas (30 linhas, 2 risers etc.); detecta blocos por títulos.

