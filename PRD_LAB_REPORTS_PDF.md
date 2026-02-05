# PRD – PDFs de Análises de Fluidos (Lab Reports)

## Objetivo
Ingerir PDFs laboratoriais e extrair:
- Identificação & rastreabilidade (Boletim, Amostra, datas/horas, ponto, TAG, poço, etc.)
- Resultados + incertezas + unidades
- Equipamentos (marca/modelo/série/validade)
- Procedimentos (códigos 3500-…)
- Observações / comentários

## Tipos
- WELL_TEST: 1 página consolidada + 1 página por amostra (Sample 01/02/03…)
- FISCAL_METERING: 1 página

## Persistência
SQLite: `lab_report`, `lab_sample`, `lab_result`, `lab_equipment`, `lab_procedure`, `lab_note` (ver schema.sql)

## Export
Excel com as mesmas tabelas (1 aba por tabela)
