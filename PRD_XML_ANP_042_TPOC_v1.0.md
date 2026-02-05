# PRD_XML_ANP_042_TPOC_v1.0
**XML 042 — TPOC (Teste de Poço) | i‑Engine / ANP (Manual SFP)**

> Este documento consolida as regras **necessárias para gerar e validar** o XML **tipo 042 (TPOC)** com base:
> - no documento **“TPOC – Envio de Teste de Poço”** (regras de layout/campos e instruções gerais); e
> - no **Manual de Validação da Produção SFP v1** (regras operacionais/semânticas de aplicação de potenciais).

---

## 1) Identificação e objetivo do XML 042 (TPOC)

O arquivo **042 (TPOC)** é usado para **enviar resultados de Teste de Poço** ao i‑Engine, incluindo:
- identificação do poço e **tipo de teste**;
- data/hora do teste e **data/hora de aplicação do potencial**;
- marcação de validade;
- **potenciais** (óleo, gás, água);
- referência do relatório que embasa o valor.

O XML pode conter **0..n** registros de teste de poço no mesmo arquivo.  
Cada registro fica em um elemento **`<TESTE_POCO>`** dentro de uma lista.

---

## 2) Nome do arquivo e extensões aceitas

### 2.1 Padrão de nome
Formato aceito (conforme i‑Engine/TPOC):  
`042_bbbbbbbb_ccccccccccccccc.xml` **ou** `042_bbbbbbbb_ccccccccccccccc.zip`  
onde:
- `bbbbbbbb` = **CNPJ8** (8 dígitos)
- `cccccccccccccc` = **AAAAMMDDHHmmSS** (14 dígitos)

> Observação: há menção a `ccccccccccccccc` como “data/hora da geração” (15 caracteres) no material i‑Engine; na prática, o padrão usado nos exemplos e demais XMLs do projeto é **14 caracteres** (AAAAMMDDHHmmSS). Trate isso como regra do **i‑Engine** (geração), mas valide com o time/ambiente (staging) se houver rejeição.

---

## 3) Regras gerais de preenchimento e formatação

### 3.1 Conformidade com XSD e XML de referência
O XML **deve seguir** o **XSD** e o **XML de referência** disponibilizados no i‑Engine; a estrutura não deve ser alterada “mesmo que a informação não seja pertinente”.  
Isso vale especialmente para **presença de blocos/listas** e nomes de tags.

### 3.2 Naturezas (tipos) e formatos
As naturezas e formatos relevantes ao 042 incluem:
- **DATA**: `DD/MM/AAAA`
- **DATA_HORA**: `DD/MM/AAAA HH:mm:SS` (**19 caracteres**)  
- **RACIONAL**: número com **vírgula** como separador decimal, **sem ponto** e **sem separador de milhar** (ex.: `26527,354`)

> Como regra de qualidade: rejeite (ou sinalize QA) qualquer valor RACIONAL com “.” decimal ou com “,” como milhar.

---

## 4) Estrutura lógica do XML 042

Estrutura (nível de conteúdo) conforme o documento TPOC:

- Grupo **`TESTE_POCO`**: **Obrigatório** (pelo menos a lista deve existir; pode estar vazia conforme regras do i‑Engine).
- Grupo **`SEPARADOR`**: **Obrigatório apenas quando `IND_TIPO_TESTE = 'T'`** (Teste por Separador).  
  Para **Multifásico (“M”)** (cenário diário de MPFM), o bloco **SEPARADOR não é usado**.

---

## 5) Campos do grupo TESTE_POCO (obrigatórios)

> Todos os campos abaixo constam como **obrigatórios** no layout TPOC para `TESTE_POCO`.

| Campo | Descrição | Unidade | Natureza | Tamanho | Obrig. |
|---|---|---:|---|---:|:--:|
| `COD_CADASTRO_POCO` | Código ANP do cadastro do poço | – | TEXTO | 14 | SIM |
| `IND_TIPO_TESTE` | Indicador do tipo de teste | – | TEXTO | 1 | SIM |
| `DHA_TESTE` | Data/hora de realização do teste | – | DATA_HORA | 19* | SIM |
| `DHA_APLICACAO` | Data/hora a partir da qual o potencial é aplicado | – | DATA_HORA | 19* | SIM |
| `IND_VALIDO` | Indica se o teste/potencial é válido | – | SIM_NAO | 1 | SIM |
| `MED_POTENCIAL_OLEO` | Potencial de óleo | m³/d | RACIONAL | 13 (8,5) | SIM |
| `MED_POTENCIAL_GAS` | Potencial de gás | **1.000 Nm³/d** | RACIONAL | 13 (8,5) | SIM |
| `MED_POTENCIAL_AGUA` | Potencial de água | m³/d | RACIONAL | 13 (8,5) | SIM |
| `NOM_RELATORIO` | Nome/identificação do relatório de origem | – | TEXTO | 50 | SIM |

\* O layout TPOC lista “DATA_HORA”; a definição de formato “19 caracteres” vem da seção de naturezas e deve ser respeitada.

### 5.1 Enumeradores de IND_TIPO_TESTE
No Manual SFP, o **Tipo de teste** pode ser:  
- **F** (Produção / Flowing)  
- **A** (Representatividade / Validada)  
- **G** (Gradiente)  
- **S** (Subida)  
- **R** (Rampa)

No **projeto**, para o caso “Multifásico diário” usa-se **`M`**; e para “Teste por Separador” aparece **`T`** nos exemplos do próprio projeto.  
Como o código `M`/`T` pode ser uma convenção do i‑Engine/ambiente, trate como enumerador suportado pelo **processo do projeto** e valide em ambiente se houver rejeição.

---

## 6) Bloco SEPARADOR (somente quando IND_TIPO_TESTE='T')

Quando `IND_TIPO_TESTE='T'`, além do `TESTE_POCO`, o XML inclui o grupo **SEPARADOR**, com campos típicos de:
- vazões e volumes do separador de teste (óleo/água/gás)
- BSW, shrinkage, Rs (solubilidade), cromatografia e condições P/T
- rastreio (instalação, tag do ponto de medição, nº de série do elemento primário)
- nomes de relatórios suporte (BSW, shrinkage, Rs, cromatografia, etc.)

**Observação prática (geração):** se o tipo for `M`, não emita SEPARADOR; se for `T`, valide que todos os campos obrigatórios do bloco estão presentes e dentro dos limites.

---

## 7) Regras de negócio/validação (Manual SFP)

### 7.1 Quando um Teste de Poço pode ser aplicado
O Manual SFP indica que o teste de poço **só pode ser aplicado após** a **abertura** e o **fechamento do poço** no sistema (SFP).  
Ou seja: `DHA_APLICACAO` deve ser coerente com o instante de fechamento (fim do teste).

### 7.2 Regras para “Multifásico diário” (MPFM) — tipo M
Quando o poço produz por **Medidor Multifásico**, o manual descreve que o potencial é:
- **gerado diariamente** para **produtores e injetores**; e
- **aplicado no início do dia de produção**, mudando no início de cada dia.

**Implicação para geração (tipo M):**
- Para cada dia de produção D, gere registros com `DHA_APLICACAO` = início do dia (00:00) do dia D (ou a data/hora ajustada do nó, se aplicável).
- Apenas registros `IND_VALIDO='S'` devem entrar no rateio/BRDP.

### 7.3 Uso no BRDP (rateio): média ponderada pelo tempo de vigência
O Manual SFP descreve que o BRDP é a **média ponderada** dos potenciais aplicados durante o dia:
- Quando um potencial é aplicado, ele vale **até o momento em que um novo potencial for aplicado**.
- No cálculo diário, considera-se a duração (tempo) de cada potencial válido no dia.

**Fórmula operacional (para um poço, em um dia D):**
```
BRDP_D = ( Σ (Potencial_i × Δt_i) ) / ( Σ Δt_i )
```
onde:
- `Potencial_i` = valor de potencial (óleo/gás/água) com `IND_VALIDO='S'`
- `Δt_i` = duração (em horas ou segundos) em que `Potencial_i` vigorou no dia

### 7.4 Ajuste de data/hora de aplicação por “nó de apropriação”
No Manual SFP, a **data/hora da aplicação** pode ter uma versão “ajustada” a partir da **hora de fechamento do nó de apropriação**.
A lógica de validação sugere:
- usar a hora de fechamento do nó como referência; e
- em cenários específicos, corrigir para o **início do dia de produção**.

**Implicação para o validador:**
- Calcular um `DHA_APLICACAO_AJUSTADA` (derivado) para QA;
- se houver divergência com `DHA_APLICACAO`, emitir alerta com recomendação.

### 7.5 Itens de validação explícitos (TPOC)
O Manual lista como variáveis principais para validação do TPOC:
- `COD_CADASTRO_POCO`
- `DHA_APLICACAO`
- `IND_VALIDO`
- `MED_POTENCIAL_OLEO` (e, por extensão, gás/água no mesmo padrão)

---

## 8) Checklist de validação (o que sua aplicação deve checar)

### 8.1 Validações de forma (XML)
1. **Nome do arquivo** atende ao padrão (prefixo 042 + CNPJ8 + timestamp).
2. XML é **bem-formado** (parse XML OK).
3. Estrutura conforme XSD/referência (tags esperadas, listas/grupos).
4. **Sem espaços/acentos** em tags (uso exato do schema).
5. Encoding e declaração XML seguem o padrão adotado no ambiente (no projeto, `iso-8859-1` aparece nos exemplos).

### 8.2 Validações de campo (por TESTE_POCO)
1. Campos obrigatórios presentes e **não vazios**.
2. Comprimentos máximos respeitados (14, 1, 50, etc.).
3. `DATA_HORA` no formato `DD/MM/AAAA HH:mm:SS` (19 chars).
4. `IND_VALIDO` ∈ {`S`,`N`}.
5. `MED_POTENCIAL_*`:
   - usa vírgula decimal;
   - não usa separador de milhar;
   - respeita limites de dígitos (8 antes, 5 depois, conforme `13 (8,5)`).
6. Unidades coerentes:
   - `MED_POTENCIAL_GAS` em **1.000 Nm³/d** (converter se a fonte estiver em Sm³/d, Nm³/d, etc.).
7. `NOM_RELATORIO` sempre preenchido (ex.: “Daily_Subsea_YYYY-MM-DD”, “WellTest_PE4_YYYYMMDD”, etc.).

### 8.3 Validações semânticas (negócio)
1. `DHA_APLICACAO` coerente com regra do processo:
   - teste tradicional: **após fechamento** do teste;
   - multifásico diário: **início do dia de produção**.
2. Se houver múltiplos potenciais no dia (mesmo poço):
   - ordenar por `DHA_APLICACAO`;
   - garantir que intervalos Δt somem o dia (ou sinalizar lacunas).
3. Cálculo de BRDP (QA): validar que a média ponderada está consistente com o histórico de aplicações.
4. Ignorar `IND_VALIDO='N'` no rateio/cálculos.
5. Se houver “ajuste por nó” (quando aplicável):
   - calcular `DHA_APLICACAO_AJUSTADA`;
   - sinalizar divergências.

---

## 9) Como gerar o 042 a partir do Daily Subsea (Bacalhau) — guia prático

> Esta seção é “de engenharia de dados” (não normativa), para conectar o 042 às fontes diárias do projeto.

### 9.1 Entradas mínimas por poço (por dia D)
- `cod_cadastro_poco` (cadastro ANP do poço) — catálogo do projeto (tabela poço→código)
- `tipo_teste` = **M** (multifásico diário)
- `dha_aplicacao` = início do dia de produção D (ou timestamp ajustado)
- `dha_teste` = timestamp do cálculo/fechamento do potencial (pode ser igual ao `dha_aplicacao` no caso diário)
- `ind_valido` (S/N) — regra operacional/QA
- `pot_oil_m3_d` (RACIONAL)
- `pot_gas_1000Nm3_d` = `gas_Nm3_d / 1000`
- `pot_water_m3_d` (RACIONAL)
- `nom_relatorio` = identificador do artefato diário (ex.: nome do Daily report)

### 9.2 Exemplo de conversão (quando a fonte está em Sm³/d)
Se o Daily report trouxer:
- `Total gas = 2.401.163,013 Sm³/d`  
então:
- `MED_POTENCIAL_GAS = 2401,163` (1.000 Nm³/d, com vírgula decimal)

### 9.3 Recomendação de rastreabilidade
No banco (SQLite), guarde:
- valores brutos (como vieram)
- valores convertidos (para XML)
- regra aplicada (ex.: `UNIT_CONV_GAS_SM3D_TO_1000NM3D`)
- hash do artefato fonte (para auditoria)

---

## 10) Saídas esperadas (para Replit / app)
1. **Gerador 042** (por dia) a partir dos Daily Subsea + catálogo poço.
2. **Validador 042**:
   - validação sintática (XML/XSD)
   - validação de campos (tipo/forma)
   - validação semântica (aplicação/BRDP/tempo)
3. **Relatório de conformidade** (por arquivo e por poço/dia), com:
   - lista de erros (hard fail)
   - lista de alertas (QA)
   - resumo de conversões aplicadas

---
