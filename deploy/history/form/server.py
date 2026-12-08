# Contact form receiver for the LTSGO site: POST /api/contact  {name, email, message, lang, website}
# Every accepted message is appended to DATA_DIR/messages.jsonl; if RESEND_API_KEY, MAIL_FROM and MAIL_TO are set,
# it is also e-mailed through Resend (Reply-To = the visitor). Standard library only. No secrets in this file.
import json, os, re, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DATA = os.environ.get("DATA_DIR", "/data")
KEY, FROM, TO = (os.environ.get(k, "").strip() for k in ("RESEND_API_KEY", "MAIL_FROM", "MAIL_TO"))
LIMIT, WINDOW = 5, 3600  # messages per address per hour
hits = {}
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,}$")


def mail(m):
    body = f"{m['message']}\n\n{m['name']}\n{m['email']}\n(язык страницы: {m['lang']})"
    req = urllib.request.Request("https://api.resend.com/emails", method="POST",
        data=json.dumps({"from": FROM, "to": [TO], "reply_to": m["email"],
                         "subject": f"LTSGO: сообщение с сайта — {m['name']}", "text": body}).encode(),
        headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "ltsgo-form/0.1"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return 200 <= r.status < 300


class H(BaseHTTPRequestHandler):
    def reply(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self.reply(200 if self.path == "/api/health" else 404, {"ok": self.path == "/api/health"})

    def do_POST(self):
        if self.path != "/api/contact":
            return self.reply(404, {"ok": False})
        n = int(self.headers.get("Content-Length") or 0)
        if not 0 < n <= 16000:
            return self.reply(413, {"ok": False, "error": "size"})
        try:
            d = json.loads(self.rfile.read(n))
            m = {k: str(d.get(k) or "").strip() for k in ("name", "email", "message", "lang", "website")}
        except Exception:
            return self.reply(400, {"ok": False, "error": "json"})
        if m["website"]:  # honeypot: pretend it worked
            return self.reply(200, {"ok": True})
        if not (0 < len(m["name"]) <= 120 and EMAIL.match(m["email"]) and 0 < len(m["message"]) <= 4000):
            return self.reply(400, {"ok": False, "error": "fields"})
        ip = (self.headers.get("CF-Connecting-IP") or self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[0].strip()
        now = time.time()
        hits[ip] = [t for t in hits.get(ip, []) if now - t < WINDOW]
        if len(hits[ip]) >= LIMIT:
            return self.reply(429, {"ok": False, "error": "rate"})
        hits[ip].append(now)
        rec = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "name": m["name"], "email": m["email"],
               "message": m["message"], "lang": m["lang"][:5], "mailed": False}
        if KEY and FROM and TO:
            try:
                rec["mailed"] = mail(rec)
            except Exception as e:
                rec["mail_error"] = type(e).__name__
        os.makedirs(DATA, exist_ok=True)
        with open(os.path.join(DATA, "messages.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self.reply(200, {"ok": True})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), H).serve_forever()
