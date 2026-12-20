"""Authentication helpers and route protection decorators."""

from functools import wraps
from flask import g, jsonify, redirect, request, session, url_for
from db_config import db_cursor


def get_current_user():
    """Return the authenticated user dict for the current request, or None."""
    if hasattr(g, "current_user"):
        return g.current_user

    user_id = session.get("user_id")
    if not user_id:
        g.current_user = None
        return None

    try:
        with db_cursor() as cur:
            cur.execute(
                "SELECT id, name, email, created_at FROM users WHERE id = %s",
                (user_id,),
            )
            user = cur.fetchone()
    except Exception:
        user = None

    if not user:
        session.pop("user_id", None)
        g.current_user = None
        return None

    g.current_user = user
    return user


def login_required(view_func):
    """Require an authenticated session; return 401 for API or redirect to login."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        user = get_current_user()
        if not user:
            if request.path.startswith("/api/") or request.is_json:
                return jsonify({"ok": False, "error": "Sesi berakhir. Silakan login kembali."}), 401
            return redirect(url_for("login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped
