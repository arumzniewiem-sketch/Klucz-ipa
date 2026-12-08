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
app.secret_key = (os.environ.get("SECRET_KEY") or "").strip() or os.urandom(32)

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


def _is_truthy(val) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val != 0
    if isinstance(val, str):
        return val.strip().lower() in ("true", "t", "1", "yes", "used")
    return False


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
      --bg: #020603;
      --surface: rgba(8, 20, 12, 0.86);
      --surface-2: rgba(13, 33, 20, 0.92);
      --border: rgba(30, 215, 96, 0.32);
      --border-strong: rgba(78, 240, 130, 0.65);
      --green: #1ed760;
      --green-bright: #4ef082;
      --green-glow: rgba(30, 215, 96, 0.38);
      --text: #f2fbf5;
      --muted: #8ca896;
      --error: #ff5558;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }

    body {
      min-height: 100vh;
      background-color: var(--bg);
      color: var(--text);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 20px;
      position: relative;
      overflow-x: hidden;
    }

    /* Animowana siatka + poświaty w tle */
    .bg-grid {
      position: fixed;
      inset: 0;
      background-image:
        linear-gradient(to right, rgba(30, 215, 96, 0.065) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(30, 215, 96, 0.065) 1px, transparent 1px);
      background-size: 36px 36px;
      mask-image: radial-gradient(circle at 50% 50%, black 30%, transparent 85%);
      -webkit-mask-image: radial-gradient(circle at 50% 50%, black 30%, transparent 85%);
      animation: gridDrift 18s linear infinite;
      pointer-events: none;
      z-index: 0;
    }

    @keyframes gridDrift {
      0% { transform: translate3d(0, 0, 0); }
      100% { transform: translate3d(36px, 36px, 0); }
    }

    .orb {
      position: fixed;
      border-radius: 50%;
      filter: blur(80px);
      pointer-events: none;
      z-index: 0;
    }

    .orb-1 {
      width: 340px;
      height: 340px;
      top: -80px;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(30, 215, 96, 0.22);
      animation: orbFloat1 9s ease-in-out infinite alternate;
    }

    .orb-2 {
      width: 240px;
      height: 240px;
      bottom: -60px;
      right: 10%;
      background: rgba(78, 240, 130, 0.14);
      animation: orbFloat2 11s ease-in-out infinite alternate;
    }

    @keyframes orbFloat1 {
      0% { transform: translateX(-55%) translateY(0) scale(1); }
      100% { transform: translateX(-45%) translateY(24px) scale(1.12); }
    }

    @keyframes orbFloat2 {
      0% { transform: translate(0, 0) scale(1); }
      100% { transform: translate(-25px, -20px) scale(1.15); }
    }

    .card {
      position: relative;
      z-index: 1;
      width: 100%;
      max-width: 446px;
      background: linear-gradient(165deg, var(--surface-2) 0%, var(--surface) 100%);
      backdrop-filter: blur(18px);
      -webkit-backdrop-filter: blur(18px);
      border: 1px solid var(--border);
      border-radius: 24px;
      padding: 24px;
      box-shadow:
        0 0 0 1px rgba(30, 215, 96, 0.12),
        0 0 60px rgba(30, 215, 96, 0.2),
        0 28px 70px rgba(0, 0, 0, 0.8);
      animation: cardEnter 0.55s cubic-bezier(0.16, 1, 0.3, 1);
      overflow: hidden;
    }

    /* Subtelny skanujący pasek światła na górze karty */
    .card::before {
      content: "";
      position: absolute;
      top: 0;
      left: -100%;
      width: 100%;
      height: 2px;
      background: linear-gradient(90deg, transparent, var(--green-bright), transparent);
      animation: topSweep 4.5s ease-in-out infinite;
    }

    @keyframes topSweep {
      0% { left: -100%; opacity: 0.2; }
      50% { left: 100%; opacity: 1; }
      100% { left: 100%; opacity: 0; }
    }

    @keyframes cardEnter {
      from { opacity: 0; transform: translateY(18px) scale(0.97); }
      to { opacity: 1; transform: translateY(0) scale(1); }
    }

    .card.shake {
      animation: cardShake 0.42s cubic-bezier(0.36, 0.07, 0.19, 0.97);
      border-color: rgba(255, 85, 88, 0.65);
    }

    @keyframes cardShake {
      10%, 90% { transform: translateX(-3px); }
      20%, 80% { transform: translateX(5px); }
      30%, 50%, 70% { transform: translateX(-6px); }
      40%, 60% { transform: translateX(6px); }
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
      padding: 6px 12px;
      border-radius: 999px;
      background: rgba(30, 215, 96, 0.12);
      border: 1px solid rgba(30, 215, 96, 0.35);
      color: var(--green-bright);
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 0.65px;
      text-transform: uppercase;
    }

    .pill-dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--green-bright);
      box-shadow: 0 0 10px var(--green-bright);
      animation: pulseRing 1.5s infinite ease-out;
    }

    @keyframes pulseRing {
      0% { transform: scale(0.9); box-shadow: 0 0 0 0 rgba(78, 240, 130, 0.75); }
      70% { transform: scale(1.15); box-shadow: 0 0 0 8px rgba(78, 240, 130, 0); }
      100% { transform: scale(0.9); box-shadow: 0 0 0 0 rgba(78, 240, 130, 0); }
    }

    .pill-right {
      padding: 6px 12px;
      border-radius: 999px;
      background: rgba(3, 9, 5, 0.8);
      border: 1px solid rgba(30, 215, 96, 0.24);
      color: var(--muted);
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 0.8px;
    }

    .brand-row {
      display: flex;
      align-items: center;
      gap: 14px;
      margin-bottom: 16px;
    }

    .brand-icon {
      width: 50px;
      height: 50px;
      border-radius: 15px;
      background: linear-gradient(145deg, #35eb77, #139441);
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      box-shadow: 0 0 28px rgba(30, 215, 96, 0.42);
      animation: iconFloat 3.2s ease-in-out infinite;
    }

    @keyframes iconFloat {
      0%, 100% { transform: translateY(0) rotate(0deg); }
      50% { transform: translateY(-3px) rotate(2deg); }
    }

    .brand-icon svg {
      width: 27px;
      height: 27px;
      stroke: #031007;
      stroke-width: 2.6;
      fill: none;
      stroke-linecap: round;
    }

    .brand-title {
      font-size: 22px;
      font-weight: 800;
      color: #ffffff;
      line-height: 1.15;
      letter-spacing: -0.2px;
    }

    .brand-sub {
      margin-top: 3px;
      font-size: 13px;
      color: var(--muted);
    }

    /* Animowany equalizer reagujący na wpisywanie */
    .wave-box {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      padding: 11px 12px;
      margin-bottom: 16px;
      border-radius: 14px;
      background: rgba(3, 9, 5, 0.82);
      border: 1px solid rgba(30, 215, 96, 0.2);
      transition: border-color 0.25s, box-shadow 0.25s;
    }

    .wave-box.active {
      border-color: var(--border-strong);
      box-shadow: 0 0 20px rgba(30, 215, 96, 0.16);
    }

    .wave-node {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 3px;
      height: 20px;
      flex: 1;
    }

    .wave-bar {
      width: 4px;
      height: 6px;
      border-radius: 999px;
      background: rgba(30, 215, 96, 0.55);
      animation: eqBar var(--spd, 1.1s) infinite ease-in-out;
    }

    .wave-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--green);
      box-shadow: 0 0 8px rgba(30, 215, 96, 0.5);
      animation: eqDot var(--spd, 1.1s) infinite ease-in-out;
    }

    .wave-box.active .wave-bar,
    .wave-box.active .wave-dot {
      --spd: 0.65s;
    }

    .wave-node:nth-child(1) .wave-bar, .wave-node:nth-child(1) .wave-dot { animation-delay: 0.00s; }
    .wave-node:nth-child(2) .wave-bar, .wave-node:nth-child(2) .wave-dot { animation-delay: 0.10s; }
    .wave-node:nth-child(3) .wave-bar, .wave-node:nth-child(3) .wave-dot { animation-delay: 0.20s; }
    .wave-node:nth-child(4) .wave-bar, .wave-node:nth-child(4) .wave-dot { animation-delay: 0.30s; }
    .wave-node:nth-child(5) .wave-bar, .wave-node:nth-child(5) .wave-dot { animation-delay: 0.40s; }
    .wave-node:nth-child(6) .wave-bar, .wave-node:nth-child(6) .wave-dot { animation-delay: 0.50s; }
    .wave-node:nth-child(7) .wave-bar, .wave-node:nth-child(7) .wave-dot { animation-delay: 0.60s; }
    .wave-node:nth-child(8) .wave-bar, .wave-node:nth-child(8) .wave-dot { animation-delay: 0.70s; }

    @keyframes eqBar {
      0%, 100% { height: 5px; background: rgba(30, 215, 96, 0.45); }
      50% { height: 19px; background: var(--green-bright); box-shadow: 0 0 12px var(--green-glow); }
    }

    @keyframes eqDot {
      0%, 100% { transform: scale(0.8); opacity: 0.55; }
      50% { transform: scale(1.3); opacity: 1; background: var(--green-bright); }
    }

    .meta-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 0.75px;
      text-transform: uppercase;
      color: var(--muted);
      margin-bottom: 8px;
    }

    .meta-count {
      color: var(--green-bright);
      font-variant-numeric: tabular-nums;
      transition: transform 0.15s ease;
    }

    .meta-count.pop {
      transform: scale(1.15);
    }

    input[type="text"] {
      width: 100%;
      padding: 15px 16px;
      border-radius: 13px;
      border: 1px solid rgba(30, 215, 96, 0.28);
      background: #030805;
      color: #ffffff;
      font-size: 16px;
      font-weight: 700;
      letter-spacing: 2.2px;
      text-align: center;
      outline: none;
      transition: border-color 0.2s, box-shadow 0.25s, background 0.2s, transform 0.15s;
      margin-bottom: 14px;
    }

    input[type="text"]::placeholder {
      color: rgba(140, 168, 150, 0.45);
      letter-spacing: 1.4px;
      font-weight: 500;
    }

    input[type="text"]:focus {
      border-color: var(--green-bright);
      box-shadow: 0 0 24px rgba(30, 215, 96, 0.28);
      background: #050f09;
    }

    .submit-btn {
      position: relative;
      width: 100%;
      padding: 14px 18px;
      border: none;
      border-radius: 13px;
      background: linear-gradient(90deg, #22dc65 0%, #58f58d 50%, #22dc65 100%);
      background-size: 200% 100%;
      color: #031107;
      font-size: 15px;
      font-weight: 800;
      cursor: pointer;
      box-shadow: 0 0 30px rgba(30, 215, 96, 0.42);
      transition: transform 0.16s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.25s, background-position 0.4s;
      overflow: hidden;
    }

    .submit-btn:hover {
      transform: translateY(-2px);
      background-position: 100% 0;
      box-shadow: 0 0 38px rgba(78, 240, 130, 0.62);
    }

    .submit-btn:active {
      transform: translateY(0) scale(0.99);
    }

    .submit-btn:disabled {
      opacity: 0.72;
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
      background: rgba(4, 12, 8, 0.85);
      border: 1px solid rgba(30, 215, 96, 0.2);
      border-radius: 13px;
      padding: 11px 8px;
      text-align: center;
      transition: border-color 0.22s, transform 0.22s, box-shadow 0.22s;
    }

    .tile:hover {
      border-color: var(--border-strong);
      transform: translateY(-2px);
      box-shadow: 0 8px 20px rgba(0, 0, 0, 0.45), 0 0 16px rgba(30, 215, 96, 0.16);
    }

    .tile-title {
      font-size: 12.5px;
      font-weight: 800;
      color: #ffffff;
      margin-bottom: 2px;
    }

    .tile-sub {
      font-size: 11px;
      color: var(--muted);
    }

    .alert {
      margin-top: 14px;
      padding: 12px 14px;
      border-radius: 13px;
      font-size: 13px;
      line-height: 1.45;
      text-align: center;
      animation: alertPop 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    }

    @keyframes alertPop {
      from { opacity: 0; transform: translateY(6px) scale(0.98); }
      to { opacity: 1; transform: translateY(0) scale(1); }
    }

    .alert.error {
      background: rgba(255, 85, 88, 0.13);
      border: 1px solid rgba(255, 85, 88, 0.4);
      color: #ff9c9e;
    }

    .alert.success {
      background: rgba(30, 215, 96, 0.14);
      border: 1px solid rgba(78, 240, 130, 0.45);
      color: var(--green-bright);
    }

    .dl-btn {
      display: inline-block;
      margin-top: 10px;
      padding: 9px 18px;
      border-radius: 10px;
      background: var(--green-bright);
      color: #031107;
      font-weight: 800;
      text-decoration: none;
      font-size: 13px;
      box-shadow: 0 0 20px rgba(78, 240, 130, 0.35);
      transition: transform 0.15s ease;
    }

    .dl-btn:hover {
      transform: translateY(-1px);
    }

    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
      }
    }
  </style>
</head>
<body>
  <div class="bg-grid" aria-hidden="true"></div>
  <div class="orb orb-1" aria-hidden="true"></div>
  <div class="orb orb-2" aria-hidden="true"></div>

  {% set flashes = get_flashed_messages(with_categories=true) %}
  {% set has_error = flashes | selectattr(0, 'equalto', 'error') | list | length > 0 %}

  <div class="card {% if has_error %}shake{% endif %}" id="mainCard">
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

    <div class="wave-box" id="waveBox" aria-hidden="true">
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

    {% if flashes %}
      {% for category, message in flashes %}
        <div class="alert {{ category }}">{{ message }}</div>
      {% endfor %}
    {% endif %}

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
    const waveBox = document.getElementById("waveBox");
    const form = document.getElementById("keyForm");
    const btn = document.getElementById("submitBtn");

    input.addEventListener("input", () => {
      input.value = input.value.replace(/[^a-zA-Z0-9]/g, "").toUpperCase();
      count.textContent = `${input.value.length}/12`;
      count.classList.remove("pop");
      void count.offsetWidth;
      count.classList.add("pop");

      if (input.value.length > 0) {
        waveBox.classList.add("active");
      } else {
        waveBox.classList.remove("active");
      }
    });

    form.addEventListener("submit", () => {
      btn.disabled = true;
      btn.textContent = "Sprawdzanie klucza...";
      waveBox.classList.add("active");
    });
  </script>
</body>
</html>
"""


@app.route("/", methods=["GET"])
@limiter.limit("20 per minute")
def index():
    download_url = (request.args.get("dl") or "").strip()
    if download_url and download_url != IPA_DOWNLOAD_URL:
        download_url = None
    return render_template_string(HTML_TEMPLATE, download_url=download_url)


@app.route("/", methods=["POST"])
@limiter.limit("5 per minute")
def verify_key():
    raw_key = request.form.get("access_key", "").strip().upper()

    if not re.fullmatch(r"[A-Z0-9]{12}", raw_key):
        flash("Nieprawidłowy format klucza. Wymagane 12 znaków alfanumerycznych.", "error")
        return redirect(url_for("index"))

    try:
        # 1. Pobierz rekord z kolumny "code" wraz ze stanem "used" i "status_label"
        res = (
            supabase.table("keys")
            .select("id, code, used, status_label")
            .eq("code", raw_key)
            .limit(1)
            .execute()
        )

        if not res.data:
            flash("Podany klucz nie istnieje.", "error")
            return redirect(url_for("index"))

        row = res.data[0]
        status_val = (row.get("status_label") or "").strip().upper()

        # Blokada, jeśli kolumna used jest prawdziwa lub status_label wskazuje na wykorzystanie
        if _is_truthy(row.get("used")) or status_val.startswith("USED"):
            flash("Ten klucz został już wykorzystany.", "error")
            return redirect(url_for("index"))

        # 2. Atomowe oznaczenie klucza jako zużyty (tylko gdy nadal used == False)
        now_dt = datetime.now(timezone.utc)
        now_iso = now_dt.isoformat()
        update_res = (
            supabase.table("keys")
            .update({
                "used": True,
                "used_at": now_iso,
                "status_label": f"USED · {now_dt.strftime('%Y-%m-%d %H:%M UTC')}",
            })
            .eq("id", row["id"])
            .eq("used", False)
            .execute()
        )

        if not update_res.data:
            flash("Ten klucz został właśnie wykorzystany.", "error")
            return redirect(url_for("index"))

        # 3. Przekierowanie PRG na link IPA
        return redirect(url_for("index", dl=IPA_DOWNLOAD_URL))

    except Exception as exc:
        app.logger.exception("Błąd weryfikacji klucza w Supabase: %s", exc)
        flash("Wystąpił błąd weryfikacji. Spróbuj ponownie za chwilę.", "error")
        return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
