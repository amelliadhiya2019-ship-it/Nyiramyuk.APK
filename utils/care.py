"""Care schedule calculation and urgency prioritization logic."""

from datetime import date, datetime, timedelta

CARE_TYPES = (
    ("Penyiraman", "water_interval_days", "water_drop", "Siram"),
    ("Pemupukan", "fertilize_interval_days", "compost", "Pupuk"),
    ("Repotting", "repot_interval_days", "potted_plant", "Ganti Pot"),
    ("Pemangkasan", "prune_interval_days", "content_cut", "Pangkas"),
)

CARE_TYPE_NAMES = tuple(item[0] for item in CARE_TYPES)

URGENCY_ORDER = {
    "Overdue": 0,
    "Due Today": 1,
    "Upcoming": 2,
    "Unscheduled": 3,
}


def _to_date(value):
    """Normalize date/datetime/string into a datetime.date object."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return datetime.strptime(value[:10], "%Y-%m-%d").date()
    return None


def build_care_schedules(plants, latest_logs_map, today=None):
    """Build and sort care schedule items for a user's plants.

    Args:
        plants: List of plant dicts from DB.
        latest_logs_map: Dict keyed by (plant_id, care_type) -> latest care_date.
        today: Optional override date for deterministic testing.

    Returns:
        Tuple of (sorted_schedules, summary_counts).
    """
    ref_today = today or date.today()
    schedules = []
    counts = {
        "Overdue": 0,
        "Due Today": 0,
        "Upcoming": 0,
        "Unscheduled": 0,
        "total_actionable": 0,
    }

    for plant in plants:
        plant_id = plant["id"]
        created_date = _to_date(plant.get("created_at")) or ref_today

        for idx, (care_type, interval_col, icon_name, short_label) in enumerate(CARE_TYPES):
            interval_days = plant.get(interval_col)
            last_date = _to_date(latest_logs_map.get((plant_id, care_type)))

            if not interval_days or int(interval_days) <= 0:
                status = "Unscheduled"
                next_date = None
                delta_days = None
                due_label = "Belum dijadwalkan"
            else:
                interval_int = int(interval_days)
                base_date = last_date if last_date else created_date
                next_date = base_date + timedelta(days=interval_int)
                delta_days = (next_date - ref_today).days

                if delta_days < 0:
                    status = "Overdue"
                    due_label = f"Telat {abs(delta_days)} hari"
                elif delta_days == 0:
                    status = "Due Today"
                    due_label = "Hari ini"
                elif delta_days == 1:
                    status = "Upcoming"
                    due_label = "Besok"
                else:
                    status = "Upcoming"
                    due_label = f"{delta_days} hari lagi"

            counts[status] += 1
            if status in ("Overdue", "Due Today"):
                counts["total_actionable"] += 1

            schedules.append(
                {
                    "plant_id": plant_id,
                    "plant_name": plant["name"],
                    "species": plant.get("species") or "",
                    "category": plant.get("category") or "Foliage",
                    "cover_image": plant.get("cover_image"),
                    "care_type": care_type,
                    "care_short": short_label,
                    "care_icon": icon_name,
                    "care_order": idx,
                    "interval_days": int(interval_days) if interval_days else None,
                    "last_care_date": last_date.isoformat() if last_date else None,
                    "next_care_date": next_date.isoformat() if next_date else None,
                    "delta_days": delta_days,
                    "status": status,
                    "urgency_rank": URGENCY_ORDER[status],
                    "due_label": due_label,
                }
            )

    schedules.sort(
        key=lambda item: (
            item["urgency_rank"],
            item["next_care_date"] or "9999-12-31",
            item["care_order"],
            item["plant_name"].lower(),
        )
    )
    return schedules, counts
