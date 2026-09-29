"""
Simulador web del Comedero (sin ESP8266).

Sirve la misma pagina HTML que esta dentro de codigo.ino y responde las rutas
/status.json, /calc, /save y /feed con la misma logica de calculo del firmware.
El servo y ThingSpeak se simulan (solo se imprime en consola).

Uso:  python simulador.py      ->  abrir http://localhost:8000
"""
import json
import math
import re
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PORT = 8000
INO = Path(__file__).with_name("codigo.ino")
TZ = timezone(timedelta(hours=-3))  # UTC-3, igual que gmtOffset_sec

# ---------------- Tablas (copiadas de codigo.ino) ----------------
FT_CRIADORES, FT_PUP_SMALL = 0, 1
DT_PUP, DT_ADULT_BIG, DT_ADULT_SMALL = 0, 1, 2
ACT_MOD, ACT_INT = 0, 1
PUP_2M, PUP_3_6, PUP_6_12, PUP_DST_3, PUP_5_8, PUP_8_12 = range(6)

PUP_TAB = [  # maxKg, g2m, g3_5, g5_8, g8_12
    (3.0, 30, 35, 80, 115),
    (5.0, 55, 55, 80, 115),
    (8.0, 75, 75, 90, 125),
    (10.0, 100, 100, 110, 155),
]
CRI_W = [5, 10, 20, 30, 40, 50]
CRI_AD_MOD = [170, 230, 320, 400, 500, 560]
CRI_AD_INT = [220, 280, 370, 450, 550, 600]
CRI_P_2M = [85, 150, 250, 340, 400, 450]
CRI_P_3_6 = [120, 200, 320, 400, 500, 550]
CRI_P_6_12 = [180, 260, 360, 450, 550, 600]

RATES = {90: 40.0, 100: 60.0, 180: 120.0}  # g/seg por angulo

settings = dict(ft=FT_CRIADORES, dt=DT_ADULT_BIG, act=ACT_MOD, pa=PUP_3_6, w=50,
                f1h=8, f1m=0, f2h=12, f2m=0, f3h=18, f3m=0, f4h=21, f4m=30)


def roundf(x):
    """roundf de C: redondea .5 alejandose del cero (Python usa redondeo bancario)."""
    return int(math.floor(abs(x) + 0.5)) * (1 if x >= 0 else -1)


def interp_cri(X, Y, kg):
    if kg <= X[0]:
        return Y[0]
    if kg >= X[-1]:
        return Y[-1]
    for i in range(len(X) - 1):
        if X[i] <= kg <= X[i + 1]:
            t = (kg - X[i]) / (X[i + 1] - X[i])
            return roundf(Y[i] + (Y[i + 1] - Y[i]) * t)
    return Y[-1]


def portions_for(s):
    if s["ft"] == FT_CRIADORES and s["dt"] != DT_PUP:
        return 1 if s["dt"] == DT_ADULT_BIG else 2
    return 4


def compute_plan(s):
    kg = s["w"] / 10.0
    if s["ft"] == FT_CRIADORES:
        if s["dt"] == DT_PUP:
            row = {PUP_2M: CRI_P_2M, PUP_6_12: CRI_P_6_12}.get(s["pa"], CRI_P_3_6)
            g_day = interp_cri(CRI_W, row, min(max(kg, CRI_W[0]), CRI_W[-1]))
        else:
            row = CRI_AD_INT if s["act"] == ACT_INT else CRI_AD_MOD
            if kg <= 50.0:
                g_day = interp_cri(CRI_W, row, max(kg, CRI_W[0]))
            else:
                g_day = row[-1] + roundf((kg - 50.0) / 5.0 * 50.0)
    else:
        r = next((r for r in PUP_TAB if kg <= r[0]), PUP_TAB[-1])
        col = {PUP_DST_3: 1, PUP_3_6: 2, PUP_5_8: 3, PUP_8_12: 4}.get(s["pa"], 4)
        g_day = r[col]

    n = portions_for(s)
    g_portion = max(1, roundf(g_day / n))

    # pickAngleForTarget(gPortion, 3.0)
    best_err, ang = 1e9, 90
    for a, rate in RATES.items():
        t = min(max(g_portion / rate, 0.3), 3.0)
        err = abs(rate * t - g_portion)
        if err < best_err:
            best_err, ang = err, a
    deci = min(max(roundf(g_portion / RATES[ang] * 10.0), 1), 200)
    return dict(gd=g_day, gp=g_portion, ang=ang, deci=deci)


def html_page():
    src = INO.read_text(encoding="utf-8")
    m = re.search(r'R"HTML\((.*?)\)HTML"', src, re.S)
    if not m:
        raise RuntimeError("No encontre el bloque R\"HTML(...)HTML\" en codigo.ino")
    return m.group(1)


def apply_args(s, q, keys):
    for k in keys:
        if k in q and q[k][0] != "":
            try:
                s[k] = roundf(float(q[k][0]) * 10) if k == "w" else int(float(q[k][0]))
            except ValueError:
                pass


class Handler(BaseHTTPRequestHandler):
    def send(self, code, ctype, body):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        q = parse_qs(url.query)
        if url.path == "/":
            self.send(200, "text/html; charset=utf-8", html_page())
        elif url.path == "/status.json":
            now = datetime.now(TZ).strftime("%H:%M:%S")
            self.send(200, "application/json", json.dumps({"now": now, **settings}))
        elif url.path == "/calc":
            tmp = dict(settings)
            apply_args(tmp, q, ["ft", "dt", "act", "pa", "w"])
            self.send(200, "application/json", json.dumps(compute_plan(tmp)))
        elif url.path == "/feed":
            c = compute_plan(settings)
            ang = int(q.get("ang", [c["ang"]])[0])
            deci = int(q.get("deci", [c["deci"]])[0])
            print(f"[SERVO] Dar ahora: {ang} deg durante {deci / 10:.1f} s (~{c['gp']} g)", flush=True)
            self.send(200, "text/plain", "FED")
        else:
            self.send(404, "text/plain", "Not found")

    def do_POST(self):
        if urlparse(self.path).path != "/save":
            return self.send(404, "text/plain", "Not found")
        length = int(self.headers.get("Content-Length", 0))
        q = parse_qs(self.rfile.read(length).decode("utf-8"))
        apply_args(settings, q, list(settings.keys()))
        print(f"[SAVE] {settings} -> {compute_plan(settings)}", flush=True)
        self.send(200, "text/plain", "OK")

    def log_message(self, fmt, *args):
        pass  # silenciar el log de cada request


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Simulador del comedero en http://localhost:{PORT}  (Ctrl+C para salir)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
