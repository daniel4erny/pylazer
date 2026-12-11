import requests


data = {
    "ts": 1733906220.451,
    "level": "info",
    "logger": "http.log.access",
    "msg": "handled request",
    "request": {
      "remote_ip": "192.168.1.42",
      "client_ip": "192.168.1.42",
      "proto": "HTTP/2.0",
      "method": "GET",
      "host": "homelab.local",
      "uri": "/dashboard",
      "headers": {
        "User-Agent": ["Mozilla/5.0 (Windows NT 10.0; Win64; x64)"],
        "Referer": ["https://homelab.local/login"]
      }
    },
    "status": 200,
    "size": 4512,
    "bytes_read": 0,
    "duration": 0.0124
  }

for i in range(100):
    res = requests.post("http://127.0.0.1:8092/api/events", json=data)
    print(res.json())
