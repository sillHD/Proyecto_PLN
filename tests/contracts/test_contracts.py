import json
from pathlib import Path
import unittest
from jsonschema import Draft202012Validator,ValidationError
from infra.gateway.contracts import ConfirmRequest
from pydantic import ValidationError as ModelError
ROOT=Path(__file__).resolve().parents[2]
class ContractTests(unittest.TestCase):
    def test_examples_validate(self):
        for stem,kind in [('chat-request','chat'),('chat-response','response'),('confirm-request','confirm'),('query-request','query-request')]:
            schema=json.loads((ROOT/f'contracts/v1/{kind}.schema.json').read_text())
            Draft202012Validator.check_schema(schema)
            Draft202012Validator(schema).validate(json.loads((ROOT/f'contracts/v1/examples/{stem}.json').read_text()))
    def test_confirm_cannot_be_false_number_or_string(self):
        body=json.loads((ROOT/'contracts/v1/examples/confirm-request.json').read_text())
        for bad in [False,1,'true',None]:
            with self.assertRaises(ModelError):ConfirmRequest.model_validate({**body,'confirmed':bad})
    def test_no_confirmation_tool(self):
        tools=json.loads((ROOT/'contracts/v1/tools.json').read_text())
        self.assertFalse(any('confirm' in x['function']['name'] for x in tools))
    def test_workflow_loop_and_settings(self):
        w=json.loads((ROOT/'n8n/workflow.json').read_text())
        nodes={x['name']:x for x in w['nodes']}
        self.assertIn('Ejecutar herramientas permitidas',nodes)
        self.assertIn('Razonar con modelo',nodes)
        self.assertEqual(w['settings']['saveDataSuccessExecution'],'none')
        self.assertEqual(w['settings']['saveDataErrorExecution'],'none')
        self.assertFalse(w['active'])
        self.assertEqual(nodes['Entrada chat']['parameters']['path'],'bodega/v1/chat')
        self.assertEqual(nodes['Entrada consulta']['parameters']['path'],'bodega/v1/query')
        self.assertEqual(w['connections']['Consultar vista sin modelo']['main'][0][0]['node'],'Respuesta consulta')
        for n in w['nodes']:self.assertNotIn('credentials',n)
if __name__=='__main__':unittest.main()
