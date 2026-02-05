# PRD — MPFM PDFs (Topside/Subsea) | Daily & Hourly

## Objetivo
Construir um módulo de ingestão que:
1) Receba ZIP diário contendo PDFs MPFM (Daily + 24×Hourly Topside e Subsea)
2) Extraia **todos os dados** do PDF (sem perder zeros; preservando "-" e branco)
3) Armazene em SQLite
4) Gere relatórios Excel (layout similar ao PDF + reconciliação Daily vs Soma Hourly)

## Definições
- **Daily**: janela 24h “from D 00:00 to D+1 00:00”. `production_date = D`
- **Hourly**: janela 1h “from HH:00 to HH+1:00”. `hour_index = start_hour`
- **Daily = soma das 24 Hourly** (por TAG/métrica/coluna), condicionado a presença 24/24.

## Entradas
- PDFs nomeados:
  - `B03_MPFM_Daily-YYYYMMDD-HHMMSS+0000.pdf` (Topside)
  - `B05_MPFM_Daily-...` (Subsea)
  - `B03_MPFM_Hourly-YYYYMMDD-HHMMSS+0000.pdf` (Topside)
  - `B05_MPFM_Hourly-...` (Subsea)
- Outros PDFs podem existir no ZIP (ex.: PVTCalibration). Regra: **ignorar por default** ou classificar como `unsupported`.

## Saídas
- `mpfm.sqlite` com tabela `mpfm_values`
- Excel:
  - `MPFM_Report_like_PDF_<production_date>.xlsx`
  - `MPFM_Recon_Daily_vs_SumHourly_<production_date>.xlsx`

## Regras essenciais
### 1) Três estados de célula
- numérico (inclui `0.000`) => `value_kind=number`, entra em somas
- "-" => `dash_null`, não entra em somas
- token ausente => `blank_null`, não entra em somas (pode tornar hora incompleta)

### 2) Seções
- Production (Previous Day/Hour, Total Previous Day/Hour)
- Flow Weighted Averages (Previous Day/Hour)

### 3) section_type
- Se `asset_name` começa com “North - ... MPFM” => TOTAL
- Se contém “Virtual Flowlines” => VIRTUAL
- Se contém “Totalizer” => TOTALIZER
- Caso contrário => INDIVIDUAL

### 4) Allowlist para consumo/relatórios
O parser extrai **tudo**. O relatório/consumo pode filtrar por uma allowlist (config).

## Critérios de aceitação
1) Para um dia completo (24 hourlies), reconciliação deve marcar `OK` para todas as células numéricas do Daily (tolerância configurável).
2) Relatório “Daily-like” deve conter apenas os assets presentes no PDF do dia.
3) Zeros são preservados; "-" e branco nunca viram zero.

## Testes
- `tests/test_ingest_sample.py`: ingere o ZIP de exemplo e checa:
  - 24 hourlies por prefixo (B03,B05)
  - recon 24/24 para pelo menos uma TAG e métrica

