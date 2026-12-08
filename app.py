import os
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
import requests
from flask import Flask, request, render_template_string, Response

app = Flask(__name__)

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "").strip()
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
GITHUB_REPO = os.environ.get("GITHUB_REPO", "arumzniewiem-sketch/Klucz-ipa").strip()
GITHUB_RELEASE_TAG = os.environ.get("GITHUB_RELEASE_TAG", "V1.0").strip()
IPA_FILENAME = os.environ.get("IPA_FILENAME", "EeveeSpotify-9.2.2-ESR-7.5.1-patched.ipa").strip()
IPA_DOWNLOAD_NAME = os.environ.get("IPA_DOWNLOAD_NAME", IPA_FILENAME).strip()

RATE_LIMIT_MAX = 10
RATE_LIMIT_WINDOW_SEC = 60
_ip_attempts = defaultdict(deque)


def get_client_ip() -> str:
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.remote_addr or "unknown"


def is_rate_limited(ip: str) -> bool:
    now = time.monotonic()
    q = _ip_attempts[ip]
    while q and (now - q[0]) > RATE_LIMIT_WINDOW_SEC:
        q.popleft()
    if len(q) >= RATE_LIMIT_MAX:
        return True
    q.append(now)
    return False


HTML_PAGE = """
<!doctype html>
<html lang="pl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>EeveeSpotify · IPA Access</title>
  <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='26' fill='%23000000'/><circle cx='50' cy='50' r='34' fill='%231ed760'/></svg>">
  <style>
    * { box-sizing: border-box; }
    :root {
      --bg: #000000;
      --accent: #1ed760;
      --accent-soft: rgba(30, 215, 96, 0.15);
      --border: rgba(30, 215, 96, 0.25);
      --text: #ffffff;
      --muted: #a1a1aa;
      --mx: 50%;
      --my: 20%;
    }
    html, body {
      margin: 0;
      min-height: 100vh;
      background-color: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      overflow-x: hidden;
    }
    body {
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 22px 16px;
      background-image:
        radial-gradient(circle at 50% -10%, rgba(30, 215, 96, 0.24), transparent 55%),
        radial-gradient(circle at 85% 95%, rgba(16, 185, 129, 0.12), transparent 45%),
        linear-gradient(to bottom, #000000, #030403);
    }
    .grid-bg {
      position: fixed;
      inset: 0;
      background-image:
        linear-gradient(rgba(255, 255, 255, 0.025) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255, 255, 255, 0.025) 1px, transparent 1px);
      background-size: 32px 32px;
      mask-image: radial-gradient(circle at 50% 35%, black 25%, transparent 78%);
      pointer-events: none;
      z-index: 0;
    }
    .wrap {
      position: relative;
      z-index: 1;
      width: 100%;
      max-width: 450px;
    }
    .aura {
      position: absolute;
      inset: -3px;
      border-radius: 26px;
      background: conic-gradient(
        from 140deg,
        rgba(30, 215, 96, 0.7),
        rgba(30, 215, 96, 0.05) 35%,
        rgba(16, 185, 129, 0.55) 70%,
        rgba(30, 215, 96, 0.7)
      );
      filter: blur(16px);
      opacity: 0.65;
      pointer-events: none;
      transition: opacity 0.25s ease;
    }
    .wrap.boost .aura {
      opacity: 0.95;
    }
    .card {
      position: relative;
      background: radial-gradient(
        420px circle at var(--mx) var(--my),
        rgba(30, 215, 96, 0.16),
        rgba(7, 7, 9, 0.97) 56%
      );
      border: 1px solid var(--border);
      border-radius: 24px;
      padding: 28px 24px 24px;
      box-shadow: 0 30px 90px rgba(0, 0, 0, 0.96);
    }
    .top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 20px;
    }
    .badge {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--accent);
      background: var(--accent-soft);
      border: 1px solid rgba(30, 215, 96, 0.32);
    }
    .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--accent);
      box-shadow: 0 0 12px var(--accent);
      animation: blink 1.6s infinite ease-in-out;
    }
    @keyframes blink {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.45; transform: scale(0.85); }
    }
    .ver {
      font-size: 12px;
      color: var(--muted);
      font-weight: 700;
      letter-spacing: 0.04em;
    }
    .hero {
      display: flex;
      align-items: center;
      gap: 16px;
      margin-bottom: 18px;
    }
    .logo-box {
      width: 58px;
      height: 58px;
      flex-shrink: 0;
      border-radius: 17px;
      background: radial-gradient(circle at 30% 20%, #2af572 0%, #159943 100%);
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 12px 30px rgba(30, 215, 96, 0.35);
    }
    h1 {
      margin: 0;
      font-size: 25px;
      font-weight: 800;
      letter-spacing: -0.02em;
      line-height: 1.15;
    }
    h1 span {
      color: var(--accent);
    }
    .subtitle {
      margin: 5px 0 0;
      font-size: 13px;
      color: var(--muted);
    }
    .eq {
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      gap: 4px;
      height: 30px;
      padding: 0 2px;
      margin: 8px 0 18px;
    }
    .eq span {
      flex: 1;
      height: 28%;
      border-radius: 999px;
      background: linear-gradient(to top, #159943, #2af572);
      box-shadow: 0 0 8px rgba(30, 215, 96, 0.25);
      animation: eqIdle calc(0.75s + var(--d) * 0.06s) infinite ease-in-out alternate;
      animation-delay: calc(var(--d) * -0.08s);
      transition: filter 0.2s ease, box-shadow 0.2s ease;
    }
    .wrap.boost .eq span {
      animation-duration: calc(0.32s + var(--d) * 0.025s);
      box-shadow: 0 0 14px rgba(30, 215, 96, 0.65);
      filter: brightness(1.18);
    }
    @keyframes eqIdle {
      0% { height: 20%; opacity: 0.55; }
      100% { height: 96%; opacity: 1; }
    }
    .field-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 8px;
    }
    label {
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.05em;
      text-transform: uppercase;
      color: #d4d4d8;
    }
    .counter {
      font-size: 12px;
      font-weight: 700;
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }
    .counter.ready {
      color: var(--accent);
    }
    input {
      width: 100%;
      padding: 15px 16px;
      font-size: 18px;
      font-weight: 700;
      letter-spacing: 0.14em;
      text-align: center;
      color: #ffffff;
      background: #000000;
      border: 1px solid #27272a;
      border-radius: 14px;
      outline: none;
      transition: border-color 0.2s, box-shadow 0.2s;
    }
    input:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(30, 215, 96, 0.22);
    }
    .meter {
      width: 100%;
      height: 4px;
      background: #141417;
      border-radius: 999px;
      overflow: hidden;
      margin-top: 9px;
    }
    .meter-fill {
      height: 100%;
      width: 0%;
      background: linear-gradient(90deg, #16a34a, #2af572);
      box-shadow: 0 0 10px rgba(30, 215, 96, 0.5);
      transition: width 0.16s ease;
    }
    button {
      width: 100%;
      margin-top: 15px;
      padding: 15px 18px;
      font-size: 16px;
      font-weight: 800;
      letter-spacing: 0.02em;
      color: #031409;
      background: linear-gradient(135deg, #2af572 0%, #1ed760 55%, #16b34c 100%);
      border: none;
      border-radius: 14px;
      cursor: pointer;
      box-shadow: 0 12px 28px rgba(30, 215, 96, 0.32);
      transition: transform 0.14s ease, filter 0.2s ease, box-shadow 0.2s ease;
    }
    button:hover:not(:disabled) {
      filter: brightness(1.08);
      box-shadow: 0 16px 36px rgba(30, 215, 96, 0.46);
    }
    button:active:not(:disabled) {
      transform: scale(0.985);
    }
    button:disabled {
      opacity: 0.78;
      cursor: wait;
    }
    .error {
      margin-top: 14px;
      padding: 12px 14px;
      border-radius: 12px;
      background: rgba(239, 68, 68, 0.12);
      border: 1px solid rgba(239, 68, 68, 0.35);
      color: #fca5a5;
      font-size: 13px;
      text-align: center;
    }
    .stats {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin-top: 22px;
      padding-top: 18px;
      border-top: 1px solid #18181b;
    }
    .stat {
      background: #050507;
      border: 1px solid #18181b;
      border-radius: 12px;
      padding: 10px 8px;
      text-align: center;
    }
    .stat strong {
      display: block;
      font-size: 12px;
      color: #f4f4f5;
      margin-bottom: 2px;
    }
    .stat span {
      font-size: 11px;
      color: #71717a;
    }
  </style>
</head>
<body>
  <div class="grid-bg" aria-hidden="true"></div>
  <div class="wrap" id="wrap">
    <div class="aura" aria-hidden="true"></div>
    <div class="card" id="card">
      <div class="top">
        <div class="badge"><span class="dot"></span> Jednorazowy klucz</div>
        <div class="ver">iOS · IPA</div>
      </div>

      <div class="hero">
        <div class="logo-box" aria-hidden="true">
          <svg width="31" height="31" viewBox="0 0 24 24" fill="none">
            <path d="M4 9.5C8.8 8 15.2 8.4 20 11" stroke="#031409" stroke-width="2.5" stroke-linecap="round"/>
            <path d="M5.5 13.5C9.4 12.3 14.4 12.6 18.3 14.7" stroke="#031409" stroke-width="2.2" stroke-linecap="round"/>
            <path d="M7 17.2C10 16.3 13.7 16.6 16.6 18.1" stroke="#031409" stroke-width="2" stroke-linecap="round"/>
          </svg>
        </div>
        <div>
          <h1>Eevee<span>Spotify</span></h1>
          <p class="subtitle">Wpisz klucz, aby odblokować pobieranie IPA</p>
        </div>
      </div>

      <div class="eq" aria-hidden="true">
        <span style="--d:1"></span><span style="--d:2"></span><span style="--d:3"></span>
        <span style="--d:4"></span><span style="--d:5"></span><span style="--d:6"></span>
        <span style="--d:7"></span><span style="--d:8"></span><span style="--d:9"></span>
        <span style="--d:10"></span><span style="--d:11"></span><span style="--d:12"></span>
        <span style="--d:13"></span><span style="--d:14"></span><span style="--d:15"></span>
        <span style="--d:16"></span>
      </div>

      <form method="POST" action="/download" id="dl-form">
        <div class="field-top">
          <label for="key-input">Klucz dostępu</label>
          <span class="counter" id="counter">0 / 12</span>
        </div>
        <input id="key-input" type="text" name="key" placeholder="" required autocomplete="off" spellcheck="false">
        <div class="meter" aria-hidden="true">
          <div class="meter-fill" id="meter-fill"></div>
        </div>
        <button type="submit" id="submit-btn">Pobierz plik IPA</button>
      </form>

      {% if error %}
        <div class="error">{{ error }}</div>
      {% endif %}

      <div class="stats">
        <div class="stat">
          <strong>1x Użycie</strong>
          <span>Klucz imienny</span>
        </div>
        <div class="stat">
          <strong>IPA iOS</strong>
          <span>Pełna paczka</span>
        </div>
        <div class="stat">
          <strong>Direct</strong>
          <span>Szybki start</span>
        </div>
      </div>
    </div>
  </div>

  <script>
    (function () {
      const wrap = document.getElementById("wrap");
      const card = document.getElementById("card");
      const input = document.getElementById("key-input");
      const counter = document.getElementById("counter");
      const meterFill = document.getElementById("meter-fill");
      const form = document.getElementById("dl-form");
      const btn = document.getElementById("submit-btn");

      function updateSpot(clientX, clientY) {
        const rect = card.getBoundingClientRect();
        const x = ((clientX - rect.left) / rect.width) * 100;
        const y = ((clientY - rect.top) / rect.height) * 100;
        card.style.setProperty("--mx", x.toFixed(1) + "%");
        card.style.setProperty("--my", y.toFixed(1) + "%");
      }

      card.addEventListener("pointermove", (e) => updateSpot(e.clientX, e.clientY));
      card.addEventListener("pointerdown", (e) => updateSpot(e.clientX, e.clientY));

      function updateMeter() {
        const len = input.value.trim().length;
        const clamped = Math.min(len, 12);
        const pct = (clamped / 12) * 100;
        counter.textContent = len + " / 12";
        meterFill.style.width = pct + "%";
        counter.classList.toggle("ready", len >= 12);
        wrap.classList.toggle("boost", len > 0);
      }

      input.addEventListener("input", updateMeter);
      input.addEventListener("focus", () => wrap.classList.add("boost"));
      input.addEventListener("blur", () => {
        if (!input.value.trim()) wrap.classList.remove("boost");
      });

      form.addEventListener("submit", () => {
        wrap.classList.add("boost");
        btn.disabled = true;
        btn.textContent = "Weryfikuję klucz i przygotowuję plik...";
      });
    })();
  </script>
</body>
</html>
"""


def with_security_headers(resp: Response) -> Response:
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "no-referrer"
    return resp


def sb_headers():
    return {
        "apikey": SUPABASE_SERVICE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_KEY}",
        "Content-Type": "application/json",
    }


def get_key_row(code: str):
    if not SUPABASE_URL.startswith("https://") or not SUPABASE_SERVICE_KEY:
        return "CONFIG_ERROR"
    try:
        r = requests.get(
            f"{SUPABASE_URL}/rest/v1/keys",
            params={"code": f"eq.{code}", "select": "code,used"},
            headers=sb_headers(),
            timeout=10,
        )
        if r.status_code != 200:
            return f"SB_{r.status_code}"
        rows = r.json()
        return rows[0] if rows else None
    except requests.RequestException:
        return "CONN_ERROR"


def mark_key_used(code: str) -> bool:
    now = datetime.now(timezone.utc)
    try:
        r = requests.patch(
            f"{SUPABASE_URL}/rest/v1/keys",
            params={"code": f"eq.{code}", "used": "eq.false"},
            headers={**sb_headers(), "Prefer": "return=representation"},
            json={
                "used": True,
                "used_at": now.isoformat(),
                "status_label": now.strftime("USED · %Y-%m-%d %H:%M UTC"),
            },
            timeout=10,
        )
        if r.status_code not in (200, 204):
            return False
        return bool(r.json())
    except requests.RequestException:
        return False


def get_release_asset_api_url():
    api_url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/tags/{GITHUB_RELEASE_TAG}"
    headers = {"Accept": "application/vnd.github+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    try:
        r = requests.get(api_url, headers=headers, timeout=15)
        if r.status_code != 200:
            return None
        assets = r.json().get("assets", [])
        for asset in assets:
            if asset.get("name") == IPA_FILENAME:
                return asset.get("url")
        return None
    except requests.RequestException:
        return None


@app.route("/", methods=["GET"])
def index():
    return with_security_headers(Response(render_template_string(HTML_PAGE, error=None), mimetype="text/html"))


@app.route("/download", methods=["POST"])
def download():
    client_ip = get_client_ip()
    if is_rate_limited(client_ip):
        html = render_template_string(HTML_PAGE, error="Za dużo prób. Odczekaj chwilę i spróbuj ponownie.")
        return with_security_headers(Response(html, status=429, mimetype="text/html"))

    key = request.form.get("key", "").strip()
    if not key:
        html = render_template_string(HTML_PAGE, error="Podaj klucz.")
        return with_security_headers(Response(html, status=400, mimetype="text/html"))

    row = get_key_row(key)
    if isinstance(row, str):
        html = render_template_string(HTML_PAGE, error="Błąd połączenia z bazą. Spróbuj ponownie za chwilę.")
        return with_security_headers(Response(html, status=503, mimetype="text/html"))
    if row is None:
        html = render_template_string(HTML_PAGE, error="Nieprawidłowy klucz.")
        return with_security_headers(Response(html, status=400, mimetype="text/html"))

    if row.get("used") is True:
        html = render_template_string(HTML_PAGE, error="Ten klucz został już wykorzystany.")
        return with_security_headers(Response(html, status=403, mimetype="text/html"))

    if not mark_key_used(key):
        html = render_template_string(HTML_PAGE, error="Nie udało się zaktualizować statusu klucza.")
        return with_security_headers(Response(html, status=403, mimetype="text/html"))

    asset_url = get_release_asset_api_url()
    if not asset_url:
        html = render_template_string(HTML_PAGE, error="Nie znaleziono pliku w release na GitHubie.")
        return with_security_headers(Response(html, status=502, mimetype="text/html"))

    gh_headers = {"Accept": "application/octet-stream"}
    if GITHUB_TOKEN:
        gh_headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    try:
        gh_resp = requests.get(asset_url, headers=gh_headers, stream=True, timeout=60)
    except requests.RequestException:
        html = render_template_string(HTML_PAGE, error="Błąd połączenia przy pobieraniu pliku.")
        return with_security_headers(Response(html, status=502, mimetype="text/html"))

    if gh_resp.status_code != 200:
        html = render_template_string(HTML_PAGE, error="Nie udało się pobrać pliku źródłowego.")
        return with_security_headers(Response(html, status=502, mimetype="text/html"))

    def generate():
        for chunk in gh_resp.iter_content(chunk_size=1024 * 256):
            if chunk:
                yield chunk

    resp = Response(
        generate(),
        headers={
            "Content-Disposition": f'attachment; filename="{IPA_DOWNLOAD_NAME}"',
            "Content-Type": "application/octet-stream",
        },
    )
    return with_security_headers(resp)
