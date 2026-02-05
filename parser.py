from __future__ import annotations
import re, uuid
from dataclasses import dataclass, asdict
from datetime import datetime, date
from typing import Optional, List, Tuple, Dict, Any
import pdfplumber

PT_MONTHS = {"jan":1,"fev":2,"mar":3,"abr":4,"mai":5,"jun":6,"jul":7,"ago":8,"set":9,"out":10,"nov":11,"dez":12}

def parse_pt_date(s: str) -> Optional[date]:
    s=(s or "").strip()
    m=re.match(r"(\d{1,2})/([A-Za-z]{3})/(\d{2})", s)
    if not m: return None
    d=int(m.group(1)); mon=PT_MONTHS.get(m.group(2).lower()); y=2000+int(m.group(3))
    if not mon: return None
    return date(y,mon,d)

def parse_pt_datetime(s: str) -> Optional[datetime]:
    s=(s or "").strip()
    m=re.match(r"(\d{1,2}/[A-Za-z]{3}/\d{2})\s+(\d{1,2}:\d{2})\s*([AP]M)?", s)
    if not m: return None
    d=parse_pt_date(m.group(1))
    if not d: return None
    hh,mm=map(int,m.group(2).split(":"))
    ampm=(m.group(3) or "").upper()
    if ampm=="PM" and hh!=12: hh+=12
    if ampm=="AM" and hh==12: hh=0
    return datetime(d.year,d.month,d.day,hh,mm)

def parse_decimal_comma(x: Any) -> Optional[float]:
    if x is None: return None
    s=str(x).strip()
    if s in ("", "----", "---", "-"): return None
    if re.search(r"\d+,\d+", s):
        s=s.replace(".","").replace(",",".")
    try:
        return float(s)
    except ValueError:
        return None

@dataclass
class LabReport:
    report_uid: str
    report_class: str
    bulletin_no: str
    report_title: str
    platform: Optional[str]=None
    field: Optional[str]=None
    well: Optional[str]=None
    sample_point: Optional[str]=None
    tag_point: Optional[str]=None
    fluid: Optional[str]=None
    issue_datetime: Optional[datetime]=None
    production_date: Optional[date]=None
    test_start: Optional[datetime]=None
    test_end: Optional[datetime]=None
    production_period_start: Optional[datetime]=None
    production_period_end: Optional[datetime]=None
    avg_pressure_kPag: Optional[float]=None
    avg_temperature_C: Optional[float]=None
    point_pressure_kPag: Optional[float]=None
    point_temperature_C: Optional[float]=None
    source_file: Optional[str]=None
    page_count: int=0

@dataclass
class LabSample:
    sample_uid: str
    report_uid: str
    sample_id: Optional[str]
    sample_type: str
    sampling_datetime: Optional[datetime]
    pressure_kPag: Optional[float]
    temperature_C: Optional[float]
    sampler_name: Optional[str]
    analyst_name: Optional[str]
    analyst_reg: Optional[str]
    page_no: int

@dataclass
class LabResult:
    result_uid: str
    sample_uid: str
    assay_name: str
    result_value: Optional[float]
    result_raw: Optional[str]
    uncert_value: Optional[float]
    uncert_raw: Optional[str]
    unit: Optional[str]

@dataclass
class LabEquipment:
    equip_uid: str
    sample_uid: str
    equipment: Optional[str]
    brand: Optional[str]
    model: Optional[str]
    serial: Optional[str]
    next_calibration_date: Optional[date]
    next_calibration_raw: Optional[str]

@dataclass
class LabProcedure:
    proc_uid: str
    report_uid: str
    sample_uid: Optional[str]
    procedure_code: Optional[str]
    procedure_title: Optional[str]

@dataclass
class LabNote:
    note_uid: str
    report_uid: str
    sample_uid: Optional[str]
    note_type: str
    note_text: str

def identify_report_class(text: str, filename: str) -> str:
    if re.search(r"Teste de Poço|Well Test", text, re.I): return "WELL_TEST"
    if re.search(r"Fiscal Metering|Blend Fiscal|Boletim de Resultados de Análise", text, re.I): return "FISCAL_METERING"
    if "WT" in filename.upper(): return "WELL_TEST"
    if "FISCAL" in filename.upper(): return "FISCAL_METERING"
    return "UNKNOWN"

def parse_pdf(path: str) -> Tuple[LabReport, List[LabSample], List[LabResult], List[LabEquipment], List[LabProcedure], List[LabNote]]:
    fn=path.split("/")[-1]
    with pdfplumber.open(path) as pdf:
        t0=pdf.pages[0].extract_text() or ""
        cls=identify_report_class(t0, fn)
        if cls=="WELL_TEST":
            return _parse_well_test(pdf, fn)
        if cls=="FISCAL_METERING":
            return _parse_fiscal(pdf, fn)
        raise ValueError(f"Tipo não reconhecido: {fn}")

def _parse_well_test(pdf: pdfplumber.PDF, fn: str):
    p1=pdf.pages[0]
    t=p1.extract_text() or ""
    gp=lambda pat: (re.search(pat,t,re.I).group(1).strip() if re.search(pat,t,re.I) else None)
    bulletin=gp(r"Nº Boletim:\s*([A-Z0-9\-]+)") or fn
    sample_point=gp(r"Ponto de coleta:\s*(.+?)\n")
    issue=gp(r"Data/Hora de emissão:\s*([^\n]+?)\s+Data do ínicio do teste:")
    issue_dt=parse_pt_datetime(issue) if issue else None
    tsd=gp(r"Data do ínicio do teste:\s*([0-9]{1,2}/[a-z]{3}/[0-9]{2})")
    tst=gp(r"Hora do ínicio do teste:\s*([0-9: ]+[AP]M)")
    ted=gp(r"Data do fim do teste:\s*([0-9]{1,2}/[a-z]{3}/[0-9]{2})")
    tet=gp(r"Hora do fim do teste:\s*([0-9: ]+[AP]M)")
    test_start=parse_pt_datetime(f"{tsd} {tst}") if tsd and tst else None
    test_end=parse_pt_datetime(f"{ted} {tet}") if ted and tet else None
    platform=gp(r"Plataforma:\s*([^\n]+?)\s+Hora do")
    field=gp(r"Campo:\s*([^\n]+?)\s+Data do fim")
    well=gp(r"Poço:\s*([^\n]+?)\s+Hora do fim")
    fluid=gp(r"Fluido:\s*([^\n]+?)\s+Temperatura")
    tag=gp(r"TAG do ponto:\s*([A-Z0-9]+)")
    avg_p=gp(r"Pressão média do teste \(kPag\):\s*([0-9.,]+)")
    avg_t=gp(r"Temperatura média do teste \(°C\):\s*([0-9.,]+)")
    ident=gp(r"Identificação:\s*([A-Z0-9\-]+)\s+Pressão média")

    report_uid=str(uuid.uuid4())
    report=LabReport(
        report_uid=report_uid, report_class="WELL_TEST",
        bulletin_no=bulletin, report_title="Resultado Consolidado das Análises - Teste de Poço",
        platform=platform, field=field, well=well, sample_point=sample_point, tag_point=tag, fluid=fluid,
        issue_datetime=issue_dt, production_date=(test_start.date() if test_start else None),
        test_start=test_start, test_end=test_end,
        avg_pressure_kPag=parse_decimal_comma(avg_p), avg_temperature_C=parse_decimal_comma(avg_t),
        source_file=fn, page_count=len(pdf.pages)
    )

    samples: List[LabSample]=[]
    results: List[LabResult]=[]
    equipment: List[LabEquipment]=[]
    procedures: List[LabProcedure]=[]
    notes: List[LabNote]=[]

    consol_uid=str(uuid.uuid4())
    samples.append(LabSample(consol_uid, report_uid, ident, "CONSOLIDATED", None,
                             parse_decimal_comma(avg_p), parse_decimal_comma(avg_t), None, None, None, 1))
    for table in (p1.extract_tables() or []):
        if table and table[0] and str(table[0][0]).strip()=="Resultado":
            for row in table[2:]:
                if not row or not row[0]: continue
                results.append(LabResult(str(uuid.uuid4()), consol_uid, str(row[0]).replace("\n"," ").strip(),
                                         parse_decimal_comma(row[1]), row[1], parse_decimal_comma(row[2]), row[2], row[3]))

    for pno in range(1,len(pdf.pages)):
        pg=pdf.pages[pno]; tt=pg.extract_text() or ""
        g=lambda pat: (re.search(pat,tt,re.I).group(1).strip() if re.search(pat,tt,re.I) else None)
        sid=g(r"Identificação:\s*([A-Z0-9\-]+)\s+Responsável pela análise")
        press=g(r"Pressão teste \(kPag\):\s*([0-9.,]+)")
        temp=g(r"Temperatura do teste \(°C\):\s*([0-9.,]+)")
        sampler=g(r"Responsável pela amostragem:\s*([^\n]+?)\s+Identificação:")
        analyst=g(r"Responsável pela análise:\s*([^\n]+?)\s+Fluido:")
        reg=g(r"Registro do responsável análise:\s*([0-9]+)")
        sd=g(r"Data da amostragem:\s*([0-9]{1,2}/[a-z]{3}/[0-9]{2})")
        st=g(r"Hora da amostragem:\s*([0-9: ]+[AP]M)")
        sdt=parse_pt_datetime(f"{sd} {st}") if sd and st else None

        suid=str(uuid.uuid4())
        samples.append(LabSample(suid, report_uid, sid, "INDIVIDUAL", sdt,
                                 parse_decimal_comma(press), parse_decimal_comma(temp), sampler, analyst, reg, pno+1))

        for table in (pg.extract_tables() or []):
            if table and table[0] and str(table[0][0]).strip()=="Resultado":
                for row in table[2:]:
                    if not row or not row[0]: continue
                    results.append(LabResult(str(uuid.uuid4()), suid, str(row[0]).replace("\n"," ").strip(),
                                             parse_decimal_comma(row[1]), row[1], parse_decimal_comma(row[2]), row[2], row[3]))
            if len(table)>1 and table[1] and table[1][0]=="Equipamento":
                for row in table[2:]:
                    if not row or not row[0] or row[0].strip() in ("","Procedimentos"): continue
                    if str(row[0]).startswith("3500-"): break
                    equipment.append(LabEquipment(str(uuid.uuid4()), suid, row[0], row[1], row[2], row[3],
                                                  parse_pt_date(row[4] or ""), row[4]))

        for line in tt.splitlines():
            if re.match(r"\s*3500-[A-Z0-9\-]+", line):
                code=line.split()[0].strip()
                title=line[len(code):].strip()
                procedures.append(LabProcedure(str(uuid.uuid4()), report_uid, suid, code, title))

    for line in t.splitlines():
        if "As incertezas declaradas" in line:
            notes.append(LabNote(str(uuid.uuid4()), report_uid, None, "UNCERTAINTY_STATEMENT", line.strip()))
    return report, samples, results, equipment, procedures, notes

def _parse_fiscal(pdf: pdfplumber.PDF, fn: str):
    pg=pdf.pages[0]; t=pg.extract_text() or ""
    gp=lambda pat: (re.search(pat,t,re.I).group(1).strip() if re.search(pat,t,re.I) else None)
    bulletin=gp(r"Nº Boletim:\s*([A-Z0-9\-]+)") or fn
    sample_point=gp(r"Ponto de coleta:\s*(.+?)\n")
    platform=gp(r"Plataforma:\s*([^\n]+?)\s+TAG do Ponto:")
    tag=gp(r"TAG do Ponto:\s*([A-Z0-9]+)")
    field=gp(r"Campo:\s*([^\n]+?)\s+Pressão")
    pressure=gp(r"Pressão no ponto \(kPag\):\s*([0-9.,]+)")
    temp=gp(r"Temperatura no ponto \(°C\):\s*([0-9.,]+)")
    issue=gp(r"Data/Hora da emissão:\s*([0-9]{1,2}/[a-z]{3}/[0-9]{2}\s+[0-9: ]+[AP]M)")
    issue_dt=parse_pt_datetime(issue) if issue else None
    sampler=gp(r"Responsável pela amostragem:\s*([^\n]+?)\s+Data da coleta:")
    analyst=gp(r"Responsável pela análise:\s*([^\n]+?)\s+Hora da coleta:")
    reg=gp(r"Registro do responsável análise:\s*([0-9]+)")
    cd=gp(r"Data da coleta:\s*([0-9]{1,2}/[a-z]{3}/[0-9]{2})")
    ct=gp(r"Hora da coleta:\s*([0-9: ]+[AP]M)")
    sample_id=gp(r"Identificação da Amostra:\s*([A-Z0-9\-]+)\s+Fluido:")
    fluid=gp(r"Fluido:\s*([^\n]+)")
    prod=gp(r"Período de Produção:\s*([0-9]{1,2}/[a-z]{3}\s+[0-9:]{2,5}\s+até\s+[0-9]{1,2}/[a-z]{3}\s+[0-9:]{2,5})")
    pstart=pend=None
    if prod:
        m=re.match(r"(\d{1,2}/[a-z]{3})\s+(\d{2}:\d{2})\s+até\s+(\d{1,2}/[a-z]{3})\s+(\d{2}:\d{2})", prod, re.I)
        if m:
            yr=(parse_pt_date(cd).year if cd and parse_pt_date(cd) else (issue_dt.year if issue_dt else datetime.utcnow().year))
            d1=int(m.group(1).split("/")[0]); mon1=PT_MONTHS[m.group(1).split("/")[1].lower()]
            d2=int(m.group(3).split("/")[0]); mon2=PT_MONTHS[m.group(3).split("/")[1].lower()]
            h1,mi1=map(int,m.group(2).split(":")); h2,mi2=map(int,m.group(4).split(":"))
            pstart=datetime(yr,mon1,d1,h1,mi1); pend=datetime(yr,mon2,d2,h2,mi2)

    report_uid=str(uuid.uuid4())
    report=LabReport(report_uid, "FISCAL_METERING", bulletin, "Boletim de Resultados de Análise",
                     platform, field, None, sample_point, tag, fluid, issue_dt,
                     (pstart.date() if pstart else None),
                     production_period_start=pstart, production_period_end=pend,
                     point_pressure_kPag=parse_decimal_comma(pressure), point_temperature_C=parse_decimal_comma(temp),
                     source_file=fn, page_count=len(pdf.pages))

    suid=str(uuid.uuid4())
    sdt=parse_pt_datetime(f"{cd} {ct}") if cd and ct else None
    samples=[LabSample(suid, report_uid, sample_id, "SINGLE", sdt,
                       parse_decimal_comma(pressure), parse_decimal_comma(temp),
                       sampler, analyst, reg, 1)]
    results=[]
    equipment=[]
    procedures=[]
    notes=[]

    for table in (pg.extract_tables() or []):
        if table and table[0] and str(table[0][0]).strip()=="Resultado":
            for row in table[2:]:
                if not row or not row[0]: continue
                results.append(LabResult(str(uuid.uuid4()), suid, str(row[0]).replace("\n"," ").strip(),
                                         parse_decimal_comma(row[1]), row[1], parse_decimal_comma(row[2]), row[2], row[3]))
        if len(table)>1 and table[1] and table[1][0]=="Equipamento":
            for row in table[2:]:
                if not row or not row[0] or row[0].strip() in ("","Procedimentos"): continue
                if str(row[0]).startswith("3500-"): break
                equipment.append(LabEquipment(str(uuid.uuid4()), suid, row[0], row[1], row[2], row[3],
                                              parse_pt_date(row[4] or ""), row[4]))
    for line in t.splitlines():
        if re.match(r"\s*3500-[A-Z0-9\-]+", line):
            code=line.split()[0].strip()
            title=line[len(code):].strip()
            procedures.append(LabProcedure(str(uuid.uuid4()), report_uid, suid, code, title))

    m=re.search(r"Observações\s*(.+?)\nAs incertezas declaradas", t, re.S|re.I)
    if m:
        obs=" ".join([ln.strip() for ln in m.group(1).splitlines() if ln.strip()])
        if obs:
            notes.append(LabNote(str(uuid.uuid4()), report_uid, suid, "OBSERVATIONS", obs))
    m2=re.search(r"As incertezas declaradas.*", t)
    if m2:
        notes.append(LabNote(str(uuid.uuid4()), report_uid, None, "UNCERTAINTY_STATEMENT", m2.group(0).strip()))
    return report, samples, results, equipment, procedures, notes

def to_dicts(report: LabReport, samples: List[LabSample], results: List[LabResult],
             equipment: List[LabEquipment], procedures: List[LabProcedure], notes: List[LabNote]) -> Dict[str, List[dict]]:
    return {
        "report":[asdict(report)],
        "samples":[asdict(s) for s in samples],
        "results":[asdict(r) for r in results],
        "equipment":[asdict(e) for e in equipment],
        "procedures":[asdict(p) for p in procedures],
        "notes":[asdict(n) for n in notes],
    }
