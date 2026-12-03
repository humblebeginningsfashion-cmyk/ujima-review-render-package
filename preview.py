import base64,hmac,os
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import subprocess
CONTENT=subprocess.check_output(["openssl","enc","-d","-aes-256-cbc","-pbkdf2","-iter","200000","-in","preview.enc","-pass","env:PREVIEW_PASSWORD"])
class Preview(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path=='/health':
   self.send_response(200);self.end_headers();return
  if self.path!='/':
   self.send_error(404);return
  expected='Basic '+base64.b64encode(('ujima:'+os.environ['PREVIEW_PASSWORD']).encode()).decode()
  if not hmac.compare_digest(self.headers.get('Authorization',''),expected):
   self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Ujima founder preview"');self.end_headers();return
  data=CONTENT
  self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','private, no-store');self.send_header('X-Robots-Tag','noindex, nofollow');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT',10000))),Preview).serve_forever()
