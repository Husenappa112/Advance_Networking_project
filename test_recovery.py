import urllib.request
from pathlib import Path

token = Path("recovery.token").read_text(encoding="utf-8").strip()
request = urllib.request.Request(
    "http://10.0.0.2:8090/recover",
    data=b"",
    headers={"X-Recovery-Token": token},
    method="POST",
)

with urllib.request.urlopen(request, timeout=5) as response:
    print("HTTP status:", response.status)
    print(response.read().decode().strip())
