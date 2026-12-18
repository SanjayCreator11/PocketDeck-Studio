import controls
import ctypes
import hmac
import ipaddress
import json
import os
from pathlib import Path
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
PORT = 8765
CODE = str(secrets.randbelow(900000) + 100000)
LOCK = threading.Lock()
attempts = {}
actions = {
    "play": [179], "back": [177], "next": [176], "mute": [173],
    "quieter": [174], "louder": [175], "present": [116], "end": [27],
    "prevSlide": [37], "nextSlide": [39], "black": [66],
    "desktop": [91, 68], "tasks": [91, 9], "explorer": [91, 69],
    "search": [91, 83], "snapLeft": [91, 37], "snapRight": [91, 39],
}

def press(keys):
    keyboard = ctypes.windll.user32.keybd_event
    for key in keys:
        keyboard(key, 0, 1 if key >= 91 and key != 116 else 0, 0)
    for key in reversed(keys):
        keyboard(key, 0, 2 | (1 if key >= 91 and key != 116 else 0), 0)

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data=b'', typ='application/json'):
        self.send_response(status)
        self.send_header('Content-Type', typ)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.headers.get('Origin') != 'http://' + self.headers.get('Host', ''):
            return self.reply(403)
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 512:
                return self.reply(400)
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                return self.reply(400)
        except ValueError:
            return self.reply(400)
        with LOCK:
            if self.path == '/pair':
                peer = self.client_address[0]
                recent = [t for t in attempts.get(peer, []) if time.monotonic()-t < 60]
                if len(recent) >= 5:
                    return self.reply(429)
                if data.get('code') != CODE:
                    attempts[peer] = recent + [time.monotonic()]
                    return self.reply(403)
                return self.reply(200, json.dumps({'token': TOKEN}).encode())
            if not hmac.compare_digest(self.headers.get('Authorization','').encode(), ('Bearer '+TOKEN).encode()):
                return self.reply(401)
            if self.path == '/ping':
                return self.reply(200, json.dumps({'mail': controls.MAIL, 'mac': controls.MAC}).encode())
            action = data.get('action')
            if self.path != '/key' or not isinstance(action, str) or action not in (set(actions) | {"chrome","edge","newTab","mail0","mail1","powerpoint"}):
                return self.reply(400)
            try:
                controls.dispatch(action, actions, press)
            except (OSError, controls.subprocess.SubprocessError, ValueError) as exc:
                message = str(exc) if isinstance(exc, ValueError) else "Could not run shortcut. Check the app and laptop permissions."
                return self.reply(409, json.dumps({"message":message}).encode())
            self.reply(200)

def announce():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind(('', PORT))
            identity = json.dumps({"service":"PocketDeck/1","name":socket.gethostname()}).encode()
            while True:
                packet, peer = sock.recvfrom(256)
                if packet == b'PocketDeck discover/1':
                    sock.sendto(identity, peer)
    except OSError as exc:
        print("Discovery unavailable. Use the laptop address in the app.", exc)

if __name__ == '__main__':
    if os.name != 'nt' and not controls.MAC:
        raise SystemExit('Start Pocket Deck on macOS or Windows.')
    state = (Path.home() / 'Library/Application Support' if controls.MAC else Path(os.environ['LOCALAPPDATA'])) / 'PocketDeck'
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    secret = state / 'pairing.key'
    if not secret.exists():
        secret.write_text(secrets.token_urlsafe(32))
    TOKEN = secret.read_text().strip()
    if len(TOKEN) < 32:
        raise SystemExit('Remove the damaged pairing.key file and restart.')
    try:
        candidates = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
    except socket.gaierror:
        candidates = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("192.0.2.1", 9))
            candidates.append((None,None,None,None,probe.getsockname()))
    except OSError:
        pass
    addresses = sorted({item[4][0] for item in candidates if ipaddress.ip_address(item[4][0]).is_private and not ipaddress.ip_address(item[4][0]).is_loopback})
    server = ThreadingHTTPServer(('0.0.0.0', PORT), Handler)
    threading.Thread(target=announce, daemon=True).start()
    print('Open Pocket Deck Studio on your phone and select this laptop:', socket.gethostname())
    for ip in addresses:
        print(f'   Manual address: {ip}')
    print('Pairing code:', CODE, '\nKeep this window open. Press Ctrl+C to stop.')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
