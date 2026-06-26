"""Decoradores para proteger rutas según sesión iniciada y rol del usuario."""

from functools import wraps
from flask import session, redirect, url_for, flash


def login_required(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Debes iniciar sesión para continuar.", "error")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)

    return wrapper


def admin_required(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Debes iniciar sesión para continuar.", "error")
            return redirect(url_for("auth.login"))
        if session.get("role") != "admin":
            flash("No tienes permisos de administrador para realizar esta acción.", "error")
            return redirect(url_for("reservations.dashboard"))
        return view_func(*args, **kwargs)

    return wrapper
