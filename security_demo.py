from http.server import BaseHTTPRequestHandler, HTTPServer
from collections import defaultdict
import subprocess
import time

requests = defaultdict(list)
blocked_ips = set()

# Keep your n8n generator trusted
TRUSTED_IPS = {"172.17.0.2"}

class SecurityServer(BaseHTTPRequestHandler):

    def do_GET(self):
        ip = self.client_address[0]
        now = time.time()

        requests[ip] = [t for t in requests[ip] if now - t < 10]
        requests[ip].append(now)

        count = len(requests[ip])

        print(f"[REQUEST] {ip} -> {self.path} | Requests in 10 sec: {count}")

        if count > 10 and ip not in TRUSTED_IPS and ip not in blocked_ips:
            print(f"[THREAT] Suspicious traffic detected from {ip}")
            print(f"[ACTION] Blocking {ip} using UFW")

            result = subprocess.run(
                ["sudo", "ufw", "insert", "1", "deny",
                 "from", ip, "to", "any", "port", "8080", "proto", "tcp"],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                blocked_ips.add(ip)
                print(f"[BLOCKED] {ip}")
            else:
                print(f"[ERROR] Could not block {ip}: {result.stderr}")

        elif count > 10 and ip in TRUSTED_IPS:
            print(f"[INFO] Trusted n8n generator - not blocking")

        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Security server running")

server = HTTPServer(("0.0.0.0", 8080), SecurityServer)

print("Security server started on port 8080")
print("Threat threshold: more than 10 requests in 10 seconds")

server.serve_forever()
