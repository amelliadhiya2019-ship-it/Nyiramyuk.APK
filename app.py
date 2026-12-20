"""NyiramYuk — Plant Tracking & Care Platform (Flask + MySQL/MariaDB)."""

import os
from datetime import date, timedelta
from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from dotenv import load_dotenv

from db_config import db_cursor
from utils.auth import get_current_user, login_required
from utils.care import CARE_TYPES, CARE_TYPE_NAMES, build_care_schedules
from utils.images import delete_upload_file, save_compressed_photo

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
UPLOAD_DIR = os.path.join(STATIC_DIR, "uploads", "growth_photos")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "5"))

PLANT_CATEGORIES = (
    "Foliage",
    "Flowering",
    "Fruiting",
    "Hydroponic",
    "Succulent",
    "Herbs",
)

LIGHT_OPTIONS = (
    "Cahaya Penuh (Full Sun)",
    "Cahaya Tidak Langsung",
    "Teduh Parsial",
    "Teduh / Indoor",
    "Grow Light",
)

HUMIDITY_OPTIONS = (
    "Rendah (< 40%)",
    "Sedang (40-70%)",
    "Tinggi (> 70%)",
)


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "nyiramyuk-dev-secret-change-in-prod")
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=14)
    app.config["MAX_CONTENT_LENGTH"] = (MAX_UPLOAD_MB + 1) * 1024 * 1024

    os.makedirs(UPLOAD_DIR, exist_ok=True)

    @app.context_processor
    def inject_globals():
        return {
            "current_user": get_current_user(),
            "today_iso": date.today().isoformat(),
            "care_types": CARE_TYPES,
            "care_type_names": CARE_TYPE_NAMES,
            "plant_categories": PLANT_CATEGORIES,
            "light_options": LIGHT_OPTIONS,
            "humidity_options": HUMIDITY_OPTIONS,
            "max_upload_mb": MAX_UPLOAD_MB,
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _parse_pos_int(raw):
        if raw is None or str(raw).strip() == "":
            return None
        try:
            val = int(str(raw).strip())
            return val if val > 0 else None
        except ValueError:
            return None

    def _parse_float(raw, min_val=0.0, max_val=9999.0):
        if raw is None or str(raw).strip() == "":
            return None
        try:
            val = float(str(raw).strip().replace(",", "."))
            if val < min_val or val > max_val:
                return None
            return round(val, 2)
        except ValueError:
            return None

    def _parse_date_or_today(raw):
        if not raw:
            return date.today()
        try:
            return date.fromisoformat(str(raw).strip()[:10])
        except ValueError:
            return date.today()

    def _is_safe_next(target):
        return bool(target and target.startswith("/") and not target.startswith("//"))

    def _fetch_user_schedules(user_id):
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT id, user_id, name, species, category, light_need, humidity_need,
                       water_interval_days, fertilize_interval_days, repot_interval_days,
                       prune_interval_days, soil_condition, notes, cover_image, created_at
                FROM plants
                WHERE user_id = %s
                ORDER BY name ASC
                """,
                (user_id,),
            )
            plants = cur.fetchall()

            cur.execute(
                """
                SELECT plant_id, care_type, MAX(care_date) AS last_date
                FROM care_logs
                WHERE user_id = %s
                GROUP BY plant_id, care_type
                """,
                (user_id,),
            )
            latest_rows = cur.fetchall()

        latest_map = {(r["plant_id"], r["care_type"]): r["last_date"] for r in latest_rows}
        schedules, counts = build_care_schedules(plants, latest_map)
        return plants, schedules, counts

    # ------------------------------------------------------------------
    # Health Check (DomCloud)
    # ------------------------------------------------------------------
    @app.route("/health")
    def health():
        try:
            with db_cursor() as cur:
                cur.execute("SELECT 1 AS ok")
                cur.fetchone()
            return jsonify({"status": "ok", "db": "connected"}), 200
        except Exception as exc:
            return jsonify({"status": "error", "db": str(exc)}), 500

    # ------------------------------------------------------------------
    # Auth Routes
    # ------------------------------------------------------------------
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if get_current_user():
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""

            if not email or not password:
                flash("Email dan password wajib diisi.", "error")
                return render_template("auth/login.html", email=email)

            with db_cursor() as cur:
                cur.execute(
                    "SELECT id, name, email, password_hash FROM users WHERE email = %s",
                    (email,),
                )
                user = cur.fetchone()

            if not user or not check_password_hash(user["password_hash"], password):
                flash("Email atau password salah.", "error")
                return render_template("auth/login.html", email=email)

            session.clear()
            session.permanent = True
            session["user_id"] = user["id"]
            flash(f"Selamat datang kembali, {user['name']}!", "success")

            next_url = request.args.get("next") or request.form.get("next")
            if _is_safe_next(next_url):
                return redirect(next_url)
            return redirect(url_for("dashboard"))

        return render_template("auth/login.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if get_current_user():
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            name = (request.form.get("name") or "").strip()
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""
            confirm_password = request.form.get("confirm_password") or ""

            if len(name) < 2:
                flash("Nama lengkap minimal 2 karakter.", "error")
                return render_template("auth/register.html", name=name, email=email)

            if "@" not in email or "." not in email:
                flash("Masukkan alamat email yang valid.", "error")
                return render_template("auth/register.html", name=name, email=email)

            if len(password) < 6:
                flash("Password minimal 6 karakter.", "error")
                return render_template("auth/register.html", name=name, email=email)

            if password != confirm_password:
                flash("Konfirmasi password tidak cocok.", "error")
                return render_template("auth/register.html", name=name, email=email)

            with db_cursor() as cur:
                cur.execute("SELECT id FROM users WHERE email = %s", (email,))
                if cur.fetchone():
                    flash("Email sudah terdaftar. Silakan login.", "error")
                    return render_template("auth/register.html", name=name, email=email)

            pw_hash = generate_password_hash(password)
            with db_cursor(commit=True) as cur:
                cur.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                    (name, email, pw_hash),
                )
                new_user_id = cur.lastrowid

            session.clear()
            session.permanent = True
            session["user_id"] = new_user_id
            flash("Akun berhasil dibuat! Selamat merawat tanamanmu.", "success")
            return redirect(url_for("dashboard"))

        return render_template("auth/register.html")

    @app.route("/logout", methods=["POST", "GET"])
    def logout():
        session.clear()
        flash("Anda telah keluar dari akun.", "info")
        return redirect(url_for("login"))

    # ------------------------------------------------------------------
    # Dashboard & Care Schedules
    # ------------------------------------------------------------------
    @app.route("/")
    @login_required
    def dashboard():
        user = get_current_user()
        plants, schedules, counts = _fetch_user_schedules(user["id"])

        status_filter = request.args.get("status", "all")
        care_filter = request.args.get("care_type", "all")

        filtered = schedules
        if status_filter == "actionable":
            filtered = [s for s in filtered if s["status"] in ("Overdue", "Due Today")]
        elif status_filter in ("Overdue", "Due Today", "Upcoming", "Unscheduled"):
            filtered = [s for s in filtered if s["status"] == status_filter]

        if care_filter in CARE_TYPE_NAMES:
            filtered = [s for s in filtered if s["care_type"] == care_filter]

        with db_cursor() as cur:
            cur.execute(
                """
                SELECT cl.id, cl.plant_id, cl.care_type, cl.care_date, cl.notes, p.name AS plant_name
                FROM care_logs cl
                JOIN plants p ON p.id = cl.plant_id
                WHERE cl.user_id = %s
                ORDER BY cl.care_date DESC, cl.id DESC
                LIMIT 6
                """,
                (user["id"],),
            )
            recent_care = cur.fetchall()

        return render_template(
            "dashboard.html",
            plants=plants,
            schedules=filtered,
            counts=counts,
            recent_care=recent_care,
            status_filter=status_filter,
            care_filter=care_filter,
        )

    @app.route("/api/schedules")
    @login_required
    def api_schedules():
        user = get_current_user()
        _, schedules, counts = _fetch_user_schedules(user["id"])
        status_filter = request.args.get("status", "all")
        care_filter = request.args.get("care_type", "all")

        if status_filter == "actionable":
            schedules = [s for s in schedules if s["status"] in ("Overdue", "Due Today")]
        elif status_filter in ("Overdue", "Due Today", "Upcoming", "Unscheduled"):
            schedules = [s for s in schedules if s["status"] == status_filter]

        if care_filter in CARE_TYPE_NAMES:
            schedules = [s for s in schedules if s["care_type"] == care_filter]

        return jsonify({"ok": True, "schedules": schedules, "counts": counts})

    @app.route("/api/care/complete", methods=["POST"])
    @login_required
    def api_care_complete():
        user = get_current_user()
        data = request.get_json(silent=True) or request.form
        plant_id = _parse_pos_int(data.get("plant_id"))
        care_type = (data.get("care_type") or "").strip()
        notes = (data.get("notes") or "").strip() or None
        care_date = _parse_date_or_today(data.get("care_date"))

        if not plant_id or care_type not in CARE_TYPE_NAMES:
            return jsonify({"ok": False, "error": "Data perawatan tidak valid."}), 400

        with db_cursor() as cur:
            cur.execute(
                "SELECT id, name FROM plants WHERE id = %s AND user_id = %s",
                (plant_id, user["id"]),
            )
            plant = cur.fetchone()

        if not plant:
            return jsonify({"ok": False, "error": "Tanaman tidak ditemukan."}), 404

        with db_cursor(commit=True) as cur:
            cur.execute(
                """
                INSERT INTO care_logs (plant_id, user_id, care_type, care_date, notes)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (plant_id, user["id"], care_type, care_date.isoformat(), notes),
            )

        _, schedules, counts = _fetch_user_schedules(user["id"])
        updated_item = next(
            (s for s in schedules if s["plant_id"] == plant_id and s["care_type"] == care_type),
            None,
        )
        return jsonify(
            {
                "ok": True,
                "message": f"{care_type} untuk {plant['name']} berhasil dicatat!",
                "updated_item": updated_item,
                "counts": counts,
                "schedules": schedules,
            }
        )

    @app.route("/care/complete", methods=["POST"])
    @login_required
    def care_complete_form():
        user = get_current_user()
        plant_id = _parse_pos_int(request.form.get("plant_id"))
        care_type = (request.form.get("care_type") or "").strip()
        notes = (request.form.get("notes") or "").strip() or None
        care_date = _parse_date_or_today(request.form.get("care_date"))

        if not plant_id or care_type not in CARE_TYPE_NAMES:
            flash("Jenis perawatan atau tanaman tidak valid.", "error")
            return redirect(request.referrer or url_for("dashboard"))

        with db_cursor() as cur:
            cur.execute(
                "SELECT id, name FROM plants WHERE id = %s AND user_id = %s",
                (plant_id, user["id"]),
            )
            plant = cur.fetchone()

        if not plant:
            flash("Tanaman tidak ditemukan.", "error")
            return redirect(url_for("dashboard"))

        with db_cursor(commit=True) as cur:
            cur.execute(
                """
                INSERT INTO care_logs (plant_id, user_id, care_type, care_date, notes)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (plant_id, user["id"], care_type, care_date.isoformat(), notes),
            )

        flash(f"{care_type} untuk {plant['name']} dicatat!", "success")
        return redirect(request.referrer or url_for("dashboard"))

    # ------------------------------------------------------------------
    # Plants Catalog & CRUD
    # ------------------------------------------------------------------
    @app.route("/plants")
    @login_required
    def plants_list():
        user = get_current_user()
        plants, schedules, counts = _fetch_user_schedules(user["id"])

        q = (request.args.get("q") or "").strip().lower()
        category = (request.args.get("category") or "all").strip()

        # Map nearest actionable care per plant
        plant_next_care = {}
        for item in schedules:
            pid = item["plant_id"]
            if pid not in plant_next_care and item["status"] != "Unscheduled":
                plant_next_care[pid] = item

        filtered_plants = []
        for p in plants:
            if category != "all" and p["category"] != category:
                continue
            if q and q not in p["name"].lower() and q not in (p.get("species") or "").lower():
                continue
            p["next_care"] = plant_next_care.get(p["id"])
            filtered_plants.append(p)

        return render_template(
            "plants.html",
            plants=filtered_plants,
            total_plants=len(plants),
            counts=counts,
            search_q=request.args.get("q", ""),
            selected_category=category,
        )

    @app.route("/plants/create", methods=["POST"])
    @login_required
    def plant_create():
        user = get_current_user()
        name = (request.form.get("name") or "").strip()
        if not name:
            flash("Nama tanaman wajib diisi.", "error")
            return redirect(request.referrer or url_for("plants_list"))

        species = (request.form.get("species") or "").strip() or None
        category = (request.form.get("category") or "Foliage").strip()
        if category not in PLANT_CATEGORIES:
            category = "Foliage"

        light_need = (request.form.get("light_need") or "Cahaya Tidak Langsung").strip()
        humidity_need = (request.form.get("humidity_need") or "Sedang (40-70%)").strip()
        water_interval = _parse_pos_int(request.form.get("water_interval_days"))
        fertilize_interval = _parse_pos_int(request.form.get("fertilize_interval_days"))
        repot_interval = _parse_pos_int(request.form.get("repot_interval_days"))
        prune_interval = _parse_pos_int(request.form.get("prune_interval_days"))
        soil_condition = (request.form.get("soil_condition") or "").strip() or None
        notes = (request.form.get("notes") or "").strip() or None

        cover_image = None
        photo_file = request.files.get("cover_image")
        if photo_file and photo_file.filename:
            try:
                cover_image = save_compressed_photo(
                    photo_file, UPLOAD_DIR, max_bytes=MAX_UPLOAD_MB * 1024 * 1024
                )
            except ValueError as err:
                flash(str(err), "error")
                return redirect(request.referrer or url_for("plants_list"))

        with db_cursor(commit=True) as cur:
            cur.execute(
                """
                INSERT INTO plants (
                    user_id, name, species, category, light_need, humidity_need,
                    water_interval_days, fertilize_interval_days, repot_interval_days,
                    prune_interval_days, soil_condition, notes, cover_image
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    user["id"],
                    name,
                    species,
                    category,
                    light_need,
                    humidity_need,
                    water_interval,
                    fertilize_interval,
                    repot_interval,
                    prune_interval,
                    soil_condition,
                    notes,
                    cover_image,
                ),
            )
            new_id = cur.lastrowid

        flash(f"Tanaman '{name}' berhasil ditambahkan!", "success")
        return redirect(url_for("plant_detail", plant_id=new_id))

    @app.route("/plants/<int:plant_id>")
    @login_required
    def plant_detail(plant_id):
        user = get_current_user()
        with db_cursor() as cur:
            cur.execute(
                "SELECT * FROM plants WHERE id = %s AND user_id = %s",
                (plant_id, user["id"]),
            )
            plant = cur.fetchone()

            if not plant:
                flash("Tanaman tidak ditemukan.", "error")
                return redirect(url_for("plants_list"))

            cur.execute(
                """
                SELECT plant_id, care_type, MAX(care_date) AS last_date
                FROM care_logs
                WHERE plant_id = %s AND user_id = %s
                GROUP BY plant_id, care_type
                """,
                (plant_id, user["id"]),
            )
            latest_rows = cur.fetchall()

            cur.execute(
                """
                SELECT id, care_type, care_date, notes, created_at
                FROM care_logs
                WHERE plant_id = %s AND user_id = %s
                ORDER BY care_date DESC, id DESC
                LIMIT 50
                """,
                (plant_id, user["id"]),
            )
            care_history = cur.fetchall()

            cur.execute(
                """
                SELECT id, log_date, height_cm, ph_level, ppm_level, milestone_note, photo_path, created_at
                FROM growth_logs
                WHERE plant_id = %s AND user_id = %s
                ORDER BY log_date DESC, id DESC
                LIMIT 50
                """,
                (plant_id, user["id"]),
            )
            growth_logs = cur.fetchall()

        latest_map = {(r["plant_id"], r["care_type"]): r["last_date"] for r in latest_rows}
        plant_schedules, _ = build_care_schedules([plant], latest_map)

        # Build parameter history (entries with pH, PPM, or height)
        param_logs = [
            g for g in growth_logs
            if g["ph_level"] is not None or g["ppm_level"] is not None or g["height_cm"] is not None
        ]

        return render_template(
            "plant_detail.html",
            plant=plant,
            schedules=plant_schedules,
            care_history=care_history,
            growth_logs=growth_logs,
            param_logs=param_logs,
        )

    @app.route("/plants/<int:plant_id>/edit", methods=["POST"])
    @login_required
    def plant_edit(plant_id):
        user = get_current_user()
        with db_cursor() as cur:
            cur.execute(
                "SELECT id, cover_image FROM plants WHERE id = %s AND user_id = %s",
                (plant_id, user["id"]),
            )
            existing = cur.fetchone()

        if not existing:
            flash("Tanaman tidak ditemukan.", "error")
            return redirect(url_for("plants_list"))

        name = (request.form.get("name") or "").strip()
        if not name:
            flash("Nama tanaman tidak boleh kosong.", "error")
            return redirect(url_for("plant_detail", plant_id=plant_id))

        species = (request.form.get("species") or "").strip() or None
        category = (request.form.get("category") or "Foliage").strip()
        if category not in PLANT_CATEGORIES:
            category = "Foliage"

        light_need = (request.form.get("light_need") or "Cahaya Tidak Langsung").strip()
        humidity_need = (request.form.get("humidity_need") or "Sedang (40-70%)").strip()
        water_interval = _parse_pos_int(request.form.get("water_interval_days"))
        fertilize_interval = _parse_pos_int(request.form.get("fertilize_interval_days"))
        repot_interval = _parse_pos_int(request.form.get("repot_interval_days"))
        prune_interval = _parse_pos_int(request.form.get("prune_interval_days"))
        soil_condition = (request.form.get("soil_condition") or "").strip() or None
        notes = (request.form.get("notes") or "").strip() or None

        cover_image = existing["cover_image"]
        photo_file = request.files.get("cover_image")
        if photo_file and photo_file.filename:
            try:
                new_cover = save_compressed_photo(
                    photo_file, UPLOAD_DIR, max_bytes=MAX_UPLOAD_MB * 1024 * 1024
                )
                if existing["cover_image"]:
                    delete_upload_file(STATIC_DIR, existing["cover_image"])
                cover_image = new_cover
            except ValueError as err:
                flash(str(err), "error")
                return redirect(url_for("plant_detail", plant_id=plant_id))

        with db_cursor(commit=True) as cur:
            cur.execute(
                """
                UPDATE plants
                SET name = %s, species = %s, category = %s, light_need = %s,
                    humidity_need = %s, water_interval_days = %s,
                    fertilize_interval_days = %s, repot_interval_days = %s,
                    prune_interval_days = %s, soil_condition = %s, notes = %s,
                    cover_image = %s
                WHERE id = %s AND user_id = %s
                """,
                (
                    name,
                    species,
                    category,
                    light_need,
                    humidity_need,
                    water_interval,
                    fertilize_interval,
                    repot_interval,
                    prune_interval,
                    soil_condition,
                    notes,
                    cover_image,
                    plant_id,
                    user["id"],
                ),
            )

        flash("Profil tanaman berhasil diperbarui.", "success")
        return redirect(url_for("plant_detail", plant_id=plant_id))

    @app.route("/plants/<int:plant_id>/delete", methods=["POST"])
    @login_required
    def plant_delete(plant_id):
        user = get_current_user()
        with db_cursor() as cur:
            cur.execute(
                "SELECT id, name, cover_image FROM plants WHERE id = %s AND user_id = %s",
                (plant_id, user["id"]),
            )
            plant = cur.fetchone()
            if not plant:
                flash("Tanaman tidak ditemukan.", "error")
                return redirect(url_for("plants_list"))

            cur.execute(
                "SELECT photo_path FROM growth_logs WHERE plant_id = %s AND user_id = %s AND photo_path IS NOT NULL",
                (plant_id, user["id"]),
            )
            photos = [r["photo_path"] for r in cur.fetchall()]

        with db_cursor(commit=True) as cur:
            cur.execute(
                "DELETE FROM plants WHERE id = %s AND user_id = %s",
                (plant_id, user["id"]),
            )

        if plant.get("cover_image"):
            delete_upload_file(STATIC_DIR, plant["cover_image"])
        for path in photos:
            delete_upload_file(STATIC_DIR, path)

        flash(f"Tanaman '{plant['name']}' telah dihapus.", "info")
        return redirect(url_for("plants_list"))

    # ------------------------------------------------------------------
    # Growth Journal & Hydroponic Parameters
    # ------------------------------------------------------------------
    @app.route("/journal")
    @login_required
    def journal():
        user = get_current_user()
        selected_plant = _parse_pos_int(request.args.get("plant_id"))
        only_params = request.args.get("params") == "1"

        with db_cursor() as cur:
            cur.execute(
                "SELECT id, name, category, soil_condition FROM plants WHERE user_id = %s ORDER BY name ASC",
                (user["id"],),
            )
            plants = cur.fetchall()

            sql = """
                SELECT g.id, g.plant_id, g.log_date, g.height_cm, g.ph_level,
                       g.ppm_level, g.milestone_note, g.photo_path, g.created_at,
                       p.name AS plant_name, p.category AS plant_category, p.soil_condition
                FROM growth_logs g
                JOIN plants p ON p.id = g.plant_id
                WHERE g.user_id = %s
            """
            params = [user["id"]]
            if selected_plant:
                sql += " AND g.plant_id = %s"
                params.append(selected_plant)
            if only_params:
                sql += " AND (g.ph_level IS NOT NULL OR g.ppm_level IS NOT NULL)"
            sql += " ORDER BY g.log_date DESC, g.id DESC LIMIT 60"

            cur.execute(sql, tuple(params))
            logs = cur.fetchall()

        return render_template(
            "journal.html",
            plants=plants,
            logs=logs,
            selected_plant=selected_plant,
            only_params=only_params,
        )

    @app.route("/growth/create", methods=["POST"])
    @login_required
    def growth_create():
        user = get_current_user()
        plant_id = _parse_pos_int(request.form.get("plant_id"))
        if not plant_id:
            flash("Pilih tanaman terlebih dahulu.", "error")
            return redirect(request.referrer or url_for("journal"))

        with db_cursor() as cur:
            cur.execute(
                "SELECT id, name FROM plants WHERE id = %s AND user_id = %s",
                (plant_id, user["id"]),
            )
            plant = cur.fetchone()

        if not plant:
            flash("Tanaman tidak ditemukan.", "error")
            return redirect(url_for("journal"))

        log_date = _parse_date_or_today(request.form.get("log_date"))
        height_cm = _parse_float(request.form.get("height_cm"), 0.0, 9999.0)
        ph_level = _parse_float(request.form.get("ph_level"), 0.0, 14.0)
        ppm_level = _parse_pos_int(request.form.get("ppm_level"))
        milestone_note = (request.form.get("milestone_note") or "").strip() or None

        photo_path = None
        photo_file = request.files.get("photo")
        if photo_file and photo_file.filename:
            try:
                photo_path = save_compressed_photo(
                    photo_file, UPLOAD_DIR, max_bytes=MAX_UPLOAD_MB * 1024 * 1024
                )
            except ValueError as err:
                flash(str(err), "error")
                return redirect(request.referrer or url_for("plant_detail", plant_id=plant_id))

        if not any([height_cm, ph_level, ppm_level, milestone_note, photo_path]):
            flash("Isi minimal satu data progres (foto, tinggi, parameter, atau catatan).", "error")
            return redirect(request.referrer or url_for("plant_detail", plant_id=plant_id))

        with db_cursor(commit=True) as cur:
            cur.execute(
                """
                INSERT INTO growth_logs (
                    plant_id, user_id, log_date, height_cm, ph_level,
                    ppm_level, milestone_note, photo_path
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    plant_id,
                    user["id"],
                    log_date.isoformat(),
                    height_cm,
                    ph_level,
                    ppm_level,
                    milestone_note,
                    photo_path,
                ),
            )

        flash(f"Log pertumbuhan '{plant['name']}' berhasil disimpan!", "success")
        return redirect(request.referrer or url_for("plant_detail", plant_id=plant_id))

    @app.route("/growth/<int:log_id>/delete", methods=["POST"])
    @login_required
    def growth_delete(log_id):
        user = get_current_user()
        with db_cursor() as cur:
            cur.execute(
                "SELECT id, photo_path FROM growth_logs WHERE id = %s AND user_id = %s",
                (log_id, user["id"]),
            )
            log = cur.fetchone()

        if not log:
            flash("Log tidak ditemukan.", "error")
            return redirect(request.referrer or url_for("journal"))

        with db_cursor(commit=True) as cur:
            cur.execute(
                "DELETE FROM growth_logs WHERE id = %s AND user_id = %s",
                (log_id, user["id"]),
            )

        if log.get("photo_path"):
            delete_upload_file(STATIC_DIR, log["photo_path"])

        flash("Log pertumbuhan dihapus.", "info")
        return redirect(request.referrer or url_for("journal"))

    # ------------------------------------------------------------------
    # Error Handlers
    # ------------------------------------------------------------------
    @app.errorhandler(404)
    def not_found(_err):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def file_too_large(_err):
        flash(f"Ukuran file terlalu besar. Maksimal {MAX_UPLOAD_MB} MB.", "error")
        return redirect(request.referrer or url_for("dashboard"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")
