"""Google Calendar + Telegram adapters. No automatic retry after uncertain delivery.
Telegram sendMessage has no client idempotency key; unknown results require manual reconciliation.
"""
from urllib.parse import quote
import httpx
from .contracts import Fault

class DeliveryError(Exception):
    def __init__(self, code, uncertain=False):
        self.code,self.uncertain=code,uncertain

class External:
    def __init__(self,settings,client):self.s,self.client=settings,client
    def enabled(self):
        if self.s.get('ENABLE_EXTERNAL_WRITES')!='true':raise DeliveryError('EXTERNAL_WRITES_DISABLED')
    async def calendar(self,event):
        self.enabled();s=self.s
        required=['GOOGLE_CLIENT_ID','GOOGLE_CLIENT_SECRET','GOOGLE_REFRESH_TOKEN','GOOGLE_CALENDAR_ID']
        if not all(s.get(k) for k in required):raise DeliveryError('CALENDAR_NOT_CONFIGURED')
        try:
            # Refresh is not a delivery and can fail without sending an event.
            t=await self.client.post('https://oauth2.googleapis.com/token',data={
                'client_id':s['GOOGLE_CLIENT_ID'],'client_secret':s['GOOGLE_CLIENT_SECRET'],
                'refresh_token':s['GOOGLE_REFRESH_TOKEN'],'grant_type':'refresh_token'})
            t.raise_for_status();token=t.json()['access_token']
            headers={'Authorization':'Bearer '+token}
            base='https://www.googleapis.com/calendar/v3/calendars/'+quote(s['GOOGLE_CALENDAR_ID'],safe='')+'/events'
            url=base+'/'+quote(event['id'],safe='')
            old=await self.client.get(url,headers=headers)
            if old.status_code==200:
                current=old.json()
                if current.get('extendedProperties',{}).get('private',{}).get('bodega_operation_id')==event['extendedProperties']['private']['bodega_operation_id']:
                    return {'event_id':event['id'],'already_applied':True}
                if not current.get('extendedProperties',{}).get('private',{}).get('bodega_operation_id'):
                    raise DeliveryError('CALENDAR_EVENT_OWNERSHIP_CONFLICT')
                if current.get('etag'):headers['If-Match']=current['etag']
                method='PUT';target=url
            elif old.status_code==404:method='POST';target=base
            else:raise DeliveryError('CALENDAR_READ_REJECTED')
        except DeliveryError:raise
        except (httpx.HTTPError,ValueError,KeyError,TypeError,AttributeError):raise DeliveryError('CALENDAR_AUTH_OR_READ_FAILED')
        try:
            result=await self.client.request(method,target,json=event,headers=headers,params={'sendUpdates':'none'})
            if not result.is_success:raise DeliveryError('CALENDAR_WRITE_REJECTED',uncertain=result.status_code>=500)
            data=result.json()
            return {'event_id':data['id']}
        except DeliveryError:raise
        except (httpx.HTTPError,ValueError,KeyError,TypeError,AttributeError):raise DeliveryError('CALENDAR_DELIVERY_UNKNOWN',True)
    async def telegram(self,payload):
        self.enabled();s=self.s
        token=s.get('TELEGRAM_BOT_TOKEN');chat=s.get('TELEGRAM_CHAT_ID')
        if not token or not chat:raise DeliveryError('TELEGRAM_NOT_CONFIGURED')
        if payload['chat_id']!=chat:raise DeliveryError('TELEGRAM_RECIPIENT_CHANGED')
        try:
            r=await self.client.post('https://api.telegram.org/bot'+token+'/sendMessage',json={
                'chat_id':chat,'text':payload['text'],'disable_web_page_preview':True,'allow_paid_broadcast':False})
            if not r.is_success:raise DeliveryError('TELEGRAM_REJECTED',uncertain=r.status_code>=500)
            d=r.json()
            if d.get('ok') is not True:raise DeliveryError('TELEGRAM_REJECTED')
            return {'message_id':d['result']['message_id']}
        except DeliveryError:raise
        except (httpx.HTTPError,ValueError,KeyError,TypeError,AttributeError):raise DeliveryError('TELEGRAM_DELIVERY_UNKNOWN',True)

async def deliver_effects(domain,actor,oid,adapter):
    endpoint='/v1/logistics/'+oid+'/effects'
    rows=(await domain(endpoint,{'action':'list'},actor))['data']
    for kind in ('calendar','telegram'):
        row=next((r for r in rows if r['kind']==kind),None)
        if not row or row['status']=='sent':continue
        if row['status'] in ('unknown','in_flight'):break  # never guess if a message was delivered
        await domain(endpoint,{'action':'claim','kind':kind},actor)
        try:
            result=await getattr(adapter,kind)(row['payload']);status='sent'
        except DeliveryError as e:
            status='unknown' if e.uncertain else 'failed';result={'code':e.code}
        await domain(endpoint,{'action':'result','kind':kind,'status':status,'result':result},actor)
        rows=(await domain(endpoint,{'action':'list'},actor))['data']
        if status!='sent':break
    return [{k:r[k] for k in ('kind','status','result_json','updated_at')} for r in rows]
