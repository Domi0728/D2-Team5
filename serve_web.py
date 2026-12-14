#!/usr/bin/env python3
"""Local web frontend and fixed-upstream API proxy."""
import argparse
import http.client
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
class Handler(SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def end_headers(self):
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'same-origin')
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()
    def do_GET(self):
        if self.path.startswith('/api/') or self.path.split('?')[0] == '/health':
            return self.proxy()
        super().do_GET()
    def do_POST(self): self.proxy()
    def do_PATCH(self): self.proxy()
    def do_DELETE(self): self.proxy()
    def proxy(self):
        if not (self.path.startswith('/api/') or self.path == '/health'):
            self.send_error(404); return
        try: length = int(self.headers.get('Content-Length', '0'))
        except ValueError: self.send_error(400); return
        if length < 0 or length > 32768 or self.headers.get('Transfer-Encoding'):
            self.send_error(413); self.close_connection=True; return
        origin = self.headers.get('Origin')
        if origin and (urlsplit(origin).scheme not in ('http', 'https') or urlsplit(origin).netloc != self.headers.get('Host')):
            self.send_error(403); self.close_connection = True; return
        body = self.rfile.read(length) if length else None
        headers = {k: self.headers[k] for k in ('Content-Type', 'Authorization', 'Idempotency-Key') if k in self.headers}
        connection = http.client.HTTPConnection(self.server.backend_host, self.server.backend_port, timeout=20)
        try:
            connection.request(self.command, self.path, body=body, headers=headers)
            response = connection.getresponse(); payload = response.read()
            self.send_response(response.status)
            self.send_header('Content-Type', response.getheader('Content-Type', 'application/json'))
            self.send_header('Content-Length', str(len(payload))); self.end_headers(); self.wfile.write(payload)
        except (OSError, http.client.HTTPException):
            payload = b'{"error":{"code":"UPSTREAM_UNAVAILABLE","message":"C backend unavailable. Start the backend and retry."}}'
            self.send_response(502); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
        finally: connection.close()
    def log_message(self, format, *args):
        pass

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=int(os.environ.get('PORT','5173')))
    parser.add_argument('--bind', '--host', dest='bind', default='127.0.0.1')
    parser.add_argument('--strictPort', action='store_true')
    parser.add_argument('--backend-host',default='127.0.0.1')
    parser.add_argument('--backend-port',type=int,default=8080)
    args=parser.parse_args()
    Handler.extensions_map={**Handler.extensions_map,'.mjs':'text/javascript'}
    server=ThreadingHTTPServer((args.bind,args.port),partial(Handler,directory=str(ROOT/'web')))
    server.backend_host=args.backend_host;server.backend_port=args.backend_port
    print(f'Campus Ride: http://{args.bind}:{server.server_port}',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
if __name__=='__main__': main()
