"""Servidor local que imita o GitHub Pages: /dir -> 301 /dir/, 404.html com status 404, /x -> x.html."""
import sys,os,http.server,socketserver,urllib.parse,mimetypes
ROOT=os.path.abspath(sys.argv[1]); PORT=int(sys.argv[2])
class H(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*a): pass
    def do_HEAD(self): self.go(False)
    def do_GET(self): self.go(True)
    def send(self,code,path,body=True,extra=()):
        data=open(path,'rb').read() if path else b''
        self.send_response(code)
        t=mimetypes.guess_type(path or 'x.html')[0] or 'application/octet-stream'
        if t.startswith('text/') or t.endswith('javascript') or t.endswith('json'): t+='; charset=utf-8'
        self.send_header('Content-Type',t); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store')
        for k,v in extra: self.send_header(k,v)
        self.end_headers()
        if body: self.wfile.write(data)
    def go(self,body):
        u=urllib.parse.urlsplit(self.path); p=urllib.parse.unquote(u.path); f=os.path.normpath(os.path.join(ROOT,p.lstrip('/')))
        if not f.startswith(ROOT): return self.send(404,os.path.join(ROOT,'404.html'),body)
        if os.path.isdir(f):
            if not p.endswith('/'):
                # GitHub Pages: /blog.html tem prioridade sobre /blog/ quando existe o arquivo
                if os.path.isfile(f+'.html'): return self.send(200,f+'.html',body)
                return self.send(301,None,body,[('Location',p+'/'+('?'+u.query if u.query else ''))])
            i=os.path.join(f,'index.html')
            if os.path.isfile(i): return self.send(200,i,body)
            return self.send(404,os.path.join(ROOT,'404.html'),body)
        if os.path.isfile(f): return self.send(200,f,body)
        if os.path.isfile(f+'.html'): return self.send(200,f+'.html',body)
        return self.send(404,os.path.join(ROOT,'404.html'),body)
class S(socketserver.ThreadingMixIn,http.server.HTTPServer): daemon_threads=True
S(('127.0.0.1',PORT),H).serve_forever()
