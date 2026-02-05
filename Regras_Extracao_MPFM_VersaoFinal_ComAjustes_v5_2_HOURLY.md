# Regras de Extração MPFM - VERSÃO FINAL COMPLETA (AJUSTADA)
## Topside + Subsea - Bacalhau FPSO North

> **Objetivo**: Extrair **100% dos dados** presentes nos PDFs MPFM Daily (Topside/Subsea), organizar para ingestão em base de dados e permitir **reconstruir o relatório** (layout/estruturas) quando necessário.
>
> **Ajustes desta versão** (sem reduzir conteúdo):
> 1) Diferencia **“0.000” vs “-” vs branco** (três estados distintos, com impacto de inclusão).
> 2) Separa **extração** (pegar tudo que está no PDF) de **exibição/uso** (regras de relatório e contagem).
> 3) Evita depender de contagens fixas (“30 linhas”, “2 risers”, “4 medidores”) como regra estrutural — usa detecção por títulos/seções.
> 4) Inclui **config de TAGs ativas** (allowlist) e regras de exibição por dia: **se não apareceu no PDF, não reporta**.
> 5) Traz **DDL SQLite** correto e um **modelo normalizado** (recomendado) mantendo também o seu modelo em tabelas separadas.

---

## 📅 REGRA CRÍTICA: DATA DE PRODUÇÃO

### Como Calcular a Data de Produção

```
Período reportado: "Daily Report from 2026.01.24 00:00 to 2026.01.25 00:00"

Tradução:
- Início: 24/01/2026 às 00h00
- Fim: 25/01/2026 às 00h00

Data de Produção: 24/01/2026 (data inicial do período)
```

✅ **Regra:** A data de produção é sempre a **data inicial** do período de 24 horas.

### Exemplos

| Período no PDF | Data de Produção |
|---|---|
| 2026.01.24 00:00 to 2026.01.25 00:00 | 24/01/2026 |
| 2026.01.25 00:00 to 2026.01.26 00:00 | 25/01/2026 |
| 2026.02.01 00:00 to 2026.02.02 00:00 | 01/02/2026 |

### Formatos de Data

```python
# Para banco de dados (ISO 8601)
production_date_iso = '2026-01-24'  # YYYY-MM-DD

# Para relatórios (Brasil)
production_date_br = '24/01/2026'  # DD/MM/YYYY

# Para queries SQL
report_date_iso = '2026-01-25'      # data do arquivo (geração do PDF / nome)
production_date_iso = '2026-01-24'  # data da produção (início do período)
```

---

#### Extensão para relatórios **HOURLY** (janela de 1 hora)

Além da `production_date`, para o **Hourly** devemos registrar também o **intervalo horário**.

- O cabeçalho do PDF indica explicitamente o período:
  - Ex.: “Hourly Report from 2026.01.24 02:00 to 2026.01.24 03:00”
- Regras:
  - `period_start` = início do intervalo (ex.: 2026-01-24 02:00)
  - `period_end` = fim do intervalo (ex.: 2026-01-24 03:00)
  - `report_datetime` = timestamp do relatório (normalmente = `period_end`)
  - `production_date` = **data de `period_start`** (mesma lógica do Daily)
  - `hour_index` = **hora de `period_start`** (0..23). Ex.: 02:00→03:00 ⇒ `hour_index=2`
  - O arquivo “HH0000” no nome é a **hora final** (`period_end`). Logo, `hour_index = HH - 1` (com wrap: 00 ⇒ 23 do dia anterior).

> Nota: “Daily” (00:00→00:00) deve fechar como **soma das 24 janelas horárias** do mesmo `production_date`.


## 🔐 CONFIGURAÇÃO ATUAL (ALLOWLIST) — TAGs que PODEM COMPOR RELATÓRIOS

> **Regra de exibição**: O dia em que a TAG **não aparecer no PDF**, ela **não entra** no relatório daquele dia.
> 
> **Regra de contabilização**: Dados **numéricos (inclui 0.000)** contam. Dados **“-”** e **brancos** não contam.

### Subsea (hoje)
- ✅ 18FT1506 (PE-04)
- ✅ 18FT0506 (PE-02)

### Topside (podem vir com produção)
- ✅ 13FT0167
- ✅ 13FT0217
- ✅ 13FT0267
- ✅ 13FT0317
- ✅ 13FT0367
- ✅ 13FT0417

### Seções “sumário” (sem TAG individual explícita, mas devem ser extraídas)
- North - Topside MPFM
- North - Subsea MPFM
- North - Virtual Flowlines
- Riser P* Totalizer

---

## 📊 ESTRUTURA COMPLETA DOS RELATÓRIOS

> **Atenção (ajuste importante):** “Total de linhas = 30” é uma **característica comum**, mas **não deve ser regra estrutural** do parser.
> O parser deve ser orientado a:
> - **títulos de bloco** (asset)
> - **títulos de seção**
> - **linhas (metric_name + unit)**
> - **colunas (Gas/Oil/HC/Water/Total ou Gas/Oil/Meter/Water)**

### 1. TOPSIDE MPFM (B03, B08, B13)

#### Página 1 - Medidores Individuais

**Estrutura típica:**
- 2 Risers por loop (P5+P6, P1+P2, P3+P4)
- Cada riser: **6 linhas de medição** + **Flow Weighted Averages**

**Exemplo Riser P5:**
```
1. MPFM uncorrected mass [t]
2. MPFM corrected mass [t]
3. PVT reference mass [t]
4. PVT reference volume [Sm³]
5. PVT reference mass @20 degC [t]
6. PVT reference volume @20 degC [Sm³]

+ Flow Weighted Averages (quando estiverem presentes no PDF):
  - Pressure [barg]
  - Temperature [°C]
  - Density [kg/m³] (Gas, Oil, Water; e pode haver coluna Meter)
```

> **Nota**: Flow Weighted Averages muitas vezes só aparece quando há produção > 0, mas a regra correta é:
> - **extrair se existe no PDF**
> - **exibir/usar** conforme regra de produção (ver seção “Flow Averages”).

#### Página 2 - Totalizações

**Seções típicas:**

1) **North - Topside MPFM** (ou South/West)
- Production Total Previous Day
- 6 linhas de totalização
- Soma de todos os risers do loop

2) **North - Virtual Flowlines** (ou South/West)
- Production Total Previous Day
- 4 linhas (muitas vezes zeradas)

3) **Riser P* Totalizer** (para cada riser)
- Production Previous Day
- 4 linhas (muitas vezes zeradas)

**Total de Linhas (típico):**
- Página 1: 2 risers × 6 linhas = 12 linhas
- Página 2: 6 + 4 + 4 + 4 = 18 linhas
- Total típico = 30 linhas

⚠️ **Mas**: o parser não pode falhar se algum bloco não vier no dia.

---

### 2. SUBSEA MPFM (B05, B10, B15)

#### Página 1 - Primeiros 2 Medidores

**Estrutura típica:**
- 2 Medidores subsea
- Cada medidor: 6 linhas de medição + Flow Averages

#### Página 2 - Últimos 2 Medidores + Total

**Seções típicas:**
1) Medidor 3 — 6 linhas + Flow Averages  
2) Medidor 4 — 6 linhas + Flow Averages  
3) **North - Subsea MPFM** — Production Total Previous Day — 6 linhas

**Diferenças do Topside:**
- ❌ Não tem Virtual Flowlines
- ❌ Não tem Totalizers
- ✅ Tem 4 medidores individuais (vs 2 no Topside, tipicamente)

**Total de Linhas (típico):**
- Página 1: 2 medidores × 6 = 12
- Página 2: 2 medidores × 6 + 6 total = 18
- Total típico = 30

⚠️ **Mas**: novamente, não usar como regra estrutural rígida.

---

## 🗂️ TIPOS DE SEÇÃO (section_type)

| Tipo | Descrição | Onde Aparece | Exemplo |
|---|---|---|---|
| INDIVIDUAL | Medidor/riser individual | Topside & Subsea | Riser P5, PE_4 |
| TOTAL | Consolidação por loop | Topside & Subsea | North - Topside MPFM |
| VIRTUAL | Flowlines virtuais | Apenas Topside | North - Virtual Flowlines |
| TOTALIZER | Totalizadores | Apenas Topside | Riser P5 Totalizer |

---

## 📏 LINHAS DE MEDIÇÃO (measurement_type / metric_name)

### 6 Linhas Padrão

| # | Measurement Type | Unit | Campos | Uso |
|---|---|---|---|---|
| 1 | MPFM uncorrected mass | [t] | Gas, Oil, HC, Water, Total | Medição bruta |
| 2 | MPFM corrected mass | [t] | Gas, Oil, HC, Water, Total | **Principal para análises** |
| 3 | PVT reference mass | [t] | Gas, Oil, Water (+ às vezes Total) | Referência PVT |
| 4 | PVT reference volume | [Sm³] | Gas Vol, Oil Vol, Water Vol | Volume padrão |
| 5 | PVT reference mass @20 degC | [t] | Gas, Oil, Water | Massa a 20°C |
| 6 | PVT reference volume @20 degC | [Sm³] | Gas Vol, Oil Vol, Water Vol | Volume a 20°C |

✅ **Observação crítica (ajustada):**
- HC geralmente só é preenchido nas linhas MPFM (1–2).  
- Nas linhas PVT, HC pode aparecer como **“-” (N/A)**. Isso **não invalida** o registro — apenas torna a célula NULL.

---

## ✅ REGRAS DE INCLUSÃO/EXCLUSÃO

### Regra 1: “0.000” vs “-” vs Branco (3 estados)

**Não existem apenas 2 estados (zero vs null). Existem 3:**
- **Numérico** (inclui 0.000) → válido
- **“-”** → N/A (não aplicável) → NULL do tipo **dash_null**
- **Branco** → ausente → NULL do tipo **blank_null**

#### Tabela de decisão

| Tipo | Exemplo | Armazenar | Inclui em somas? | Invalida medidor? |
|---|---|---|---|---|
| Numérico | 2487.430 | value_num=2487.430 | ✅ sim | ❌ não |
| Zero válido | 0.000 | value_num=0.000 | ✅ sim | ❌ não |
| N/A | "-" | value_num=NULL; value_kind=dash_null | ❌ não | ❌ não |
| Ausente | "" (vazio) | value_num=NULL; value_kind=blank_null | ❌ não | ✅ pode (ver regra abaixo) |

✅ **Regra de exclusão por medidor/dia (ajustada):**
- Um medidor/riser entra no relatório do dia **se**:
  - o bloco **aparece no PDF** **e**
  - existe pelo menos **1 valor numérico** na seção **Production** para a métrica **MPFM corrected mass** (ou regra equivalente definida).  
  - **zeros contam** como numéricos.
- Se o bloco **não aparece no PDF**, não entra (independente de allowlist).
- Se o bloco aparece mas os campos chave estão **todos em branco** (ausentes), excluir (dados incompletos).

### Regra 2: Flow Averages (extração vs exibição)

✅ **Extração (sempre):**
- Se a seção Flow Weighted Averages estiver no PDF, **extrair**.

✅ **Exibição/uso no relatório:**
```python
# regra de exibição/uso (não de extração!)
total = corrected_mass_total
if total is None:
    total = corrected_mass_gas + corrected_mass_oil + corrected_mass_water

if total > 0:
    show_flow_averages = True
else:
    show_flow_averages = False
```

---

## 🔄 FLUXO DE PROCESSAMENTO

### Passo 1: Identificar Tipo de Relatório

```python
def identify_report_type(filename, header):
    if 'Topside' in header:
        return 'Topside MPFM'
    elif 'Subsea' in header:
        return 'Subsea MPFM'

    prefix = filename[:3].upper()
    if prefix in ['B03','B08','B13']:
        return 'Topside MPFM'
    if prefix in ['B05','B10','B15']:
        return 'Subsea MPFM'
    return 'UNKNOWN'
```

### Passo 2: Extrair Data de Produção

```python
def extract_production_date(header_text):
    pattern = r'from\s+(\d{4}\.\d{2}\.\d{2})\s+(\d{2}:\d{2})\s+to\s+(\d{4}\.\d{2}\.\d{2})\s+(\d{2}:\d{2})'
    match = re.search(pattern, header_text)
    if not match:
        return None

    start_date = match.group(1).replace('.', '-')  # 2026-01-24
    end_date   = match.group(3).replace('.', '-')  # 2026-01-25

    parts = start_date.split('-')
    return {
        'production_date_iso': start_date,
        'production_date_br': f"{parts[2]}/{parts[1]}/{parts[0]}",
        'period_start': f"{start_date} {match.group(2)}",
        'period_end': f"{end_date} {match.group(4)}"
    }
```

### Passo 3: Processar Seções (sem depender de contagens fixas)

1) detectar **assets** por títulos (linhas com “- TAG” ou títulos de sumário)  
2) dentro do asset detectar seções:
- Production Previous Day
- Production Total Previous Day
- Flow Weighted Averages Previous Day

3) para cada seção, detectar:
- colunas (Gas/Oil/HC/Water/Total ou Gas/Oil/Meter/Water)
- linhas (metric + unit)
- valores (tokens numéricos / “-” / branco)

---

## 📊 ESTRUTURA DE BANCO DE DADOS

### ✅ MODELO RECOMENDADO (NORMALIZADO) — SQLite

```sql
CREATE TABLE IF NOT EXISTS mpfm_values (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source_file TEXT NOT NULL,
  report_type TEXT NOT NULL,
  loop_name TEXT,
  report_datetime TEXT,
  period_start TEXT NOT NULL,
  period_end TEXT NOT NULL,
  production_date TEXT NOT NULL,

  page INTEGER,
  section_type TEXT NOT NULL,
  asset_name TEXT NOT NULL,
  asset_tag TEXT,

  section TEXT NOT NULL,
  scope TEXT NOT NULL,
  metric_name TEXT NOT NULL,
  unit TEXT NOT NULL,
  phase TEXT NOT NULL,

  value_num REAL,
  value_raw TEXT,
  value_kind TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_mpfm_prod_date ON mpfm_values(production_date);
CREATE INDEX IF NOT EXISTS idx_mpfm_asset ON mpfm_values(report_type, asset_tag, production_date);
CREATE INDEX IF NOT EXISTS idx_mpfm_metric ON mpfm_values(metric_name, unit, phase);
```

---

## ✅ CHECKLIST DE VALIDAÇÃO (AJUSTADO)

- [ ] Data de produção = data inicial do período
- [ ] Assets detectados por título (não por contagem fixa)
- [ ] Valores classificados: numérico / '-' / branco
- [ ] Zeros preservados (não virar NULL)
- [ ] '-' tratado como N/A por célula (não invalida medidor)
- [ ] branco tratado como ausente (pode invalidar medidor/dia se linha-chave ausente)
- [ ] Flow Averages: extrair se existir; exibir/usar quando produção > 0
- [ ] Soma dos individuais ≈ Total (tolerância configurável)

---

**Documento atualizado:** 04/02/2026  
**Versão:** 5.1 - Ajustes sem redução (Topside + Subsea)  
**Status:** ✅ Pronto para implementação e ingestão diária

### 3. MPFM **HOURLY** (B03/B05 — por hora)

Os relatórios **Hourly** possuem a **mesma estrutura** dos Daily, mudando apenas:
- o período no cabeçalho (janela de 1 hora), e
- os títulos das seções (“Previous Hour” em vez de “Previous Day”).

#### Cabeçalho (temporal)
- “Hourly Report from YYYY.MM.DD HH:00 to YYYY.MM.DD HH:00”
- O timestamp do relatório (primeira data/hora após o título) é, em geral, o **`period_end`**.

#### Seções e tabelas (produção)
Para cada ponto/totalização, aparecem:

1) **Production Previous Hour**  
   - Mesmas linhas (6) do Daily:
     - MPFM uncorrected mass [t]
     - MPFM corrected mass [t]
     - PVT reference mass [t]
     - PVT reference volume [Sm³]
     - PVT reference mass @20 degC [t]
     - PVT reference volume @20 degC [Sm³]
   - Mesmo conjunto de colunas por tipo de seção:
     - INDIVIDUAL: `Gas | Oil | HC | Water | Total`
     - TOTAL/VIRTUAL: normalmente `Gas | Oil | HC | Water` (sem “Total”)

2) **Flow Weighted Averages Previous Hour**  
   - Mesmas 3 linhas:
     - Pressure [barg]
     - Temperature [°C]
     - Density [kg/m³]
   - Colunas: `Gas | Oil | Meter | Water`  
   - Importante: quando não há produção, pode vir “-” (tratar como NULL).

3) (quando aplicável) **Production Total Previous Hour**  
   - Mesmo formato do Daily (para Total/Virtual).

#### Regra de NULL e agregação
- “-” (traço) = **valor ausente** ⇒ armazenar como NULL e **não usar em somas/estatísticas**.
- “0.000” = valor válido ⇒ entra em somas/fechamento.

#### Check obrigatório: Daily = Σ Hourly (24h)
Para cada `production_date` e para cada `meter_id` (TAG) + `measurement_type`:
- `SUM(hourly[0..23])` deve fechar com o `daily` correspondente.
- Se `hours_present < 24`: status **INCOMPLETO** (não comparar; apenas sinalizar).
- Se `hours_present = 24`: comparar com tolerância configurável (ex.: ±0,001 t para massas; ±0,001 Sm³ para volumes).

## SQL adicional: reconciliação Daily × Hourly

Exemplo (conceitual) para validar fechamento por ponto (massas):

```sql
-- Soma dos 24 horários (HOURLY) vs valor do Daily
WITH hourly AS (
  SELECT
    production_date_iso,
    report_type,
    section_type,
    meter_id,
    measurement_type,
    SUM(oil) AS sum_oil,
    SUM(gas) AS sum_gas,
    SUM(water) AS sum_water,
    SUM(total) AS sum_total,
    COUNT(DISTINCT hour_index) AS hours_present
  FROM production_data
  WHERE granularity='HOURLY'
    AND measurement_type='MPFM corrected mass'
  GROUP BY 1,2,3,4,5
),
daily AS (
  SELECT
    production_date_iso,
    report_type,
    section_type,
    meter_id,
    measurement_type,
    oil AS daily_oil,
    gas AS daily_gas,
    water AS daily_water,
    total AS daily_total
  FROM production_data
  WHERE granularity='DAILY'
    AND measurement_type='MPFM corrected mass'
)
SELECT
  d.*,
  h.sum_oil, h.sum_gas, h.sum_water, h.sum_total,
  (d.daily_oil - h.sum_oil) AS diff_oil,
  (d.daily_gas - h.sum_gas) AS diff_gas,
  (d.daily_water - h.sum_water) AS diff_water,
  (d.daily_total - h.sum_total) AS diff_total,
  h.hours_present,
  CASE
    WHEN h.hours_present < 24 THEN 'INCOMPLETO'
    WHEN ABS(d.daily_total - h.sum_total) <= 0.001 THEN 'OK'
    ELSE 'DIVERGENTE'
  END AS status
FROM daily d
LEFT JOIN hourly h USING (production_date_iso, report_type, section_type, meter_id, measurement_type);
```
