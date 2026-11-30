from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'app'))
import pytest
from fixtures import balances
from views.inventory import inventory_rows, filter_rows
from views.orders import order_snapshot
from views.logistics import logistics_snapshot

@pytest.mark.parametrize('held',[0,5])
def test_inventory_same_fixture(held):
    rows=inventory_rows(held)
    assert sum(r['quantity'] for r in rows)==balances(held)['physical_quantity']
    assert rows[1]['quantity']==held
    assert rows[0]['reference_id'] is None

def test_filters():
    rows=inventory_rows(5)
    assert filter_rows(rows,lot='l-025',quality='held')[0]['quantity']==5
    assert filter_rows(rows,lot='unknown')==[]
    assert len(filter_rows(rows,location='Sin datos'))==2

def test_order_after_block():
    p=order_snapshot(5)
    assert (p['original_quantity'],p['usable_quantity'],p['replacement_needed'])==(30,25,5)
    assert p['affected'] and p['order_status'] is None

def test_order_before_block():
    assert not order_snapshot(0)['affected']

def test_logistics_no_external_effects():
    s=logistics_snapshot(5)
    assert s['replacement_needed']==5
    assert s['calendar']=='No ejecutado' and s['notification']=='No enviada'
    assert s['new_date'] is None
