import subprocess
import time
import sys
import re
import os

TUNNEL_FILE = 'tunnel_url.txt'

def run_tunnel():
    print("Starting localhost.run SSH tunnel...", flush=True)
    cmd = [
        "ssh",
        "-R", "80:127.0.0.1:5000",
        "-o", "StrictHostKeyChecking=no",
        "-o", "ServerAliveInterval=30",
        "-o", "ServerAliveCountMax=3",
        "nokey@localhost.run"
    ]
    
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    
    url = None
    while True:
        line = proc.stdout.readline()
        if not line:
            break
        line_clean = line.strip()
        print(line_clean, flush=True)
        
        match = re.search(r'https://[a-zA-Z0-9.-]+\.lhr\.(?:life|run|pro)', line_clean)
        if match:
            url = match.group(0)
            print(f"=== TUNNEL READY: {url} ===", flush=True)
            with open(TUNNEL_FILE, 'w') as f:
                f.write(url)

if __name__ == '__main__':
    while True:
        try:
            run_tunnel()
        except Exception as e:
            print("Tunnel error:", e, flush=True)
        time.sleep(5)
