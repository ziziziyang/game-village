#!/usr/bin/env python3
"""带LLM API代理的HTTP服务器，解决浏览器CORS跨域问题"""
import http.server
import json
import urllib.request
import urllib.error
import os
import sys
from urllib.parse import urlparse

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 2028
DIR = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(__file__))

class ProxyHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIR, **kwargs)

    def do_POST(self):
        """处理 /api/chat 代理请求，转发到LLM API"""
        if self.path == '/api/chat':
            try:
                content_length = int(self.headers.get('Content-Length', 0))
                body = self.rfile.read(content_length)
                req_data = json.loads(body)

                api_url = req_data.get('api_url', '')
                api_key = req_data.get('api_key', '')
                api_body = req_data.get('body', {})

                if not api_url or not api_key:
                    self.send_response(400)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({'error': 'Missing api_url or api_key'}).encode())
                    return

                # 转发请求到LLM API
                headers = {
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {api_key}'
                }
                req = urllib.request.Request(
                    api_url,
                    data=json.dumps(api_body).encode(),
                    headers=headers,
                    method='POST'
                )
                
                with urllib.request.urlopen(req, timeout=30) as resp:
                    resp_data = resp.read()
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(resp_data)

            except urllib.error.HTTPError as e:
                error_body = e.read().decode('utf-8', errors='replace')
                print(f'[Proxy] API HTTP error {e.code}: {error_body[:200]}')
                self.send_response(e.code)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': f'API returned {e.code}', 'detail': error_body[:500]}).encode())
            except Exception as e:
                print(f'[Proxy] Error: {e}')
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': str(e)}).encode())
        else:
            self.send_response(404)
            self.end_headers()

    def do_OPTIONS(self):
        """处理CORS预检请求"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def end_headers(self):
        # 给所有响应加CORS头
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()

    def log_message(self, format, *args):
        msg = format % args
        if '/api/' in msg or 'POST' in msg:
            print(f'[Proxy] {msg}')
        # 静默GET请求，避免刷屏

if __name__ == '__main__':
    with http.server.HTTPServer(('0.0.0.0', PORT), ProxyHandler) as server:
        print(f'[Proxy] Server running on port {PORT}, serving {DIR}')
        print(f'[Proxy] LLM API proxy: POST /api/chat')
        server.serve_forever()
