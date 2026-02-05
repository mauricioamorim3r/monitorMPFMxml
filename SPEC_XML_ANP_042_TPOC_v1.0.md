# SPEC_XML_ANP_042_TPOC_v1.0
**Especificação de Implementação — Gerador + Validador XML 042 (TPOC) — ANP/i‑Engine/SFP**

> **Contexto**: Esta SPEC descreve **interfaces, regras e componentes** para **gerar** e **validar** arquivos **XML 042 (TPOC — Teste de Poço)**, com foco no caso **multifásico diário (IND_TIPO_TESTE = "M")** usando os **Daily Subsea** recebidos diariamente no projeto (Bacalhau/MPFM).  
> **Artefatos normativos**: “TPOC – Envio de Teste de Poço” + “Manual de Validação da Produção SFP v1”.  
> **Observação**: alguns anexos antigos podem expirar no chat; esta SPEC não depende deles para ser aplicada.

---

## 0) Escopo

### 0.1 Inclui
- Geração **diária** do XML 042 **Tipo M** a partir de dados normalizados dos **Daily Subsea**.
- Validação completa (sintática, estrutural e semântica) do XML 042.
- Relatório de conformidade por arquivo (erros “hard fail” e alertas “QA”).
- Persistência e rastreabilidade em **SQLite** (camadas RAW vs CURATED).

### 0.2 Não inclui (nesta versão)
- Implementação do parser específico de cada modelo de Daily (XLSX/PDF) *linha-a-linha*.  
  > A SPEC define o **contrato de dados** para o parser produzir um dataset curado estável; o parser pode evoluir sem quebrar o gerador 042.

---

## 1) Definições e Convenções

### 1.1 Dia de produção (Production Day)
- Um “dia de produção” é um intervalo **[00:00, 00:00)** no fuso `America/Sao_Paulo` (padrão do projeto).
- `production_day_start` = `YYYY-MM-DD 00:00:00` local.

### 1.2 Nó de apropriação / fechamento
- `node_close_time` (config) define a hora de fechamento do nó usada para QA/ajustes.
- Padrão recomendado para Bacalhau: `00:00:00`.

### 1.3 Unidades de base
- Óleo: **Nm³/dia** (ou Sm³/dia conforme origem; normalizar antes)
- Água: **Nm³/dia** (m³/dia em base padrão, conforme convenção do projeto)
- **Gás no XML 042**: **1.000 Nm³/dia** (obrigatório)  
  → `gas_1000_nm3_d = gas_nm3_d / 1000`

### 1.4 Formatos ANP
- `DATA_HORA`: `DD/MM/AAAA HH:mm:SS` (19 chars)
- `RACIONAL`: decimal com **vírgula**, sem separador de milhar.

---

## 2) Requisitos Funcionais

### RF‑042‑001 — Gerar XML 042 Tipo M diário
O sistema deve gerar um XML 042 por **dia de produção** contendo 1..n blocos `<TESTE_POCO>` (um por poço elegível) com:
- `IND_TIPO_TESTE = "M"`
- `DHA_APLICACAO = production_day_start`
- `IND_VALIDO` conforme regra operacional
- Potenciais diários por fase, com conversão do gás para base **1.000 Nm³/d**

### RF‑042‑002 — Validar XML 042
O sistema deve validar:
- XML bem‑formado;
- conformidade estrutural (tags/ordem conforme referência/XSD se habilitado);
- obrigatoriedade, formatos, tamanhos e domínios;
- unicidade por `(COD_CADASTRO_POCO; DHA_APLICACAO; IND_VALIDO)` no mesmo arquivo;
- coerência do tipo M (lista separador vazia, aplicação no início do dia, etc.).

### RF‑042‑003 — Rastreabilidade e auditoria
Toda geração e validação deve produzir:
- relatório de conformidade (JSON) com severidade, regra, campo, contexto;
- trilha de origem (source_file, hash, dataset curado) para cada `<TESTE_POCO>` gerado.

---

## 3) Contrato de Dados (Entrada Curada para Geração)

### 3.1 Dataset curado mínimo (por poço e por dia)
O gerador 042 não lê “Daily” diretamente. Ele consome um dataset curado `tpoc_daily_potential_curated`:

| Campo | Tipo | Obrig. | Descrição |
|---|---:|:--:|---|
| `production_day_start` | datetime | ✅ | início do dia local |
| `subsea_tag` | text | ✅ | tag/identificador do poço/medição (ex.: 18FT1506) |
| `oil_nm3_d` | decimal | ✅ | potencial diário de óleo |
| `gas_nm3_d` | decimal | ✅ | potencial diário de gás (em Nm³/d) |
| `water_nm3_d` | decimal | ✅ | potencial diário de água |
| `source_file` | text | ✅ | arquivo daily que originou |
| `source_artifact_type` | text | ✅ | ex.: `Daily_Subsea_XLSX`, `Daily_Subsea_PDF` |
| `source_locator` | text | ✅ | sheet/aba/linha/coluna, quando aplicável |
| `qa_flags` | json/text | ✅ | flags emitidas pelo parser (blank, suspect units, etc.) |

> **Nota**: O parser é responsável por distinguir **blank vs 0**. O gerador usa `qa_flags` + política `missing_policy` (Seção 6).

### 3.2 Catálogo de poços (mapeamento obrigatório)
Tabela `well_catalog` deve fornecer:
- `subsea_tag` → `cod_cadastro_poco` (SIGEP)
- (opcional) `well_name` (PE‑04 etc.), `active`

---

## 4) Saídas (Artefatos)

### 4.1 Arquivo XML 042
- Encoding: `iso-8859-1`
- Declaração XML obrigatória: `<?xml version="1.0" encoding="iso-8859-1"?>`
- Nome do arquivo:
  - `042_<CNPJ8>_<AAAAMMDDHHmmSS>.xml`
  - Timestamp é a hora local de geração (America/Sao_Paulo)

### 4.2 Relatório de Conformidade (JSON)
Um arquivo `.json` por XML:
- `042_<CNPJ8>_<AAAAMMDDHHmmSS>.validation.json`
- Estrutura definida na Seção 9.

---

## 5) Modelo de Dados (SQLite)

### 5.1 Tabelas mínimas
#### `well_catalog`
- `well_id` INTEGER PK
- `well_name` TEXT
- `subsea_tag` TEXT UNIQUE NOT NULL
- `cod_cadastro_poco` TEXT NOT NULL
- `active` INTEGER NOT NULL DEFAULT 1

#### `tpoc_daily_potential_curated`
- `id` INTEGER PK
- `production_day_start` TEXT NOT NULL (ISO 8601 local)
- `subsea_tag` TEXT NOT NULL
- `oil_nm3_d` TEXT NOT NULL
- `gas_nm3_d` TEXT NOT NULL
- `water_nm3_d` TEXT NOT NULL
- `source_file` TEXT NOT NULL
- `source_artifact_type` TEXT NOT NULL
- `source_locator` TEXT NOT NULL
- `qa_flags` TEXT NOT NULL (JSON string)
- Índice: `(production_day_start, subsea_tag)`

#### `tpoc_042_generation_runs`
- `run_id` INTEGER PK
- `generated_at` TEXT NOT NULL
- `production_day_start` TEXT NOT NULL
- `cnpj8` TEXT NOT NULL
- `output_file` TEXT NOT NULL
- `sha256` TEXT NOT NULL
- `record_count` INTEGER NOT NULL
- `config_snapshot` TEXT NOT NULL (JSON)
- `status` TEXT NOT NULL (OK/FAIL)

#### `tpoc_042_validation_runs`
- `validation_id` INTEGER PK
- `validated_at` TEXT NOT NULL
- `input_file` TEXT NOT NULL
- `sha256` TEXT NOT NULL
- `is_valid` INTEGER NOT NULL
- `error_count` INTEGER NOT NULL
- `warning_count` INTEGER NOT NULL
- `report_file` TEXT NOT NULL
- `ruleset_version` TEXT NOT NULL

---

## 6) Configurações (App Config)

```json
{
  "tpoc042": {
    "cnpj8": "04028583",
    "timezone": "America/Sao_Paulo",
    "node_close_time": "00:00:00",
    "missing_policy": "SKIP_RECORD",
    "xml_declaration": true,
    "encoding": "iso-8859-1",
    "pretty_print": true,
    "xsd_validation": {
      "enabled": false,
      "xsd_path": "schemas/042.xsd"
    }
  }
}
```

### 6.1 missing_policy
- `SKIP_RECORD` (recomendado): se qualquer fase estiver “blank” no curado, **não gera** `<TESTE_POCO>` e emite alerta QA.
- `INVALIDATE_RECORD`: gera `<TESTE_POCO>` com `IND_VALIDO="N"` e potenciais `0` (nunca em branco).

---

## 7) Especificação do XML — Layout mínimo Tipo M

### 7.1 Estrutura
```xml
<?xml version="1.0" encoding="iso-8859-1"?>
<a042>
  <LISTA_TESTE_POCO>
    <TESTE_POCO>
      <COD_CADASTRO_POCO>...</COD_CADASTRO_POCO>
      <IND_TIPO_TESTE>M</IND_TIPO_TESTE>
      <DHA_TESTE>DD/MM/AAAA 00:00:00</DHA_TESTE>
      <DHA_APLICACAO>DD/MM/AAAA 00:00:00</DHA_APLICACAO>
      <IND_VALIDO>S</IND_VALIDO>
      <MED_POTENCIAL_OLEO>...</MED_POTENCIAL_OLEO>
      <MED_POTENCIAL_GAS>...</MED_POTENCIAL_GAS>
      <MED_POTENCIAL_AGUA>...</MED_POTENCIAL_AGUA>
      <NOM_RELATORIO>...</NOM_RELATORIO>
      <LISTA_SEPARADOR/>
    </TESTE_POCO>
  </LISTA_TESTE_POCO>
</a042>
```

### 7.2 Regras por campo (Tipo M)
- `COD_CADASTRO_POCO`: texto, **não vazio**, tamanho máximo conforme layout.
- `IND_TIPO_TESTE`: **"M"**.
- `DHA_TESTE`: `production_day_start` (por padrão igual a `DHA_APLICACAO`).
- `DHA_APLICACAO`: **início do dia de produção** (00:00:00 local) do dia que está sendo enviado.
- `IND_VALIDO`: `"S"` salvo quando política/QA determinar `"N"`.
- `MED_POTENCIAL_OLEO`: `oil_nm3_d` formatado RACIONAL (vírgula, 5 casas).
- `MED_POTENCIAL_GAS`: `(gas_nm3_d / 1000)` formatado RACIONAL.
- `MED_POTENCIAL_AGUA`: `water_nm3_d` formatado RACIONAL.
- `NOM_RELATORIO`: string de rastreio (ex.: nome do Daily), **sempre preenchido**.
- `LISTA_SEPARADOR`: **vazio** (self‑closing) para tipo M.

---

## 8) Validador — Regras (Hard Fail vs QA Warning)

### 8.1 Regras Hard Fail (reprova arquivo)
**XF‑001** XML não é bem‑formado (parse falha).  
**XF‑002** Root/tag principal diferente de `a042`.  
**XF‑003** Falta `LISTA_TESTE_POCO` quando o schema exige.  
**XF‑004** Em qualquer `<TESTE_POCO>` faltam campos obrigatórios (Seção 7.1).  
**XF‑005** `DATA_HORA` fora do formato `DD/MM/AAAA HH:mm:SS` ou != 19 chars.  
**XF‑006** `IND_VALIDO` fora de `{S,N}`.  
**XF‑007** `IND_TIPO_TESTE` diferente de `"M"` quando gerador/validador está no modo “Tipo M diário”.  
**XF‑008** `MED_POTENCIAL_*` não é numérico RACIONAL válido (vírgula decimal; sem milhar).  
**XF‑009** Duplicidade no mesmo arquivo: mesma chave `(COD_CADASTRO_POCO, DHA_APLICACAO, IND_VALIDO)` com valores diferentes.  
**XF‑010** `MED_POTENCIAL_GAS` detectado com magnitude incompatível (ex.: parece Nm³/d e não 1.000 Nm³/d) **quando existe evidência inequívoca** (regra heurística definida abaixo).

> **Heurística XF‑010** (conservadora):  
> Se `MED_POTENCIAL_GAS` > 200000 (em base 1.000 Nm³/d) é praticamente impossível; então é forte indício de que veio em Nm³/d.  
> Nessa situação, **reprovar** (hard fail) por unidade.

### 8.2 Regras QA Warning (não reprova, mas sinaliza)
**QW‑001** `DHA_APLICACAO` não está exatamente em `00:00:00` local (tipo M diário).  
**QW‑002** `DHA_TESTE` diferente de `DHA_APLICACAO` (padrão do projeto).  
**QW‑003** `LISTA_SEPARADOR` não está vazia para tipo M.  
**QW‑004** Potenciais negativos (se permitido por regra interna, manter como warning; senão, promover para hard fail).  
**QW‑005** `NOM_RELATORIO` não contém identificador de fonte (ex.: “Daily”).  
**QW‑006** `IND_VALIDO="N"` sem justificativa/flag no dataset curado.  
**QW‑007** `DHA_APLICACAO_AJUSTADA` (QA) cai em dia de produção diferente do esperado (quando `node_close_time` != 00:00).

---

## 9) Relatório de Conformidade (JSON) — Esquema

### 9.1 Estrutura
```json
{
  "ruleset": "SPEC_XML_ANP_042_TPOC_v1.0",
  "file": {
    "path": "042_04028583_20260203000000.xml",
    "sha256": "…",
    "parsed_ok": true
  },
  "summary": {
    "is_valid": true,
    "error_count": 0,
    "warning_count": 2,
    "record_count": 21
  },
  "findings": [
    {
      "severity": "WARNING",
      "code": "QW-001",
      "message": "DHA_APLICACAO não está no início do dia (00:00:00).",
      "context": {
        "cod_cadastro_poco": "0000PE04SIGEP",
        "dha_aplicacao": "03/02/2026 01:00:00",
        "expected": "03/02/2026 00:00:00"
      }
    }
  ]
}
```

### 9.2 Severidades
- `ERROR` = hard fail (reprova)
- `WARNING` = QA (não reprova)
- `INFO` = anotação (conversões aplicadas, etc.)

---

## 10) Interfaces de Implementação

### 10.1 Gerador (Python)
**Assinatura sugerida**
```python
def generate_tpoc042_M(
    production_day_start: datetime,
    cnpj8: str,
    curated_rows: list[CuratedPotentialRow],
    well_catalog: dict[str, str],  # subsea_tag -> cod_cadastro_poco
    config: Tpoc042Config,
) -> GeneratedArtifact:
    ...
```

**Contrato**
- Retorna `GeneratedArtifact` com:
  - `output_path`
  - `sha256`
  - `record_count`
  - `generation_report` (lista de conversões e skips)

### 10.2 Validador (Python)
```python
def validate_tpoc042(
    xml_path: str,
    config: Tpoc042Config,
) -> ValidationReport:
    ...
```

---

## 11) Fluxo do Pipeline (Bacalhau)

1. **Ingestão RAW** do pacote diário (ZIP) → armazenar arquivos e metadados.
2. Parser Daily Subsea → preencher `tpoc_daily_potential_curated` (CURATED).
3. `generate_tpoc042_M(day)` → cria XML + registra `tpoc_042_generation_runs`.
4. `validate_tpoc042(xml)` → gera JSON de conformidade + registra `tpoc_042_validation_runs`.
5. Export/Entrega: mover para pasta “05-XML/042” (ou pasta do usuário).

---

## 12) Casos de Teste (mínimos)

### 12.1 Unit tests — formatação
- `fmt_dt()` retorna 19 chars no padrão BR.
- `fmt_racional()` converte ponto→vírgula e preserva 5 casas.

### 12.2 Unit tests — conversão gás
- Dado `gas_nm3_d=1053436.15576` → `MED_POTENCIAL_GAS=1053,43616`.

### 12.3 Validator — duplicidade
- Dois `<TESTE_POCO>` com mesma chave e valores diferentes → `XF-009`.

### 12.4 Validator — unidade incorreta
- `MED_POTENCIAL_GAS=1053436,15576` → `XF-010`.

### 12.5 End‑to‑end
- Dataset curado de 2 poços → XML com 2 registros, validação OK, relatório JSON.

---

## 13) Backlog / Próximas evoluções

- Implementar validação por XSD (quando `042.xsd` estiver disponível no projeto).
- Expandir para tipo `T` (separador) com preenchimento do bloco SEPARADOR.
- Implementar cálculo QA de BRDP ponderado por tempo (quando houver múltiplas aplicações no dia).
- Adicionar “DHA_APLICACAO_AJUSTADA” como métrica QA derivada com base no `node_close_time`.
