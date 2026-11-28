import subprocess
import time
import sys
import re
import os

TUNNEL_FILE = 'tunnel_url.txt'

def run_tunnel():
    print("Starting Cloudflare Quick Tunnel on http://127.0.0.1:5000...", flush=True)
    cmd = [
        os.path.abspath("cloudflared.exe"),
        "tunnel",
        "--url", "http://127.0.0.1:5000"
    ]
    
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    
    url = None
    for line in iter(proc.stdout.readline, ''):
        line_clean = line.strip()
        print(line_clean, flush=True)
        
        match = re.search(r'https://[a-zA-Z0-9.-]+\.trycloudflare\.com', line_clean)
        if match:
            url = match.group(0)
            print(f"=== CLOUDFLARE TUNNEL LIVE: {url} ===", flush=True)
            with open(TUNNEL_FILE, 'w') as f:
                f.write(url)

if __name__ == '__main__':
    while True:
        try:
            run_tunnel()
        except Exception as e:
            print("Tunnel error:", e, flush=True)
        time.sleep(5)
