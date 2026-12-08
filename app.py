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
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)

# Kluczowe na Renderze: odczytuje prawdziwe IP klienta z nagłówka X-Forwarded-For
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

# Konfiguracja Supabase i linku do pliku IPA
SUPABASE_URL = (
    os.environ.get("SUPABASE_URL")
    or os.environ.get("NEXT_PUBLIC_SUPABASE_URL")
    or ""
).strip()

SUPABASE_KEY = (
    os.environ.get("SUPABASE_KEY")
    or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.environ.get("SUPABASE_SECRET_KEY")
    or ""
).strip()

IPA_DOWNLOAD_URL = (os.environ.get("IPA_DOWNLOAD_URL") or "").strip()

if not SUPABASE_URL:
    raise RuntimeError("Brak SUPABASE_URL w zmiennych środowiskowych na Renderze.")

if not SUPABASE_KEY:
    raise RuntimeError(
        "Brak klucza Supabase w zmiennych środowiskowych (ustaw SUPABASE_KEY w Renderze)."
    )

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
  <title>EeveeAccess — Pobieranie IPA</title>
  <style>
    :root {
      --bg: #000000;
      --card: #090b0a;
      --border: rgba(30, 215, 96, 0.25);
      --green: #1ed760;
      --green-glow: rgba(30, 215, 96, 0.35);
      --text: #f4f4f5;
      --muted: #8e9297;
      --error: #ff4d4f;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }

    body {
      min-height: 100vh;
      background: radial-gradient(circle at 50% 0%, rgba(30, 215, 96, 0.12), transparent 55%), var(--bg);
      color: var(--text);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 20px;
    }

    .card {
      width: 100%;
      max-width: 430px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 32px 28px;
      box-shadow: 0 0 45px rgba(30, 215, 96, 0.12);
      text-align: center;
    }

    .badge {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 6px 14px;
      border-radius: 999px;
      background: rgba(30, 215, 96, 0.1);
      border: 1px solid rgba(30, 215, 96, 0.3);
      color: var(--green);
      font-size: 12px;
      font-weight: 600;
      letter-spacing: 0.5px;
      margin-bottom: 18px;
    }

    .eq {
      display: inline-flex;
      align-items: flex-end;
      gap: 2px;
      height: 12px;
    }
    .eq span {
      width: 3px;
      background: var(--green);
      border-radius: 2px;
      animation: bounce 1s infinite ease-in-out;
    }
    .eq span:nth-child(2) { animation-delay: 0.2s; }
    .eq span:nth-child(3) { animation-delay: 0.4s; }

    @keyframes bounce {
      0%, 100% { height: 4px; }
      50% { height: 12px; }
    }

    h1 { font-size: 24px; font-weight: 700; margin-bottom: 8px; }
    p.sub { color: var(--muted); font-size: 14px; line-height: 1.5; margin-bottom: 24px; }

    .input-wrap { position: relative; margin-bottom: 12px; }

    input[type="text"] {
      width: 100%;
      padding: 15px 16px;
      border-radius: 12px;
      border: 1px solid #222624;
      background: #040504;
      color: var(--text);
      font-size: 16px;
      letter-spacing: 2px;
      text-align: center;
      outline: none;
      transition: border-color 0.2s, box-shadow 0.2s;
    }

    input[type="text"]:focus {
      border-color: var(--green);
      box-shadow: 0 0 18px var(--green-glow);
    }

    .progress-row {
      display: flex;
      justify-content: space-between;
      font-size: 12px;
      color: var(--muted);
      margin-bottom: 18px;
    }

    button {
      width: 100%;
      padding: 14px;
      border: none;
      border-radius: 12px;
      background: var(--green);
      color: #000000;
      font-size: 15px;
      font-weight: 700;
      cursor: pointer;
      transition: transform 0.15s, box-shadow 0.2s;
      box-shadow: 0 0 24px var(--green-glow);
    }

    button:hover { transform: translateY(-1px); box-shadow: 0 0 32px rgba(30, 215, 96, 0.55); }
    button:disabled { opacity: 0.6; cursor: not-allowed; transform: none; }

    .alert {
      margin-top: 18px;
      padding: 12px 14px;
      border-radius: 12px;
      font-size: 13px;
      line-height: 1.4;
    }
    .alert.error { background: rgba(255, 77, 79, 0.12); border: 1px solid rgba(255, 77, 79, 0.35); color: #ff8587; }
    .alert.success { background: rgba(30, 215, 96, 0.12); border: 1px solid rgba(30, 215, 96, 0.35); color: var(--green); }

    .dl-btn {
      display: inline-block;
      margin-top: 12px;
      padding: 10px 18px;
      border-radius: 10px;
      background: var(--green);
      color: #000;
      font-weight: 700;
      text-decoration: none;
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="badge">
      <span class="eq"><span></span><span></span><span></span></span>
      EEVEEACCESS VAULT
    </div>
    <h1>Odbierz plik IPA</h1>
    <p class="sub">Wpisz swój jednorazowy 12-znakowy klucz aktywacyjny, aby odblokować pobieranie.</p>

    <form method="POST" action="/" id="keyForm">
      <div class="input-wrap">
        <input
          type="text"
          name="access_key"
          id="accessKey"
          maxlength="12"
          placeholder="••••••••••••"
          autocomplete="off"
          required
        />
      </div>
      <div class="progress-row">
        <span>Klucz jednorazowy</span>
        <span id="charCount">0 / 12</span>
      </div>
      <button type="submit" id="submitBtn">Zweryfikuj i pobierz</button>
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
  </div>

  <script>
    const input = document.getElementById("accessKey");
    const count = document.getElementById("charCount");
    const form = document.getElementById("keyForm");
    const btn = document.getElementById("submitBtn");

    input.addEventListener("input", () => {
      input.value = input.value.replace(/[^a-zA-Z0-9]/g, "").toUpperCase();
      count.textContent = `${input.value.length} / 12`;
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
    download_url = (request.args.get("dl") or "").strip()
    if not IPA_DOWNLOAD_URL or download_url != IPA_DOWNLOAD_URL:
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

    if not IPA_DOWNLOAD_URL:
        flash("Brak skonfigurowanego linku pobierania IPA na serwerze.", "error")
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
