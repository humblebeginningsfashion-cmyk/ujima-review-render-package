import base64
import hmac
import json
import os
import subprocess
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CONTENT = subprocess.check_output([
    'openssl', 'enc', '-d', '-aes-256-cbc', '-pbkdf2', '-iter', '200000',
    '-in', 'preview.enc', '-pass', 'env:PREVIEW_PASSWORD'
])
INTENTS = 'therapy assessment family resources coverage booking crisis planned partner start unknown'.split()

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import secrets, sqlite3, hashlib
TZ=ZoneInfo('America/New_York')
def slots():
    now=datetime.now(TZ)
    return [d.strftime('%Y-%m-%dT%H:%M') for i in range(1,15) for hour in (10,14,16) for d in [(now+timedelta(days=i)).replace(hour=hour,minute=0)] if d.weekday()<5]
from family_bookings import booking_db, identity, family_cookie, owner_key
import io, sys, tempfile, zipfile
lab_folder=tempfile.TemporaryDirectory()
lab_bytes=subprocess.check_output(['openssl','enc','-d','-aes-256-cbc','-pbkdf2','-iter','200000','-in','lab.enc','-pass','env:PREVIEW_PASSWORD'])
with zipfile.ZipFile(io.BytesIO(lab_bytes)) as bundle:bundle.extractall(lab_folder.name)
sys.path.insert(0,lab_folder.name)
from workspace_nav import workspace_nav
from reviewer import Review, lock, calls
import care_workflows as care
import time
class Preview(Review):
    def reply(self, status, body=b'', mime='text/plain', headers=None):
        if self.path.partition("?")[0]=="/" and mime.startswith("text/html") and status==200:
            base="https://ujima-sc-founder-preview.onrender.com"
            card=(f'<meta property="og:type" content="website"><meta property="og:title" content="Ujima Healthcare · South Carolina"><meta property="og:description" content="Explore family care, the worker workspace, and the admin demo."><meta property="og:url" content="{base}/"><meta property="og:image" content="{base}/ujima-demo-cover.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="Ujima Healthcare team workspace demo"><meta name="twitter:card" content="summary_large_image">')
            body=body.replace(b'<title>',card.encode()+b'<title>',1).replace(b'<body>',b'<body>'+workspace_nav('Family').encode(),1)
        if mime.startswith('text/html') and status == 200 and (self.path.partition('?')[0] in ('/', '/demo/')):
            from pathlib import Path
            assets = Path(__file__).resolve().parent
            additions = b'<style>'+ (assets/'experience.css').read_bytes()+b'</style><script>'+ (assets/'experience.js').read_bytes()+b'</script>'
            body = body.replace(b'</body>', additions+b'</body>') if b'</body>' in body else body+additions
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Cache-Control', 'private, no-store')
        self.send_header('X-Robots-Tag', 'noindex, nofollow')
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.partition("?")[0]=="/ujima-demo-cover.jpg":
            from pathlib import Path
            return self.reply(200,Path("ujima-demo-cover.jpg").read_bytes(),"image/jpeg")
        if self.path.partition("?")[0]=="/demo":return self.reply(302,headers={"Location":"/"})
        if self.path.startswith("/demo/"):return self.review("GET")
        self.path = self.path.partition("?")[0]
        if self.path == '/health':
            return self.reply(200)
        if self.path=='/calendar/feed':
            if not hmac.compare_digest(hashlib.sha256(self.headers.get('X-Sync-Key','').encode()).hexdigest(),'6245dcd7072b163595e8f44b1c9586db5016f3527a8be1d3da2567a4054a2b25'):
                return self.reply(403)
            with booking_db() as c: items=c.execute('select ref,slot from slots order by slot').fetchall()
            return self.reply(200,json.dumps(items).encode(),'application/json')
        if self.path not in ['/', '/guide/status','/calendar/slots']:
            return self.reply(404)
        if self.path=='/calendar/slots':
            with booking_db() as c: used={r[0] for r in c.execute('select slot from slots')}
            return self.reply(200,json.dumps([v for v in slots() if v not in used]).encode(),'application/json')
        if self.path == '/guide/status':
            return self.reply(200,json.dumps({'enabled':bool(os.getenv('OPENAI_API_KEY'))}).encode(),'application/json')
        self.reply(200,CONTENT,'text/html; charset=utf-8',{} if identity(self.headers) else {'Set-Cookie':family_cookie(secrets.token_hex(32))})

    def do_POST(self):
        if self.path.partition("?")[0]=="/demo" or self.path.startswith("/demo/"):return self.review("POST")
        if self.path=='/family/transcribe':
            origin=self.headers.get('Origin')
            if origin and origin!='https://'+self.headers.get('Host',''):return self.reply(403)
            try:size=int(self.headers.get('Content-Length','0'))
            except ValueError:return self.reply(400)
            mime=self.headers.get_content_type()
            if mime not in ('audio/webm','audio/mp4','audio/wav','video/webm'):return self.reply(415)
            if not 0<size<=2000000:return self.reply(413)
            with lock:
                now=time.monotonic()
                calls[:]=[v for v in calls if now-v<3600]
                if len(calls)>=24:return self.reply(429)
                calls.append(now)
            try:text=care.transcript(self.rfile.read(size),mime)
            except (OSError,KeyError,ValueError):return self.reply(503)
            return self.reply(200,json.dumps({'text':text}).encode(),'application/json')
        if self.path not in ['/guide','/calendar/book']:
            return self.reply(404)
        if self.headers.get_content_type() != 'application/json':
            return self.reply(415)
        origin=self.headers.get('Origin')
        if origin and origin != 'https://'+self.headers.get('Host',''):
            return self.reply(403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=3000:
                return self.reply(413)
            input_data=json.loads(self.rfile.read(size))
            if self.path=='/calendar/book':
                slot=input_data.get('slot')
                if slot not in slots() or set(input_data)!={'slot'}:return self.reply(400)
                ref='DEMO-'+secrets.token_hex(4).upper()
                try:
                    token=identity(self.headers) or secrets.token_hex(32)
                    with booking_db() as c:
                        c.execute('insert into slots values(?,?)',(slot,ref))
                        c.execute('insert into booking_owners(ref,owner) values(?,?)',(ref,owner_key(token)))
                except sqlite3.IntegrityError:return self.reply(409)
                return self.reply(201,json.dumps({'ref':ref,'slot':slot}).encode(),'application/json',{'Set-Cookie':family_cookie(token)})
            question=input_data['q']
            if not isinstance(question,str) or not 1<=len(question.strip())<=500:
                return self.reply(400)
        except (ValueError,KeyError,TypeError):
            return self.reply(400)
        key=os.getenv('OPENAI_API_KEY')
        if not key:
            return self.reply(503)
        payload={'model':'gpt-4.1-mini','store':False,'max_output_tokens':30,'instructions':'Classify this general service navigation question. Reply only with one label: '+', '.join(INTENTS)+'. Use partner for community organization partnerships, crisis for danger, unknown for medical advice. Never answer the question itself.','input':question}
        req=urllib.request.Request('https://api.openai.com/v1/responses',json.dumps(payload).encode(),{'Authorization':'Bearer '+key,'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req,timeout=10) as result:
                data=json.load(result)
            label=next((c['text'].strip() for item in data.get('output',[]) for c in item.get('content',[]) if c.get('type')=='output_text'),'unknown')
        except (OSError,ValueError,KeyError):
            return self.reply(503)
        self.reply(200,json.dumps({'intent':label if label in INTENTS else 'unknown'}).encode(),'application/json')

ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT',10000))),Preview).serve_forever()
