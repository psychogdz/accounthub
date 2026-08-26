"""Local verification site used during manual QA of the packaged app.

GET /set  -> JS stores ah_probe cookie + localStorage entry, then displays them
GET /get  -> displays whatever is persisted (proves survival across restarts)
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SET_PAGE = b"""<!doctype html><html><body><script>
document.cookie = "ah_probe=cookie42; path=/; max-age=36000";
localStorage.setItem("ah_probe", "ls42");
var c = (document.cookie.match(/(?:^|; )ah_probe=([^;]+)/) || [])[1] || "none";
var ls = localStorage.getItem("ah_probe") || "none";
document.write("<h2>WROTE. Now showing:</h2><p id='out'>COOKIE=" + c + " LS=" + ls + "</p>");
</script></body></html>"""

GET_PAGE = b"""<!doctype html><html><body><script>
var c = (document.cookie.match(/(?:^|; )ah_probe=([^;]+)/) || [])[1] || "none";
var ls = localStorage.getItem("ah_probe") || "none";
document.write("<h2>Persisted state check:</h2><p id='out'>COOKIE=" + c + " LS=" + ls + "</p>");
</script></body></html>"""


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        page = SET_PAGE if self.path.startswith("/set") else GET_PAGE
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def log_message(self, fmt, *args):
        print(f"HIT {fmt % args}", flush=True)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8799), H)
    print("verify server on http://127.0.0.1:8799/", flush=True)
    server.serve_forever()
