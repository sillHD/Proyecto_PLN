from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'app'))
from views.presentation import display_rows, percentage, fecha

def test_display_does_not_change_source():
    row={'group':'PR-01','rate':.04,'inspected':100}
    assert display_rows([row])==[{'Grupo':'PR-01','Tasa':'4,0 %','Inspeccionadas':100}]
    assert row['rate']==.04

def test_unknown_is_not_zero():
    assert percentage(None)=='Sin datos'
    assert percentage(0)=='0,0 %'

def test_colombia_time():
    assert fecha('2026-11-30T00:00:00+00:00')=='29/11/2026 19:00:00 (Colombia)'
