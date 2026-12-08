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
  <title>Pobieranie pliku</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 420px; margin: 60px auto; padding: 0 16px; }
    input, button { width: 100%; padding: 12px; margin-top: 10px; font-size: 16px; box-sizing: border-box; }
    button { cursor: pointer; }
    .error { color: #b91c1c; margin-top: 12px; }
  </style>
</head>
<body>
  <h2>Wpisz jednorazowy klucz</h2>
  <form method="POST" action="/download">
    <input type="text" name="key" placeholder="" required autocomplete="off">
    <button type="submit">Pobierz plik</button>
  </form>
  {% if error %}
    <p class="error">{{ error }}</p>
  {% endif %}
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
