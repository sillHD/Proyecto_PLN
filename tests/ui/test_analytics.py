from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'app'))
from quality_fixtures import CASES,PERIOD,fetch_fixture
from reports.quality_report import csv_quality,excel_quality,pdf_quality
import pytest
from io import BytesIO
from openpyxl import load_workbook

@pytest.mark.parametrize('case',list(CASES))
def test_fixture(case):
    c=CASES[case]; s=fetch_fixture(c['scope'],c['target_id'],*PERIOD,c['stage'],c['comparison'])
    assert s['metrics'][0]['rate']==c['totals'][2]
    assert s['warnings'] and s['snapshot_id']
    assert all(g['rate'] is None if not g['inspected'] else g['rate']==g['nonconforming']/g['inspected'] for g in s['groups'])

def test_unknown():
    assert fetch_fixture('lote','UNKNOWN',*PERIOD,'bodega','ninguna') is None

def test_exports():
    s=fetch_fixture('referencia','REF-BR-01',*PERIOD,'bodega','proveedor')
    assert s['analysis_id'] in csv_quality(s).decode('utf-8-sig')
    wb=load_workbook(BytesIO(excel_quality(s))); assert wb['Métricas']['C2'].value==.08
    assert pdf_quality(s).startswith(b'%PDF')
