import json
import ssl
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

SA = "/var/run/secrets/kubernetes.io/serviceaccount"
API = "https://kubernetes.default.svc/api/v1/namespaces/homelab"
POD = "talos-recovery-0"
CONTEXT = ssl.create_default_context(cafile=f"{SA}/ca.crt")


def get(path):
    with open(f"{SA}/token") as token:
        request = urllib.request.Request(API + path, headers={"Authorization": "Bearer " + token.read()})
    try:
        with urllib.request.urlopen(request, context=CONTEXT, timeout=10) as response:
            return response.read().decode()
    except urllib.error.HTTPError as error:
        return f"HTTP {error.code}: {error.read().decode()[:500]}"


def report():
    lines = []
    pod = get(f"/pods/{POD}")
    try:
        status = json.loads(pod)["status"]
        lines.append(f"phase: {status.get('phase')}")
        for kind in ("initContainerStatuses", "containerStatuses"):
            for container in status.get(kind, []):
                lines.append(f"{container['name']}: {json.dumps(container.get('state'))}")
    except (ValueError, KeyError):
        lines.append("pod: " + pod)
    events = get(f"/events?fieldSelector=involvedObject.name={POD}")
    try:
        for event in json.loads(events)["items"][-15:]:
            lines.append(f"event {event.get('reason')}: {event.get('message')}")
    except (ValueError, KeyError):
        lines.append("events: " + events)
    for container in ("fetch", "encrypt"):
        lines.append(f"--- {container} log ---")
        lines.append(get(f"/pods/{POD}/log?container={container}&tailLines=40"))
    return "\n".join(lines) + "\n"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = report().encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)


HTTPServer(("", 8080), Handler).serve_forever()
