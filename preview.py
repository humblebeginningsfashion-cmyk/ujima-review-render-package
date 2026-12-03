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

class Preview(BaseHTTPRequestHandler):
    def reply(self, status, body=b'', mime='text/plain', headers=None):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Cache-Control', 'private, no-store')
        self.send_header('X-Robots-Tag', 'noindex, nofollow')
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        expected = 'Basic '+base64.b64encode(('ujima:'+os.environ['PREVIEW_PASSWORD']).encode()).decode()
        if hmac.compare_digest(self.headers.get('Authorization',''),expected):
            return True
        self.reply(401, headers={'WWW-Authenticate':'Basic realm="Ujima founder preview"'})
        return False

    def do_GET(self):
        if self.path == '/health':
            return self.reply(200)
        if self.path not in ['/', '/guide/status']:
            return self.reply(404)
        if not self.authorized():
            return
        if self.path == '/guide/status':
            return self.reply(200,json.dumps({'enabled':bool(os.getenv('OPENAI_API_KEY'))}).encode(),'application/json')
        self.reply(200,CONTENT,'text/html; charset=utf-8')

    def do_POST(self):
        if self.path != '/guide':
            return self.reply(404)
        if not self.authorized():
            return
        if self.headers.get_content_type() != 'application/json':
            return self.reply(415)
        origin=self.headers.get('Origin')
        if origin and origin != 'https://'+self.headers.get('Host',''):
            return self.reply(403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=3000:
                return self.reply(413)
            question=json.loads(self.rfile.read(size))['q']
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
