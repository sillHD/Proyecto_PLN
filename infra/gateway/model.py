"""OpenRouter HTTP adapter with fail-closed budget and no paid calls by default."""
import json
import math
from urllib.parse import urlparse
import httpx
from .contracts import Fault

class Router:
    def __init__(self, settings, store, client):
        self.s,self.store,self.client=settings,store,client
    async def complete(self, messages, tools):
        s=self.s
        base=s['OPENROUTER_BASE_URL'].rstrip('/')
        is_stub=urlparse(base).hostname in {'127.0.0.1','localhost','model-stub'}
        if is_stub:
            if s.get('ALLOW_LOCAL_MODEL_STUB')!='true':
                raise Fault('DEPENDENCY_UNAVAILABLE','Servidor de modelo de prueba no autorizado',503)
        elif base!='https://openrouter.ai/api/v1':
            raise Fault('DEPENDENCY_UNAVAILABLE','URL de OpenRouter no admitida',503)
        elif s.get('ALLOW_PAID_AI')!='true':
            raise Fault('AI_DISABLED','IA pagada deshabilitada. Configure y autorice antes de usar créditos.',503)
        key=s.get('OPENROUTER_API_KEY','')
        model=s.get('OPENROUTER_MODEL','')
        if not key or not model.startswith('deepseek/'):
            raise Fault('DEPENDENCY_UNAVAILABLE','Configurar clave y un modelo DeepSeek compatible',503)
        headers={'Authorization':'Bearer '+key}
        try:
            models=(await self.client.get(base+'/models',headers=headers)).raise_for_status().json()['data']
            candidate=next(x for x in models if x['id']==model)
            if not {'tools','temperature'}.issubset(set(candidate.get('supported_parameters',[]))):
                raise ValueError('Parámetros incompatibles')
            price=candidate['pricing']
            p_in,p_out=float(price['prompt']),float(price['completion'])
            request_price=float(price.get('request','0') or 0)
            if not all(math.isfinite(x) and x>=0 for x in (p_in,p_out,request_price)) or p_in+p_out<=0:
                raise ValueError('Tarifa no verificable')
            balance=(await self.client.get(base+'/key',headers=headers)).raise_for_status().json()['data']
            remaining=balance.get('limit_remaining')
            if remaining is None or not math.isfinite(float(remaining)) or float(remaining)<0:
                raise ValueError('Configurar límite de crédito en la clave OpenRouter')
            max_out=int(s['AI_MAX_OUTPUT_TOKENS'])
            prompt_size=len(json.dumps([messages,tools],ensure_ascii=False).encode())+2048
            if prompt_size>48000: raise Fault('CONTEXT_LIMIT','Contexto excede el límite seguro; abra nueva conversación',400)
            ceiling=prompt_size*p_in+max_out*p_out+request_price
            if float(remaining)<ceiling: raise Fault('BUDGET_EXCEEDED','Saldo de la clave insuficiente',429)
            budget=float(s['AI_BUDGET_USD'])-float(s['AI_RESERVE_USD'])
            reservation=self.store.reserve(ceiling,budget)
            body=dict(model=model,messages=messages,tools=tools,temperature=0,max_tokens=max_out,
                      parallel_tool_calls=False,reasoning={'enabled':False},
                      provider=dict(require_parameters=True,sort='price',max_price=dict(prompt=p_in*1e6,completion=p_out*1e6)))
            # No retry: timeout/uncertain charge keeps the full reservation.
            r=await self.client.post(base+'/chat/completions',json=body,headers=headers)
            r.raise_for_status(); data=r.json()
            usage=data.get('usage',{})
            cost=usage.get('cost')
            if cost is not None:
                cost=float(cost)
                if not math.isfinite(cost) or cost<0: raise ValueError('Costo inválido')
            self.store.settle(reservation,cost,usage,data.get('provider'))
            if cost is not None and cost>ceiling:
                raise Fault('BUDGET_EXCEEDED','Costo superó la reserva; revisar tarifa antes de continuar',429)
            choice=data['choices'][0]
            if choice.get('finish_reason')=='length': raise Fault('MODEL_LIMIT','El modelo agotó su salida; no se ejecutaron nuevas acciones',503)
            message=choice['message']
            if not isinstance(message,dict) or message.get('role')!='assistant': raise ValueError('Mensaje inválido')
            # Never retain reasoning or arbitrary provider payloads.
            return {k:message[k] for k in ('role','content','tool_calls') if k in message}
        except Fault: raise
        except (httpx.HTTPError,KeyError,StopIteration,TypeError,ValueError):
            raise Fault('DEPENDENCY_UNAVAILABLE','No se pudo verificar o consultar el modelo. No hubo reintento automático.',503,True)
