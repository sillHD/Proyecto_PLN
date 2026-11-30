"""Read-only model/credit inspection. Never sends chat/completions or prints a key."""
import json
import math
import os
import httpx

def rank_models(models):
    rows=[]
    for m in models:
        if not m.get('id','').startswith('deepseek/') or not {'tools','temperature'}.issubset(m.get('supported_parameters',[])):continue
        try:
            p=m['pricing'];a,b=float(p['prompt']),float(p['completion']);r=float(p.get('request',0) or 0)
            if not all(math.isfinite(x) and x>=0 for x in (a,b,r)) or a+b==0:continue
        except (ValueError,KeyError,TypeError):continue
        rows.append(dict(model=m['id'],input_per_million=a*1e6,output_per_million=b*1e6,
            example_5000_in_1000_out_usd=5000*a+1000*b+r))
    return sorted(rows,key=lambda r:r['example_5000_in_1000_out_usd'])

if __name__=='__main__':
    key=os.getenv('OPENROUTER_API_KEY','')
    if not key:raise SystemExit('Configurar OPENROUTER_API_KEY por entorno seguro; no se realizó ninguna petición')
    try:
        with httpx.Client(timeout=15,trust_env=False,follow_redirects=False) as c:
            h={'Authorization':'Bearer '+key}
            r=c.get('https://openrouter.ai/api/v1/models',headers=h);r.raise_for_status()
            rows=rank_models(r.json()['data'])
            k=c.get('https://openrouter.ai/api/v1/key',headers=h);k.raise_for_status()
            balance=k.json()['data'].get('limit_remaining')
        print(json.dumps(dict(credit_limit_remaining=balance,models=rows[:10]),ensure_ascii=False,indent=2))
        print('Solo consultas GET. Ranking orientativo por carga 5000/1000; validar proveedor y prueba acotada antes de elegir.')
    except (httpx.HTTPError,KeyError,ValueError):
        raise SystemExit('No se pudo verificar el catálogo o el límite de la clave; no se consumió IA')
