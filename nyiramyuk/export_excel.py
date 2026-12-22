from datetime import date
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

HEADER_FILL = PatternFill(start_color="4E8D68", end_color="4E8D68", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
HEADER_ALIGN = Alignment(horizontal="center", vertical="center")


def _fmt_date(val):
    if val is None:
        return "-"
    if hasattr(val, "strftime"):
        return val.strftime("%Y-%m-%d")
    return str(val)


def _style_sheet(ws, min_width=14, max_width=45):
    ws.freeze_panes = "A2"
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = HEADER_ALIGN
    ws.row_dimensions[1].height = 24

    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            val_len = len(str(cell.value or ""))
            if val_len > max_len:
                max_len = val_len
        ws.column_dimensions[col_letter].width = max(min_width, min(max_len + 4, max_width))


def export_to_excel(filepath, plants, logs):
    """Membuat file .xlsx dengan 2 sheet: Daftar Tanaman & Catatan Pertumbuhan."""
    wb = Workbook()
    today = date.today()

    # Sheet 1: Daftar Tanaman
    ws_plants = wb.active
    ws_plants.title = "Daftar Tanaman"
    ws_plants.append([
        "ID",
        "Nama Tanaman",
        "Kategori",
        "Interval Siram (Hari)",
        "Terakhir Disiram",
        "Jadwal Siram Berikutnya",
        "Status Siram",
        "Interval Pupuk (Hari)",
        "Terakhir Dipupuk",
        "Jadwal Pupuk Berikutnya",
        "Status Pupuk",
        "Deskripsi",
        "Path Foto",
    ])

    for p in plants:
        next_w = p.get("jadwal_siram_berikutnya")
        next_f = p.get("jadwal_pupuk_berikutnya")
        status_siram = "Perlu Disiram" if (next_w is None or next_w <= today) else "Terawat"
        status_pupuk = "Perlu Dipupuk" if (next_f is None or next_f <= today) else "Terawat"
        ws_plants.append([
            p.get("id"),
            p.get("nama_tanaman"),
            p.get("kategori"),
            p.get("interval_siram_hari"),
            _fmt_date(p.get("terakhir_disiram")),
            _fmt_date(next_w),
            status_siram,
            p.get("interval_pupuk_hari"),
            _fmt_date(p.get("terakhir_dipupuk")),
            _fmt_date(next_f),
            status_pupuk,
            p.get("deskripsi") or "-",
            p.get("photo_path") or "-",
        ])

    _style_sheet(ws_plants)

    # Sheet 2: Catatan Pertumbuhan
    ws_logs = wb.create_sheet(title="Catatan Pertumbuhan")
    ws_logs.append([
        "ID Log",
        "Nama Tanaman",
        "Kategori",
        "Tanggal Catat",
        "Tinggi (cm)",
        "Jumlah Daun",
        "Catatan",
        "Path Foto",
    ])

    for log in logs:
        ws_logs.append([
            log.get("id"),
            log.get("nama_tanaman"),
            log.get("kategori"),
            _fmt_date(log.get("tanggal_catat")),
            float(log["tinggi_cm"]) if log.get("tinggi_cm") is not None else "-",
            log.get("jumlah_daun") if log.get("jumlah_daun") is not None else "-",
            log.get("catatan") or "-",
            log.get("photo_path") or "-",
        ])

    _style_sheet(ws_logs)
    wb.save(filepath)
    return filepath
