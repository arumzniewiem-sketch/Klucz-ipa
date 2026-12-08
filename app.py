import os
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

HTML_PAGE = """
<!doctype html>
<html lang="pl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>EeveeSpotify · Pobieranie IPA</title>
  <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='24' fill='%23050505'/><circle cx='50' cy='50' r='34' fill='%231ed760'/></svg>">
  <style>
    * { box-sizing: border-box; }
    :root {
      --bg: #000000;
      --card: #09090b;
      --card-border: rgba(30, 215, 96, 0.25);
      --accent: #1ed760;
      --accent-dark: #169c46;
      --text: #ffffff;
      --muted: #a1a1aa;
    }
    body {
      margin: 0;
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 20px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background-color: var(--bg);
      background-image:
        radial-gradient(circle at 50% 0%, rgba(30, 215, 96, 0.16) 0%, transparent 55%),
        radial-gradient(circle at 85% 90%, rgba(16, 185, 129, 0.08) 0%, transparent 45%);
      color: var(--text);
      overflow-x: hidden;
    }
    .wrap {
      position: relative;
      width: 100%;
      max-width: 440px;
    }
    .glow {
      position: absolute;
      inset: -2px;
      border-radius: 24px;
      background: linear-gradient(135deg, rgba(30, 215, 96, 0.45), rgba(30, 215, 96, 0.03) 45%, rgba(16, 185, 129, 0.35));
      filter: blur(14px);
      opacity: 0.65;
      z-index: 0;
      pointer-events: none;
    }
    .card {
      position: relative;
      z-index: 1;
      background: linear-gradient(180deg, #0b0b0e 0%, #050507 100%);
      border: 1px solid var(--card-border);
      border-radius: 22px;
      padding: 32px 26px 26px;
      box-shadow: 0 25px 70px rgba(0, 0, 0, 0.95);
    }
    .top-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 22px;
    }
    .pill {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--accent);
      background: rgba(30, 215, 96, 0.1);
      border: 1px solid rgba(30, 215, 96, 0.28);
      padding: 6px 12px;
      border-radius: 999px;
    }
    .dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--accent);
      box-shadow: 0 0 10px var(--accent);
      animation: pulse 1.8s infinite ease-in-out;
    }
    @keyframes pulse {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.45; transform: scale(0.85); }
    }
    .ver {
      font-size: 12px;
      color: var(--muted);
      font-weight: 600;
    }
    .hero {
      display: flex;
      align-items: center;
      gap: 16px;
      margin-bottom: 18px;
    }
    .logo-box {
      width: 56px;
      height: 56px;
      flex-shrink: 0;
      border-radius: 16px;
      background: radial-gradient(circle at 30% 20%, #24f06d 0%, #159943 100%);
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 10px 28px rgba(30, 215, 96, 0.32);
    }
    h1 {
      margin: 0;
      font-size: 24px;
      font-weight: 800;
      letter-spacing: -0.02em;
      line-height: 1.15;
    }
    h1 span {
      color: var(--accent);
    }
    .subtitle {
      margin: 4px 0 0;
      font-size: 13px;
      color: var(--muted);
    }
    .wave {
      width: 100%;
      height: 28px;
      margin: 6px 0 18px;
      opacity: 0.85;
    }
    label {
      display: block;
      font-size: 12px;
      font-weight: 600;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      color: #d4d4d8;
      margin-bottom: 8px;
    }
    input {
      width: 100%;
      padding: 15px 16px;
      font-size: 17px;
      font-weight: 600;
      letter-spacing: 0.12em;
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
      box-shadow: 0 0 0 3px rgba(30, 215, 96, 0.2);
    }
    button {
      width: 100%;
      margin-top: 14px;
      padding: 15px 18px;
      font-size: 16px;
      font-weight: 800;
      letter-spacing: 0.02em;
      color: #031409;
      background: linear-gradient(135deg, #25eb6b 0%, #1ed760 55%, #18b850 100%);
      border: none;
      border-radius: 14px;
      cursor: pointer;
      box-shadow: 0 10px 25px rgba(30, 215, 96, 0.28);
      transition: transform 0.14s ease, filter 0.2s ease, box-shadow 0.2s ease;
    }
    button:hover {
      filter: brightness(1.07);
      box-shadow: 0 14px 32px rgba(30, 215, 96, 0.4);
    }
    button:active {
      transform: scale(0.985);
    }
    .error {
      margin-top: 14px;
      padding: 11px 14px;
      border-radius: 12px;
      background: rgba(239, 68, 68, 0.12);
      border: 1px solid rgba(239, 68, 68, 0.35);
      color: #fca5a5;
      font-size: 13px;
      text-align: center;
    }
    .features {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin-top: 22px;
      padding-top: 18px;
      border-top: 1px solid #18181b;
    }
    .feat {
      background: #08080a;
      border: 1px solid #18181b;
      border-radius: 12px;
      padding: 10px 8px;
      text-align: center;
    }
    .feat strong {
      display: block;
      font-size: 12px;
      color: #f4f4f5;
      margin-bottom: 2px;
    }
    .feat span {
      font-size: 11px;
      color: #71717a;
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="glow"></div>
    <div class="card">
      <div class="top-bar">
        <div class="pill"><span class="dot"></span> Jednorazowy klucz</div>
        <div class="ver">iOS · IPA</div>
      </div>

      <div class="hero">
        <div class="logo-box" aria-hidden="true">
          <svg width="30" height="30" viewBox="0 0 24 24" fill="none">
            <path d="M4 9.5C8.8 8 15.2 8.4 20 11" stroke="#031409" stroke-width="2.4" stroke-linecap="round"/>
            <path d="M5.5 13.5C9.4 12.3 14.4 12.6 18.3 14.7" stroke="#031409" stroke-width="2.2" stroke-linecap="round"/>
            <path d="M7 17.2C10 16.3 13.7 16.6 16.6 18.1" stroke="#031409" stroke-width="2" stroke-linecap="round"/>
          </svg>
        </div>
        <div>
          <h1>Eevee<span>Spotify</span></h1>
          <p class="subtitle">Wpisz swój klucz aktywacyjny, aby pobrać plik IPA</p>
        </div>
      </div>

      <svg class="wave" viewBox="0 0 360 28" fill="none" aria-hidden="true">
        <g stroke="#1ed760" stroke-width="3" stroke-linecap="round">
          <line x1="12" y1="18" x2="12" y2="10"/>
          <line x1="28" y1="22" x2="28" y2="6"/>
          <line x1="44" y1="25" x2="44" y2="3"/>
          <line x1="60" y1="20" x2="60" y2="8"/>
          <line x1="76" y1="24" x2="76" y2="4"/>
          <line x1="92" y1="17" x2="92" y2="11"/>
          <line x1="108" y1="23" x2="108" y2="5"/>
          <line x1="124" y1="26" x2="124" y2="2"/>
          <line x1="140" y1="19" x2="140" y2="9"/>
          <line x1="156" y1="24" x2="156" y2="4"/>
          <line x1="172" y1="21" x2="172" y2="7"/>
          <line x1="188" y1="26" x2="188" y2="2"/>
          <line x1="204" y1="20" x2="204" y2="8"/>
          <line x1="220" y1="24" x2="220" y2="4"/>
          <line x1="236" y1="18" x2="236" y2="10"/>
          <line x1="252" y1="23" x2="252" y2="5"/>
          <line x1="268" y1="25" x2="268" y2="3"/>
          <line x1="284" y1="19" x2="284" y2="9"/>
          <line x1="300" y1="23" x2="300" y2="5"/>
          <line x1="316" y1="20" x2="316" y2="8"/>
          <line x1="332" y1="22" x2="332" y2="6"/>
          <line x1="348" y1="17" x2="348" y2="11"/>
        </g>
      </svg>

      <form method="POST" action="/download">
        <label for="key-input">Twój klucz dostępu</label>
        <input id="key-input" type="text" name="key" placeholder="" required autocomplete="off" spellcheck="false">
        <button type="submit">Pobierz plik IPA</button>
      </form>

      {% if error %}
        <div class="error">{{ error }}</div>
      {% endif %}

      <div class="features">
        <div class="feat">
          <strong>1x Użycie</strong>
          <span>Klucz imienny</span>
        </div>
        <div class="feat">
          <strong>IPA iOS</strong>
          <span>Gotowy plik</span>
        </div>
        <div class="feat">
          <strong>Instant</strong>
          <span>Start od razu</span>
        </div>
      </div>
    </div>
  </div>
</body>
</html>
"""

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
            return f"SB_{r.status_code}: {r.text}"
        rows = r.json()
        return rows[0] if rows else None
    except requests.RequestException as e:
        return f"CONN_ERROR: {e}"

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
    return render_template_string(HTML_PAGE, error=None)

@app.route("/download", methods=["POST"])
def download():
    key = request.form.get("key", "").strip()
    if not key:
        return render_template_string(HTML_PAGE, error="Podaj klucz."), 400

    row = get_key_row(key)
    if isinstance(row, str):
        return render_template_string(HTML_PAGE, error=f"Błąd Supabase ({row})"), 400
    if row is None:
        return render_template_string(HTML_PAGE, error="Nieprawidłowy klucz."), 400

    if row.get("used") is True:
        return render_template_string(HTML_PAGE, error="Ten klucz został już wykorzystany."), 403

    if not mark_key_used(key):
        return render_template_string(HTML_PAGE, error="Nie udało się zaktualizować statusu klucza."), 403

    asset_url = get_release_asset_api_url()
    if not asset_url:
        return render_template_string(HTML_PAGE, error="Nie znaleziono pliku w release na GitHubie."), 502

    gh_headers = {"Accept": "application/octet-stream"}
    if GITHUB_TOKEN:
        gh_headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    try:
        gh_resp = requests.get(asset_url, headers=gh_headers, stream=True, timeout=60)
    except requests.RequestException:
        return render_template_string(HTML_PAGE, error="Błąd połączenia przy pobieraniu pliku z GitHuba."), 502

    if gh_resp.status_code != 200:
        return render_template_string(HTML_PAGE, error="Nie udało się pobrać pliku źródłowego."), 502

    def generate():
        for chunk in gh_resp.iter_content(chunk_size=1024 * 256):
            if chunk:
                yield chunk

    return Response(
        generate(),
        headers={
            "Content-Disposition": f'attachment; filename="{IPA_DOWNLOAD_NAME}"',
            "Content-Type": "application/octet-stream",
        },
    )
