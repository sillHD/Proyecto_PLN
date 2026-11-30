"""Generate local secrets without printing them. Does not overwrite .env."""
from pathlib import Path
import json
import secrets
if __name__=='__main__':
    dest=Path('.env')
    if dest.exists():raise SystemExit('.env ya existe; no se sobrescribe')
    actors={secrets.token_urlsafe(32):dict(actor_id='calidad-demo',role='quality'),
            secrets.token_urlsafe(32):dict(actor_id='logistica-demo',role='logistics'),
            secrets.token_urlsafe(32):dict(actor_id='consulta-demo',role='viewer')}
    text=Path('.env.example').read_text()
    for key in ['SERVICE_AUTH_TOKEN','GATEWAY_AUTH_TOKEN','N8N_ENCRYPTION_KEY']:
        text=text.replace(key+'=CHANGE_ME',key+'='+secrets.token_hex(32))
    text=text.replace('ACTOR_TOKENS_JSON=CHANGE_ME',"ACTOR_TOKENS_JSON='"+json.dumps(actors,separators=(',',':'))+"'")
    with dest.open('x') as f:f.write(text)
    dest.chmod(0o600)
    print('.env creado con credenciales locales; no se imprimieron secretos. AI pagada deshabilitada.')
