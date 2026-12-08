import os
import re
from datetime import datetime, timezone
from flask import (
    Flask,
    render_template_string,
    request,
    redirect,
    url_for,
    flash,
)
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from supabase import create_client, Client

app = Flask(__name__)

# Klucz sesji wymagany do flash() i wzorca PRG (ustaw SECRET_KEY w zmiennych na Renderze)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(32))

# Kluczowe na Renderze: odczytuje prawdziwe IP klienta z nagłówka X-Forwarded-For
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

# Konfiguracja Supabase i linku do pliku IPA
SUPABASE_URL = (os.environ.get("SUPABASE_URL") or "").strip()
SUPABASE_KEY = (
    os.environ.get("SUPABASE_SECRET_KEY")
    or os.environ.get("SUPABASE_KEY")
    or ""
).strip()
IPA_DOWNLOAD_URL = (os.environ.get("IPA_DOWNLOAD_URL") or "").strip()

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Ograniczenie spamu (Rate Limiter) per prawdziwy adres IP
limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    default_limits=["120 per hour"],
    storage_uri="memory://",
)


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.errorhandler(429)
def ratelimit_handler(e):
    flash("Za dużo prób w krótkim czasie. Odczekaj minutę i spróbuj ponownie.", "error")
    return render_template_string(HTML_TEMPLATE, download_url=None), 429


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>EeveeSpotify — Pobieranie IPA</title>
  <style>
    :root {
      --bg: #030704;
      --card: #08130c;
      --card-2: #0a180f;
      --border: rgba(34, 214, 94, 0.35);
      --green: #1ed760;
      --green-bright: #4ef082;
      --green-glow: rgba(30, 215, 96, 0.35);
      --text: #eef7f1;
      --muted: #8aa393;
      --error: #ff5558;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }

    body {
      min-height: 100vh;
      background-color: var(--bg);
      background-image:
        radial-gradient(circle at 50% 42%, rgba(30, 215, 96, 0.18), transparent 60%),
        linear-gradient(to right, rgba(30, 215, 96, 0.06) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(30, 215, 96, 0.06) 1px, transparent 1px);
      background-size: 100% 100%, 34px 34px, 34px 34px;
      color: var(--text);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 20px;
      overflow-x: hidden;
    }

    .card {
      width: 100%;
      max-width: 440px;
      background: linear-gradient(180deg, rgba(14, 34, 21, 0.92) 0%, rgba(6, 15, 9, 0.96) 100%);
      border: 1px solid var(--border);
      border-radius: 22px;
      padding: 22px 24px 24px;
      box-shadow:
        0 0 0 1px rgba(30, 215, 96, 0.12),
        0 0 55px rgba(30, 215, 96, 0.22),
        0 25px 60px rgba(0, 0, 0, 0.75);
      animation: cardIn 0.45s ease-out;
    }

    @keyframes cardIn {
      from { opacity: 0; transform: translateY(10px) scale(0.99); }
      to { opacity: 1; transform: translateY(0) scale(1); }
    }

    .top-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 18px;
    }

    .pill-left {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      padding: 5px 11px;
      border-radius: 999px;
      background: rgba(30, 215, 96, 0.12);
      border: 1px solid rgba(30, 215, 96, 0.35);
      color: var(--green-bright);
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.6px;
      text-transform: uppercase;
    }

    .pill-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--green-bright);
      box-shadow: 0 0 8px var(--green);
      animation: pulseDot 1.6s infinite ease-in-out;
    }

    @keyframes pulseDot {
      0%, 100% { transform: scale(1); opacity: 1; }
      50% { transform: scale(1.35); opacity: 0.65; }
    }

    .pill-right {
      padding: 5px 11px;
      border-radius: 999px;
      background: rgba(4, 10, 6, 0.75);
      border: 1px solid rgba(30, 215, 96, 0.22);
      color: var(--muted);
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.7px;
    }

    .brand-row {
      display: flex;
      align-items: center;
      gap: 14px;
      margin-bottom: 16px;
    }

    .brand-icon {
      width: 48px;
      height: 48px;
      border-radius: 14px;
      background: linear-gradient(145deg, #25e069, #159943);
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      box-shadow: 0 0 24px rgba(30, 215, 96, 0.35);
    }

    .brand-icon svg {
      width: 26px;
      height: 26px;
      stroke: #041108;
      stroke-width: 2.5;
      fill: none;
      stroke-linecap: round;
    }

    .brand-title {
      font-size: 22px;
      font-weight: 800;
      color: #ffffff;
      line-height: 1.15;
    }

    .brand-sub {
      margin-top: 3px;
      font-size: 13px;
      color: var(--muted);
    }

    /* Animowany pasek rytmu / kropek */
    .wave-box {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      padding: 10px 12px;
      margin-bottom: 16px;
      border-radius: 12px;
      background: rgba(3, 8, 5, 0.75);
      border: 1px solid rgba(30, 215, 96, 0.16);
    }

    .wave-node {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 3px;
      height: 18px;
      flex: 1;
    }

    .wave-bar {
      width: 5px;
      height: 6px;
      border-radius: 999px;
      background: rgba(30, 215, 96, 0.55);
      animation: waveBeat 1.25s infinite ease-in-out;
    }

    .wave-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--green);
      box-shadow: 0 0 8px rgba(30, 215, 96, 0.45);
      animation: dotPulse 1.25s infinite ease-in-out;
    }

    .wave-node:nth-child(1) .wave-bar, .wave-node:nth-child(1) .wave-dot { animation-delay: 0.0s; }
    .wave-node:nth-child(2) .wave-bar, .wave-node:nth-child(2) .wave-dot { animation-delay: 0.12s; }
    .wave-node:nth-child(3) .wave-bar, .wave-node:nth-child(3) .wave-dot { animation-delay: 0.24s; }
    .wave-node:nth-child(4) .wave-bar, .wave-node:nth-child(4) .wave-dot { animation-delay: 0.36s; }
    .wave-node:nth-child(5) .wave-bar, .wave-node:nth-child(5) .wave-dot { animation-delay: 0.48s; }
    .wave-node:nth-child(6) .wave-bar, .wave-node:nth-child(6) .wave-dot { animation-delay: 0.60s; }
    .wave-node:nth-child(7) .wave-bar, .wave-node:nth-child(7) .wave-dot { animation-delay: 0.72s; }
    .wave-node:nth-child(8) .wave-bar, .wave-node:nth-child(8) .wave-dot { animation-delay: 0.84s; }

    @keyframes waveBeat {
      0%, 100% { height: 5px; background: rgba(30, 215, 96, 0.45); }
      50% { height: 17px; background: var(--green-bright); box-shadow: 0 0 10px var(--green-glow); }
    }

    @keyframes dotPulse {
      0%, 100% { transform: scale(0.85); opacity: 0.55; }
      50% { transform: scale(1.25); opacity: 1; background: var(--green-bright); }
    }

    .meta-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.7px;
      text-transform: uppercase;
      color: var(--muted);
      margin-bottom: 8px;
    }

    .meta-count {
      color: var(--green-bright);
      font-variant-numeric: tabular-nums;
    }

    input[type="text"] {
      width: 100%;
      padding: 14px 16px;
      border-radius: 12px;
      border: 1px solid rgba(30, 215, 96, 0.25);
      background: #040906;
      color: #ffffff;
      font-size: 16px;
      font-weight: 600;
      letter-spacing: 2px;
      text-align: center;
      outline: none;
      transition: border-color 0.2s, box-shadow 0.2s, background 0.2s;
      margin-bottom: 14px;
    }

    input[type="text"]::placeholder {
      color: rgba(138, 163, 147, 0.45);
      letter-spacing: 1.5px;
      font-weight: 500;
    }

    input[type="text"]:focus {
      border-color: var(--green-bright);
      box-shadow: 0 0 20px rgba(30, 215, 96, 0.25);
      background: #050d08;
    }

    .submit-btn {
      width: 100%;
      padding: 14px 18px;
      border: none;
      border-radius: 12px;
      background: linear-gradient(90deg, #28e06c 0%, #58f58d 100%);
      color: #041208;
      font-size: 15px;
      font-weight: 800;
      cursor: pointer;
      box-shadow: 0 0 28px rgba(30, 215, 96, 0.4);
      transition: transform 0.15s, box-shadow 0.2s, filter 0.2s;
    }

    .submit-btn:hover {
      transform: translateY(-1px);
      box-shadow: 0 0 36px rgba(78, 240, 130, 0.58);
      filter: brightness(1.03);
    }

    .submit-btn:active {
      transform: translateY(0);
    }

    .submit-btn:disabled {
      opacity: 0.65;
      cursor: not-allowed;
      transform: none;
    }

    .tiles {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 10px;
      margin-top: 16px;
    }

    .tile {
      background: rgba(4, 11, 7, 0.85);
      border: 1px solid rgba(30, 215, 96, 0.18);
      border-radius: 12px;
      padding: 10px 8px;
      text-align: center;
      transition: border-color 0.2s, transform 0.2s;
    }

    .tile:hover {
      border-color: rgba(30, 215, 96, 0.42);
      transform: translateY(-1px);
    }

    .tile-title {
      font-size: 12.5px;
      font-weight: 700;
      color: #ffffff;
      margin-bottom: 2px;
    }

    .tile-sub {
      font-size: 11px;
      color: var(--muted);
    }

    .alert {
      margin-top: 14px;
      padding: 11px 13px;
      border-radius: 12px;
      font-size: 13px;
      line-height: 1.4;
      text-align: center;
    }

    .alert.error {
      background: rgba(255, 85, 88, 0.12);
      border: 1px solid rgba(255, 85, 88, 0.35);
      color: #ff9496;
    }

    .alert.success {
      background: rgba(30, 215, 96, 0.12);
      border: 1px solid rgba(30, 215, 96, 0.35);
      color: var(--green-bright);
    }

    .dl-btn {
      display: inline-block;
      margin-top: 10px;
      padding: 9px 16px;
      border-radius: 10px;
      background: var(--green);
      color: #041208;
      font-weight: 800;
      text-decoration: none;
      font-size: 13px;
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="top-bar">
      <div class="pill-left">
        <span class="pill-dot"></span>
        JEDNORAZOWY KLUCZ
      </div>
      <div class="pill-right">IOS · IPA</div>
    </div>

    <div class="brand-row">
      <div class="brand-icon" aria-hidden="true">
        <svg viewBox="0 0 24 24">
          <path d="M4.5 9.5a11.5 11.5 0 0 1 15 0" />
          <path d="M7 13a8 8 0 0 1 10 0" />
          <path d="M9.5 16.5a4.5 4.5 0 0 1 5 0" />
        </svg>
      </div>
      <div>
        <div class="brand-title">EeveeSpotify</div>
        <div class="brand-sub">Wpisz klucz, aby odblokować pobieranie IPA</div>
      </div>
    </div>

    <div class="wave-box" aria-hidden="true">
      <div class="wave-node"><span class="wave-bar"></span><span class="wave-dot"></span><span class="wave-bar"></span></div>
      <div class="wave-node"><span class="wave-dot"></span><span class="wave-bar"></span><span class="wave-dot"></span></div>
      <div class="wave-node"><span class="wave-bar"></span><span class="wave-dot"></span><span class="wave-bar"></span></div>
      <div class="wave-node"><span class="wave-dot"></span><span class="wave-bar"></span><span class="wave-dot"></span></div>
      <div class="wave-node"><span class="wave-bar"></span><span class="wave-dot"></span><span class="wave-bar"></span></div>
      <div class="wave-node"><span class="wave-dot"></span><span class="wave-bar"></span><span class="wave-dot"></span></div>
      <div class="wave-node"><span class="wave-bar"></span><span class="wave-dot"></span><span class="wave-bar"></span></div>
      <div class="wave-node"><span class="wave-dot"></span><span class="wave-bar"></span><span class="wave-dot"></span></div>
    </div>

    <form method="POST" action="/" id="keyForm">
      <div class="meta-row">
        <label for="accessKey">KLUCZ DOSTĘPU</label>
        <span class="meta-count" id="charCount">0/12</span>
      </div>

      <input
        type="text"
        name="access_key"
        id="accessKey"
        maxlength="12"
        placeholder="Wklej 12-znakowy klucz"
        autocomplete="off"
        required
      />

      <button type="submit" class="submit-btn" id="submitBtn">Pobierz plik IPA</button>
    </form>

    {% with messages = get_flashed_messages(with_categories=true) %}
      {% if messages %}
        {% for category, message in messages %}
          <div class="alert {{ category }}">{{ message }}</div>
        {% endfor %}
      {% endif %}
    {% endwith %}

    {% if download_url %}
      <div class="alert success">
        Klucz zatwierdzony! Jeśli pobieranie nie ruszyło automatycznie:
        <br />
        <a class="dl-btn" href="{{ download_url }}" rel="noopener noreferrer">Pobierz plik IPA</a>
      </div>
      <script>
        window.location.href = {{ download_url | tojson }};
      </script>
    {% endif %}

    <div class="tiles">
      <div class="tile">
        <div class="tile-title">1x Użycie</div>
        <div class="tile-sub">Klucz imienny</div>
      </div>
      <div class="tile">
        <div class="tile-title">IPA iOS</div>
        <div class="tile-sub">Pełna paczka</div>
      </div>
      <div class="tile">
        <div class="tile-title">Direct</div>
        <div class="tile-sub">Szybki start</div>
      </div>
    </div>
  </div>

  <script>
    const input = document.getElementById("accessKey");
    const count = document.getElementById("charCount");
    const form = document.getElementById("keyForm");
    const btn = document.getElementById("submitBtn");

    input.addEventListener("input", () => {
      input.value = input.value.replace(/[^a-zA-Z0-9]/g, "").toUpperCase();
      count.textContent = `${input.value.length}/12`;
    });

    form.addEventListener("submit", () => {
      btn.disabled = true;
      btn.textContent = "Sprawdzanie klucza...";
    });
  </script>
</body>
</html>
"""


@app.route("/", methods=["GET"])
@limiter.limit("20 per minute")
def index():
    download_url = request.args.get("dl")
    # Zabezpieczenie przed wstrzyknięciem obcego linku w parametrze ?dl=
    if download_url and download_url != IPA_DOWNLOAD_URL:
        download_url = None
    return render_template_string(HTML_TEMPLATE, download_url=download_url)


@app.route("/", methods=["POST"])
@limiter.limit("5 per minute")
def verify_key():
    raw_key = request.form.get("access_key", "").strip().upper()

    # Szybka walidacja formatu przed zapytaniem do bazy (oszczędza bazę przy spamie)
    if not re.fullmatch(r"[A-Z0-9]{12}", raw_key):
        flash("Nieprawidłowy format klucza. Wymagane 12 znaków alfanumerycznych.", "error")
        return redirect(url_for("index"))

    try:
        # 1. Sprawdź czy klucz istnieje i nie jest zużyty
        res = (
            supabase.table("keys")
            .select("id, used")
            .eq("key", raw_key)
            .limit(1)
            .execute()
        )

        if not res.data:
            flash("Podany klucz nie istnieje.", "error")
            return redirect(url_for("index"))

        row = res.data[0]
        if row.get("used"):
            flash("Ten klucz został już wykorzystany.", "error")
            return redirect(url_for("index"))

        # 2. Atomowe oznaczenie klucza jako zużyty (tylko jeśli nadal used == False)
        now_iso = datetime.now(timezone.utc).isoformat()
        update_res = (
            supabase.table("keys")
            .update({
                "used": True,
                "used_at": now_iso,
                "status_label": "USED",
            })
            .eq("id", row["id"])
            .eq("used", False)
            .execute()
        )

        if not update_res.data:
            flash("Ten klucz został właśnie wykorzystany.", "error")
            return redirect(url_for("index"))

        # 3. Przekierowanie PRG (odświeżenie F5 nie wyśle ponownie formularza)
        return redirect(url_for("index", dl=IPA_DOWNLOAD_URL))

    except Exception:
        flash("Wystąpił błąd weryfikacji. Spróbuj ponownie za chwilę.", "error")
        return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
