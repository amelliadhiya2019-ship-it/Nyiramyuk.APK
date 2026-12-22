import os
import shutil
import sys
import uuid
from datetime import date, timedelta
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageOps, ImageTk

import db
from export_excel import export_to_excel

# Warna dari nyiramyuk_design_system.md
BG = "#F4F6F8"
SURFACE = "#FFFFFF"
SURFACE_LOW = "#EDF1F4"
BORDER = "#D5DDE2"
TEXT = "#18201C"
TEXT_MUTED = "#4A5550"
SAGE = "#4E8D68"
SAGE_TINT = "#E6F0EA"
ON_SAGE_TINT = "#1D4630"
PRIMARY = "#286746"
WARN_BG = "#FEF3C7"
WARN_FG = "#78350F"
OK_BG = "#DCFCE7"
OK_FG = "#14532D"
DANGER = "#BA1A1A"

CATEGORIES = ("Buah", "Bunga", "Hidroponik")
ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".webp"}


def get_base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = get_base_dir()


def copy_image_to_uploads(src_path, subfolder):
    """Salin gambar ke uploads/<subfolder>/ dan kembalikan path relatif."""
    if not src_path or not os.path.isfile(src_path):
        return None
    ext = os.path.splitext(src_path)[1].lower()
    if ext not in ALLOWED_EXT:
        raise ValueError("Format foto harus PNG, JPG, JPEG, atau WebP.")
    target_dir = os.path.join(BASE_DIR, "uploads", subfolder)
    os.makedirs(target_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex[:12]}{ext}"
    shutil.copy2(src_path, os.path.join(target_dir, filename))
    return f"uploads/{subfolder}/{filename}"


def delete_upload_file(rel_path):
    if not rel_path or os.path.basename(rel_path).startswith("sample_"):
        return
    full_path = os.path.join(BASE_DIR, rel_path.replace("/", os.sep))
    if os.path.isfile(full_path):
        try:
            os.remove(full_path)
        except OSError:
            pass


def fmt_date(val):
    if not val:
        return "-"
    if hasattr(val, "strftime"):
        return val.strftime("%d %b %Y")
    return str(val)


def fmt_rel(val):
    if not val:
        return "Belum pernah"
    diff = (date.today() - val).days
    if diff == 0:
        return "Hari ini"
    if diff == 1:
        return "Kemarin"
    if diff > 1:
        return f"{diff} hari lalu"
    return fmt_date(val)


class NyiramYukApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("NyiramYuk — Catatan Perawatan Tanaman")
        self.geometry("1120x700")
        self.minsize(920, 600)
        self.configure(bg=BG)

        self.plants = []
        self.selected_plant_id = None
        self.active_filter = "Semua"
        self.search_var = tk.StringVar()
        self.log_photo_src = None
        self._img_cache = []

        self._setup_styles()
        self._build_ui()
        self.refresh_data()

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=SURFACE)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background=BG, foreground=TEXT_MUTED, font=("Segoe UI", 9))

    def _load_thumb(self, rel_path, size=(72, 72)):
        if not rel_path:
            return None
        full_path = os.path.join(BASE_DIR, rel_path.replace("/", os.sep))
        if not os.path.isfile(full_path):
            return None
        try:
            with Image.open(full_path) as img:
                fitted = ImageOps.fit(img.convert("RGB"), size, Image.Resampling.LANCZOS)
                tk_img = ImageTk.PhotoImage(fitted)
                self._img_cache.append(tk_img)
                return tk_img
        except Exception:
            return None

    def _build_ui(self):
        # Header
        header = tk.Frame(self, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)
        header.pack(fill="x", side="top")

        h_inner = tk.Frame(header, bg=SURFACE, padx=18, pady=12)
        h_inner.pack(fill="x")

        brand_box = tk.Frame(h_inner, bg=SURFACE)
        brand_box.pack(side="left")
        tk.Label(
            brand_box, text="NyiramYuk", bg=SURFACE, fg=PRIMARY,
            font=("Segoe UI", 16, "bold")
        ).pack(anchor="w")
        tk.Label(
            brand_box, text="Catatan Perawatan Tanaman & Pertumbuhan",
            bg=SURFACE, fg=TEXT_MUTED, font=("Segoe UI", 9)
        ).pack(anchor="w")

        actions = tk.Frame(h_inner, bg=SURFACE)
        actions.pack(side="right")

        self.lbl_summary = tk.Label(
            actions, text="", bg=SAGE_TINT, fg=ON_SAGE_TINT,
            font=("Segoe UI", 9, "bold"), padx=10, pady=6
        )
        self.lbl_summary.pack(side="left", padx=(0, 10))

        tk.Button(
            actions, text="Export Excel (.xlsx)", command=self.on_export_excel,
            bg=SURFACE, fg=TEXT, relief="solid", bd=1, padx=12, pady=6,
            font=("Segoe UI", 9, "bold"), cursor="hand2"
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            actions, text="+ Tambah Tanaman", command=self.open_add_plant_modal,
            bg=PRIMARY, fg="#FFFFFF", relief="flat", padx=14, pady=7,
            font=("Segoe UI", 9, "bold"), cursor="hand2"
        ).pack(side="left")

        # Search & Filter Toolbar
        toolbar = tk.Frame(self, bg=BG, padx=18, pady=10)
        toolbar.pack(fill="x")

        search_entry = tk.Entry(
            toolbar, textvariable=self.search_var, width=32,
            bg=SURFACE, fg=TEXT, relief="solid", bd=1, font=("Segoe UI", 10)
        )
        search_entry.pack(side="left", ipady=4)
        search_entry.bind("<KeyRelease>", lambda _e: self.render_plant_list())

        tk.Label(toolbar, text="Cari:", bg=BG, fg=TEXT_MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(10, 4))
        self.filter_buttons = {}
        for label in ("Semua", "Perlu Siram", "Buah", "Bunga", "Hidroponik"):
            btn = tk.Button(
                toolbar, text=label, relief="solid", bd=1, padx=10, pady=4,
                font=("Segoe UI", 9, "bold"), cursor="hand2",
                command=lambda f=label: self.set_filter(f)
            )
            btn.pack(side="left", padx=3)
            self.filter_buttons[label] = btn
        self._update_filter_buttons()

        # Body Split: Left (Plant List) + Right (Detail & Growth Log)
        body = tk.Frame(self, bg=BG, padx=18, pady=4)
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=5, minsize=400)
        body.grid_columnconfigure(1, weight=6, minsize=460)
        body.grid_rowconfigure(0, weight=1)

        # Left Scrollable Canvas
        left_wrap = tk.Frame(body, bg=BG)
        left_wrap.grid(row=0, column=0, sticky="nsew", padx=(0, 12), pady=(0, 14))

        self.list_canvas = tk.Canvas(left_wrap, bg=BG, highlightthickness=0)
        list_scroll = ttk.Scrollbar(left_wrap, orient="vertical", command=self.list_canvas.yview)
        self.list_frame = tk.Frame(self.list_canvas, bg=BG)
        self.list_frame.bind(
            "<Configure>",
            lambda _e: self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all"))
        )
        self.list_window = self.list_canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        self.list_canvas.bind(
            "<Configure>",
            lambda e: self.list_canvas.itemconfigure(self.list_window, width=e.width)
        )
        self.list_canvas.configure(yscrollcommand=list_scroll.set)
        self.list_canvas.pack(side="left", fill="both", expand=True)
        list_scroll.pack(side="right", fill="y")

        # Right Scrollable Detail Panel
        right_wrap = tk.Frame(body, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)
        right_wrap.grid(row=0, column=1, sticky="nsew", pady=(0, 14))

        self.detail_canvas = tk.Canvas(right_wrap, bg=SURFACE, highlightthickness=0)
        detail_scroll = ttk.Scrollbar(right_wrap, orient="vertical", command=self.detail_canvas.yview)
        self.detail_frame = tk.Frame(self.detail_canvas, bg=SURFACE, padx=16, pady=14)
        self.detail_frame.bind(
            "<Configure>",
            lambda _e: self.detail_canvas.configure(scrollregion=self.detail_canvas.bbox("all"))
        )
        self.detail_window = self.detail_canvas.create_window((0, 0), window=self.detail_frame, anchor="nw")
        self.detail_canvas.bind(
            "<Configure>",
            lambda e: self.detail_canvas.itemconfigure(self.detail_window, width=e.width)
        )
        self.detail_canvas.configure(yscrollcommand=detail_scroll.set)
        self.detail_canvas.pack(side="left", fill="both", expand=True)
        detail_scroll.pack(side="right", fill="y")

    def _update_filter_buttons(self):
        for name, btn in self.filter_buttons.items():
            if name == self.active_filter:
                btn.configure(bg=PRIMARY, fg="#FFFFFF")
            elif name == "Perlu Siram":
                btn.configure(bg=WARN_BG, fg=WARN_FG)
            else:
                btn.configure(bg=SURFACE, fg=TEXT_MUTED)

    def set_filter(self, label):
        self.active_filter = label
        self._update_filter_buttons()
        self.render_plant_list()

    def refresh_data(self):
        try:
            self.plants = db.query_all("SELECT * FROM plants ORDER BY id DESC")
        except Exception as exc:
            messagebox.showerror(
                "Koneksi MySQL Gagal",
                f"Pastikan MySQL Laragon berjalan dan database 'db_nyiramyuk' sudah diimport.\n\nDetail: {exc}"
            )
            self.plants = []

        today = date.today()
        need_water = sum(
            1 for p in self.plants
            if p["jadwal_siram_berikutnya"] is None or p["jadwal_siram_berikutnya"] <= today
        )
        healthy = len(self.plants) - need_water
        self.lbl_summary.configure(
            text=f"Total: {len(self.plants)}  |  Perlu Siram: {need_water}  |  Terawat: {healthy}"
        )

        if self.plants and not any(p["id"] == self.selected_plant_id for p in self.plants):
            self.selected_plant_id = self.plants[0]["id"]
        elif not self.plants:
            self.selected_plant_id = None

        self.render_plant_list()
        self.render_detail()

    def _filtered_plants(self):
        today = date.today()
        q = self.search_var.get().strip().lower()
        res = []
        for p in self.plants:
            if q and q not in p["nama_tanaman"].lower() and q not in p["kategori"].lower():
                continue
            if self.active_filter == "Perlu Siram":
                nw = p["jadwal_siram_berikutnya"]
                if nw is not None and nw > today:
                    continue
            elif self.active_filter in CATEGORIES and p["kategori"] != self.active_filter:
                continue
            res.append(p)
        return res

    def render_plant_list(self):
        for w in self.list_frame.winfo_children():
            w.destroy()
        self._img_cache.clear()

        items = self._filtered_plants()
        if not items:
            tk.Label(
                self.list_frame, text="Belum ada tanaman yang cocok.",
                bg=BG, fg=TEXT_MUTED, font=("Segoe UI", 10), pady=24
            ).pack()
            return

        today = date.today()
        for p in items:
            is_selected = p["id"] == self.selected_plant_id
            border_color = SAGE if is_selected else BORDER
            card = tk.Frame(
                self.list_frame, bg=SURFACE, highlightbackground=border_color,
                highlightthickness=2 if is_selected else 1, padx=12, pady=10
            )
            card.pack(fill="x", pady=(0, 8))

            top = tk.Frame(card, bg=SURFACE)
            top.pack(fill="x")

            thumb = self._load_thumb(p.get("photo_path"), (68, 68))
            if thumb:
                lbl_img = tk.Label(top, image=thumb, bg=SURFACE_LOW, bd=0)
            else:
                lbl_img = tk.Label(
                    top, text="Foto\n(-)", width=9, height=4,
                    bg=SURFACE_LOW, fg=SAGE, font=("Segoe UI", 8, "bold")
                )
            lbl_img.pack(side="left", padx=(0, 10))
            lbl_img.bind("<Button-1>", lambda _e, pid=p["id"]: self.select_plant(pid))

            info = tk.Frame(top, bg=SURFACE)
            info.pack(side="left", fill="both", expand=True)

            title_row = tk.Frame(info, bg=SURFACE)
            title_row.pack(fill="x")
            lbl_name = tk.Label(
                title_row, text=p["nama_tanaman"], bg=SURFACE, fg=TEXT,
                font=("Segoe UI", 11, "bold"), cursor="hand2"
            )
            lbl_name.pack(side="left")
            lbl_name.bind("<Button-1>", lambda _e, pid=p["id"]: self.select_plant(pid))

            due_water = p["jadwal_siram_berikutnya"] is None or p["jadwal_siram_berikutnya"] <= today
            due_fert = p["jadwal_pupuk_berikutnya"] is None or p["jadwal_pupuk_berikutnya"] <= today
            if due_water:
                st_text, st_bg, st_fg = "Perlu Disiram", WARN_BG, WARN_FG
            elif due_fert:
                st_text, st_bg, st_fg = "Perlu Dipupuk", WARN_BG, WARN_FG
            else:
                st_text, st_bg, st_fg = "Terawat", OK_BG, OK_FG

            tk.Label(
                title_row, text=st_text, bg=st_bg, fg=st_fg,
                font=("Segoe UI", 8, "bold"), padx=7, pady=2
            ).pack(side="right")

            tk.Label(
                info,
                text=f"{p['kategori']}  •  Siram: {fmt_rel(p['terakhir_disiram'])}  •  Pupuk: {fmt_rel(p['terakhir_dipupuk'])}",
                bg=SURFACE, fg=TEXT_MUTED, font=("Segoe UI", 8)
            ).pack(anchor="w", pady=(2, 6))

            btn_row = tk.Frame(info, bg=SURFACE)
            btn_row.pack(fill="x")
            tk.Button(
                btn_row, text="Sudah Disiram",
                command=lambda pid=p["id"]: self.quick_water(pid),
                bg=PRIMARY, fg="#FFFFFF", relief="flat", padx=8, pady=3,
                font=("Segoe UI", 8, "bold"), cursor="hand2"
            ).pack(side="left", padx=(0, 6))
            tk.Button(
                btn_row, text="Sudah Dipupuk",
                command=lambda pid=p["id"]: self.quick_fertilize(pid),
                bg=SAGE_TINT, fg=ON_SAGE_TINT, relief="flat", padx=8, pady=3,
                font=("Segoe UI", 8, "bold"), cursor="hand2"
            ).pack(side="left", padx=(0, 6))
            tk.Button(
                btn_row, text="Detail",
                command=lambda pid=p["id"]: self.select_plant(pid),
                bg=SURFACE, fg=TEXT_MUTED, relief="solid", bd=1, padx=8, pady=2,
                font=("Segoe UI", 8), cursor="hand2"
            ).pack(side="right")

    def select_plant(self, plant_id):
        self.selected_plant_id = plant_id
        self.render_plant_list()
        self.render_detail()

    def quick_water(self, plant_id):
        plant = next((p for p in self.plants if p["id"] == plant_id), None)
        if not plant:
            return
        today = date.today()
        next_w = today + timedelta(days=plant["interval_siram_hari"])
        db.execute(
            "UPDATE plants SET terakhir_disiram = %s, jadwal_siram_berikutnya = %s WHERE id = %s",
            (today, next_w, plant_id),
        )
        self.refresh_data()

    def quick_fertilize(self, plant_id):
        plant = next((p for p in self.plants if p["id"] == plant_id), None)
        if not plant:
            return
        today = date.today()
        next_f = today + timedelta(days=plant["interval_pupuk_hari"])
        db.execute(
            "UPDATE plants SET terakhir_dipupuk = %s, jadwal_pupuk_berikutnya = %s WHERE id = %s",
            (today, next_f, plant_id),
        )
        self.refresh_data()

    def render_detail(self):
        for w in self.detail_frame.winfo_children():
            w.destroy()

        plant = next((p for p in self.plants if p["id"] == self.selected_plant_id), None)
        if not plant:
            tk.Label(
                self.detail_frame,
                text="Pilih tanaman di sebelah kiri atau klik '+ Tambah Tanaman'.",
                bg=SURFACE, fg=TEXT_MUTED, font=("Segoe UI", 10), pady=40
            ).pack()
            return

        # Hero header
        hero = tk.Frame(self.detail_frame, bg=SURFACE)
        hero.pack(fill="x", pady=(0, 10))

        hero_img = self._load_thumb(plant.get("photo_path"), (140, 110))
        if hero_img:
            tk.Label(hero, image=hero_img, bg=SURFACE_LOW).pack(side="left", padx=(0, 14))
        else:
            tk.Label(
                hero, text="Belum ada foto", width=18, height=6,
                bg=SURFACE_LOW, fg=SAGE, font=("Segoe UI", 9, "bold")
            ).pack(side="left", padx=(0, 14))

        meta = tk.Frame(hero, bg=SURFACE)
        meta.pack(side="left", fill="both", expand=True)
        tk.Label(
            meta, text=plant["nama_tanaman"], bg=SURFACE, fg=TEXT,
            font=("Segoe UI", 15, "bold")
        ).pack(anchor="w")
        tk.Label(
            meta, text=plant["kategori"], bg=SAGE_TINT, fg=ON_SAGE_TINT,
            font=("Segoe UI", 8, "bold"), padx=8, pady=2
        ).pack(anchor="w", pady=(3, 6))
        tk.Label(
            meta,
            text=f"Siram tiap {plant['interval_siram_hari']} hari (Berikutnya: {fmt_date(plant['jadwal_siram_berikutnya'])})\n"
                 f"Pupuk tiap {plant['interval_pupuk_hari']} hari (Berikutnya: {fmt_date(plant['jadwal_pupuk_berikutnya'])})",
            bg=SURFACE, fg=TEXT_MUTED, font=("Segoe UI", 9), justify="left"
        ).pack(anchor="w")

        if plant.get("deskripsi"):
            tk.Label(
                self.detail_frame, text=plant["deskripsi"], bg=SURFACE_LOW, fg=TEXT,
                font=("Segoe UI", 9), wraplength=470, justify="left", padx=10, pady=8
            ).pack(fill="x", pady=(0, 10))

        # Action bar
        act_bar = tk.Frame(self.detail_frame, bg=SURFACE)
        act_bar.pack(fill="x", pady=(0, 14))
        tk.Button(
            act_bar, text="Sudah Disiram", command=lambda: self.quick_water(plant["id"]),
            bg=PRIMARY, fg="#FFFFFF", relief="flat", padx=10, pady=5, font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            act_bar, text="Sudah Dipupuk", command=lambda: self.quick_fertilize(plant["id"]),
            bg=SAGE_TINT, fg=ON_SAGE_TINT, relief="flat", padx=10, pady=5, font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            act_bar, text="Hapus Tanaman", command=lambda: self.delete_plant(plant),
            bg=SURFACE, fg=DANGER, relief="solid", bd=1, padx=10, pady=4, font=("Segoe UI", 9, "bold")
        ).pack(side="right")

        # Form Catatan Pertumbuhan
        tk.Label(
            self.detail_frame, text="Tambah Catatan Pertumbuhan",
            bg=SURFACE, fg=TEXT, font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", pady=(4, 6))

        form = tk.Frame(
            self.detail_frame, bg=SURFACE_LOW,
            highlightbackground=BORDER, highlightthickness=1, padx=12, pady=10
        )
        form.pack(fill="x", pady=(0, 14))

        row1 = tk.Frame(form, bg=SURFACE_LOW)
        row1.pack(fill="x", pady=(0, 6))
        tk.Label(row1, text="Tanggal (YYYY-MM-DD):", bg=SURFACE_LOW, font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(row1, text="Tinggi cm (Opsional):", bg=SURFACE_LOW, font=("Segoe UI", 8, "bold")).grid(row=0, column=1, sticky="w", padx=8)
        tk.Label(row1, text="Jml Daun (Opsional):", bg=SURFACE_LOW, font=("Segoe UI", 8, "bold")).grid(row=0, column=2, sticky="w")

        self.ent_log_date = tk.Entry(row1, width=14, bg=SURFACE, relief="solid", bd=1)
        self.ent_log_date.insert(0, date.today().isoformat())
        self.ent_log_date.grid(row=1, column=0, sticky="w", pady=2)

        self.ent_height = tk.Entry(row1, width=14, bg=SURFACE, relief="solid", bd=1)
        self.ent_height.grid(row=1, column=1, sticky="w", padx=8, pady=2)

        self.ent_leaves = tk.Entry(row1, width=14, bg=SURFACE, relief="solid", bd=1)
        self.ent_leaves.grid(row=1, column=2, sticky="w", pady=2)

        tk.Label(form, text="Catatan Singkat:", bg=SURFACE_LOW, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(4, 2))
        self.txt_log_note = tk.Text(form, height=3, bg=SURFACE, relief="solid", bd=1, font=("Segoe UI", 9))
        self.txt_log_note.pack(fill="x", pady=(0, 8))

        self.log_photo_src = None
        photo_row = tk.Frame(form, bg=SURFACE_LOW)
        photo_row.pack(fill="x")
        self.lbl_log_photo = tk.Label(photo_row, text="Foto progres: (belum dipilih)", bg=SURFACE_LOW, fg=TEXT_MUTED, font=("Segoe UI", 8))
        self.lbl_log_photo.pack(side="left")

        tk.Button(
            photo_row, text="Simpan Catatan", command=lambda: self.save_growth_log(plant["id"]),
            bg=PRIMARY, fg="#FFFFFF", relief="flat", padx=12, pady=5, font=("Segoe UI", 9, "bold")
        ).pack(side="right")
        tk.Button(
            photo_row, text="Pilih Foto Progres", command=self.pick_log_photo,
            bg=SURFACE, fg=TEXT, relief="solid", bd=1, padx=8, pady=4, font=("Segoe UI", 8)
        ).pack(side="right", padx=(0, 8))

        # Riwayat Log
        logs = db.query_all(
            "SELECT * FROM growth_logs WHERE plant_id = %s ORDER BY tanggal_catat DESC, id DESC",
            (plant["id"],),
        )
        tk.Label(
            self.detail_frame, text=f"Riwayat Pertumbuhan ({len(logs)} catatan)",
            bg=SURFACE, fg=TEXT, font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", pady=(0, 6))

        if not logs:
            tk.Label(self.detail_frame, text="Belum ada catatan pertumbuhan.", bg=SURFACE, fg=TEXT_MUTED).pack(anchor="w")
            return

        for log in logs:
            item = tk.Frame(
                self.detail_frame, bg=SURFACE, highlightbackground=BORDER,
                highlightthickness=1, padx=10, pady=8
            )
            item.pack(fill="x", pady=(0, 6))

            hdr = tk.Frame(item, bg=SURFACE)
            hdr.pack(fill="x")
            badges = [fmt_date(log["tanggal_catat"])]
            if log.get("tinggi_cm") is not None:
                badges.append(f"Tinggi: {log['tinggi_cm']} cm")
            if log.get("jumlah_daun") is not None:
                badges.append(f"{log['jumlah_daun']} daun")
            tk.Label(hdr, text="  •  ".join(badges), bg=SURFACE, fg=PRIMARY, font=("Segoe UI", 8, "bold")).pack(side="left")
            tk.Button(
                hdr, text="Hapus", command=lambda lid=log["id"]: self.delete_log(lid),
                bg=SURFACE, fg=DANGER, relief="flat", font=("Segoe UI", 8), cursor="hand2"
            ).pack(side="right")

            tk.Label(
                item, text=log["catatan"], bg=SURFACE, fg=TEXT,
                font=("Segoe UI", 9), wraplength=460, justify="left"
            ).pack(anchor="w", pady=(4, 0))

            log_img = self._load_thumb(log.get("photo_path"), (180, 110))
            if log_img:
                tk.Label(item, image=log_img, bg=SURFACE_LOW).pack(anchor="w", pady=(6, 0))

    def pick_log_photo(self):
        path = filedialog.askopenfilename(
            title="Pilih Foto Progres",
            filetypes=[("Gambar", "*.png *.jpg *.jpeg *.webp")]
        )
        if path:
            self.log_photo_src = path
            self.lbl_log_photo.configure(text=f"Foto: {os.path.basename(path)}")

    def save_growth_log(self, plant_id):
        tanggal = self.ent_log_date.get().strip() or date.today().isoformat()
        height_raw = self.ent_height.get().strip()
        leaves_raw = self.ent_leaves.get().strip()
        catatan = self.txt_log_note.get("1.0", "end").strip()
        if not catatan:
            messagebox.showwarning("Validasi", "Catatan singkat wajib diisi.")
            return
        try:
            tinggi = float(height_raw) if height_raw else None
            daun = int(leaves_raw) if leaves_raw else None
            photo_rel = copy_image_to_uploads(self.log_photo_src, "logs") if self.log_photo_src else None
        except ValueError as exc:
            messagebox.showwarning("Input Tidak Valid", str(exc))
            return

        db.execute(
            """
            INSERT INTO growth_logs (plant_id, tanggal_catat, tinggi_cm, jumlah_daun, catatan, photo_path)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (plant_id, tanggal, tinggi, daun, catatan, photo_rel),
        )
        self.log_photo_src = None
        self.render_detail()

    def delete_log(self, log_id):
        if not messagebox.askyesno("Konfirmasi", "Hapus catatan pertumbuhan ini?"):
            return
        log = db.query_one("SELECT photo_path FROM growth_logs WHERE id = %s", (log_id,))
        if log:
            delete_upload_file(log.get("photo_path"))
            db.execute("DELETE FROM growth_logs WHERE id = %s", (log_id,))
        self.render_detail()

    def delete_plant(self, plant):
        if not messagebox.askyesno("Hapus Tanaman", f"Hapus '{plant['nama_tanaman']}' beserta semua catatannya?"):
            return
        logs = db.query_all("SELECT photo_path FROM growth_logs WHERE plant_id = %s", (plant["id"],))
        for log in logs:
            delete_upload_file(log.get("photo_path"))
        delete_upload_file(plant.get("photo_path"))
        db.execute("DELETE FROM plants WHERE id = %s", (plant["id"],))
        self.refresh_data()

    def open_add_plant_modal(self):
        modal = tk.Toplevel(self)
        modal.title("Tambah Tanaman Baru")
        modal.geometry("430x490")
        modal.configure(bg=SURFACE, padx=18, pady=16)
        modal.transient(self)
        modal.grab_set()

        tk.Label(modal, text="Tambah Tanaman Baru", bg=SURFACE, fg=TEXT, font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 10))

        tk.Label(modal, text="Nama Tanaman *", bg=SURFACE, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        ent_name = tk.Entry(modal, bg=SURFACE, relief="solid", bd=1, font=("Segoe UI", 10))
        ent_name.pack(fill="x", ipady=4, pady=(2, 8))

        tk.Label(modal, text="Kategori *", bg=SURFACE, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        cat_var = tk.StringVar(value="Buah")
        cat_frame = tk.Frame(modal, bg=SURFACE)
        cat_frame.pack(fill="x", pady=(2, 8))
        for c in CATEGORIES:
            tk.Radiobutton(cat_frame, text=c, variable=cat_var, value=c, bg=SURFACE).pack(side="left", padx=(0, 12))

        int_frame = tk.Frame(modal, bg=SURFACE)
        int_frame.pack(fill="x", pady=(0, 8))
        tk.Label(int_frame, text="Interval Siram (hari)", bg=SURFACE, font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(int_frame, text="Interval Pupuk (hari)", bg=SURFACE, font=("Segoe UI", 9, "bold")).grid(row=0, column=1, sticky="w", padx=12)
        ent_water = tk.Entry(int_frame, width=16, bg=SURFACE, relief="solid", bd=1)
        ent_water.insert(0, "2")
        ent_water.grid(row=1, column=0, sticky="w", pady=2)
        ent_fert = tk.Entry(int_frame, width=16, bg=SURFACE, relief="solid", bd=1)
        ent_fert.insert(0, "7")
        ent_fert.grid(row=1, column=1, sticky="w", padx=12, pady=2)

        tk.Label(modal, text="Deskripsi (Opsional)", bg=SURFACE, font=("Segoe UI", 9, "bold")).pack(anchor="w")
        txt_desc = tk.Text(modal, height=3, bg=SURFACE, relief="solid", bd=1, font=("Segoe UI", 9))
        txt_desc.pack(fill="x", pady=(2, 10))

        selected_photo = {"path": None}
        lbl_photo = tk.Label(modal, text="Foto: (opsional)", bg=SURFACE, fg=TEXT_MUTED, font=("Segoe UI", 8))
        lbl_photo.pack(anchor="w")

        def choose_photo():
            p = filedialog.askopenfilename(title="Pilih Foto Tanaman", filetypes=[("Gambar", "*.png *.jpg *.jpeg *.webp")])
            if p:
                selected_photo["path"] = p
                lbl_photo.configure(text=f"Foto: {os.path.basename(p)}")

        tk.Button(modal, text="Pilih Foto Tanaman", command=choose_photo, bg=SURFACE_LOW, relief="solid", bd=1, padx=10, pady=4).pack(anchor="w", pady=(4, 14))

        def submit():
            nama = ent_name.get().strip()
            if not nama:
                messagebox.showwarning("Validasi", "Nama tanaman wajib diisi.", parent=modal)
                return
            try:
                w_days = max(1, int(ent_water.get().strip()))
                f_days = max(1, int(ent_fert.get().strip()))
                photo_rel = copy_image_to_uploads(selected_photo["path"], "plants") if selected_photo["path"] else None
            except ValueError as exc:
                messagebox.showwarning("Input Tidak Valid", str(exc), parent=modal)
                return

            desc = txt_desc.get("1.0", "end").strip() or None
            today = date.today()
            new_id = db.execute(
                """
                INSERT INTO plants (
                    nama_tanaman, kategori, deskripsi,
                    interval_siram_hari, interval_pupuk_hari,
                    terakhir_disiram, jadwal_siram_berikutnya,
                    terakhir_dipupuk, jadwal_pupuk_berikutnya,
                    photo_path
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (nama, cat_var.get(), desc, w_days, f_days, today, today + timedelta(days=w_days), today, today + timedelta(days=f_days), photo_rel),
            )
            self.selected_plant_id = new_id
            modal.destroy()
            self.refresh_data()

        btns = tk.Frame(modal, bg=SURFACE)
        btns.pack(fill="x")
        tk.Button(btns, text="Batal", command=modal.destroy, bg=SURFACE, relief="solid", bd=1, padx=12, pady=5).pack(side="right", padx=(8, 0))
        tk.Button(btns, text="Simpan Tanaman", command=submit, bg=PRIMARY, fg="#FFFFFF", relief="flat", padx=14, pady=6, font=("Segoe UI", 9, "bold")).pack(side="right")

    def on_export_excel(self):
        default_name = f"NyiramYuk_Rekap_{date.today().isoformat()}.xlsx"
        filepath = filedialog.asksaveasfilename(
            title="Simpan Rekap Excel",
            defaultextension=".xlsx",
            initialfile=default_name,
            filetypes=[("Excel Workbook", "*.xlsx")],
        )
        if not filepath:
            return
        plants = db.query_all("SELECT * FROM plants ORDER BY id ASC")
        logs = db.query_all(
            """
            SELECT g.*, p.nama_tanaman, p.kategori
            FROM growth_logs g
            JOIN plants p ON p.id = g.plant_id
            ORDER BY g.tanggal_catat DESC, g.id DESC
            """
        )
        export_to_excel(filepath, plants, logs)
        messagebox.showinfo("Export Berhasil", f"File Excel disimpan ke:\n{filepath}")


if __name__ == "__main__":
    app = NyiramYukApp()
    app.mainloop()
