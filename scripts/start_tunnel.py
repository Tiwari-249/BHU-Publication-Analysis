import subprocess
import time
import sys
import re

print("Starting localtunnel process...")
proc = subprocess.Popen(
    ["cmd.exe", "/c", "npx", "-y", "localtunnel", "--port", "5000"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)

url = None
start_time = time.time()
while time.time() - start_time < 30:
    line = proc.stdout.readline()
    if line:
        print("Output:", line.strip())
        if "your url is:" in line.lower() or "https://" in line:
            url = line.strip()
            with open("tunnel_url.txt", "w") as f:
                f.write(url)
            break
    time.sleep(0.5)

print("Final URL:", url)
# Keep process running
while True:
    time.sleep(60)
