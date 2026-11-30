from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'app'))
from views.dashboard import snapshot
from reports.csv_report import csv_bytes, safe
from reports.excel_report import excel_bytes
from reports.pdf_report import pdf_bytes
from openpyxl import load_workbook
from io import BytesIO
import pytest

@pytest.mark.parametrize('held',[0,5])
def test_snapshot(held):
    s=snapshot(held)
    assert s['metrics'][0]['valor']==40
    assert s['metrics'][2]['valor']==held/40
    assert s['metrics'][5]['valor'] is None

def test_filter():
    s=snapshot(5,quality='held')
    assert s['metrics'][0]['valor']==5 and s['metrics'][1]['valor'] is None
    assert snapshot(0,lot='unknown')['metrics'][0]['valor'] is None

def test_csv():
    s=snapshot(5); data=csv_bytes(s).decode('utf-8-sig')
    assert s['generated_at'] in data and '0.125' in data
    assert safe('=1+1')=="'=1+1"

def test_excel():
    s=snapshot(5); wb=load_workbook(BytesIO(excel_bytes(s)))
    assert wb['Indicadores']['B4'].value==.125
    assert wb['Indicadores']['B7'].value is None
    assert wb['Inventario']['E3'].value==5

def test_pdf():
    assert pdf_bytes(snapshot(5)).startswith(b'%PDF')
