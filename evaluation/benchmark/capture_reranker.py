#!/usr/bin/env python3
"""Capture exact local reranker exchanges while forwarding to a backend."""
import argparse
import datetime
import json
import pathlib
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

parser = argparse.ArgumentParser()
parser.add_argument('--listen-port', type=int, required=True)
parser.add_argument('--backend-url', required=True)
parser.add_argument('--output', type=pathlib.Path, required=True)
parser.add_argument('--backend-name', required=True)
parser.add_argument('--model', required=True)
args = parser.parse_args()
args.output.parent.mkdir(parents=True, exist_ok=True)

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != '/rerank':
            self.send_error(404)
            return
        payload = self.rfile.read(int(self.headers.get('Content-Length', '0')))
        record = {'timestamp_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  'backend': args.backend_name, 'model': args.model,
                  'backend_url': args.backend_url, 'request': None, 'response': None}
        try:
            record['request'] = json.loads(payload)
            request = urllib.request.Request(args.backend_url, data=payload,
                                             headers={'Content-Type': 'application/json'}, method='POST')
            with urllib.request.urlopen(request, timeout=55) as response:
                status, raw = response.status, response.read()
        except urllib.error.HTTPError as error:
            status, raw = error.code, error.read()
        except Exception as error:
            status, raw = 502, json.dumps({'error': str(error)}).encode()
        record['http_status'] = status
        try:
            record['response'] = json.loads(raw)
        except (ValueError, UnicodeDecodeError):
            record['response_text'] = raw.decode('utf-8', errors='replace')
        with args.output.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + '\n')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(raw)

HTTPServer(('127.0.0.1', args.listen_port), Handler).serve_forever()
