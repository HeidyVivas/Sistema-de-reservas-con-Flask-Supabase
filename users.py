"""Administración de usuarios: listado y asignación de roles (admin/user)."""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session

from supabase_config import get_db
from decorators import admin_required

users_bp = Blueprint("users", __name__, url_prefix="/usuarios")


@users_bp.route("/")
@admin_required
def list_users():
    db = get_db()
    users = db.table("profiles").select("*").execute().data or []
    users.sort(key=lambda u: (u.get("name") or "").lower())

    return render_template("users/list.html", users=users, current_uid=session.get("user_id"))


@users_bp.route("/<user_id>/rol", methods=["POST"])
@admin_required
def change_role(user_id):
    new_role = request.form.get("role")
    if new_role not in ("admin", "user"):
        flash("El rol indicado no es válido.", "error")
        return redirect(url_for("users.list_users"))

    if user_id == session.get("user_id") and new_role != "admin":
        flash("No puedes quitarte el rol de administrador a ti mismo.", "error")
        return redirect(url_for("users.list_users"))

    db = get_db()
    db.table("profiles").update({"role": new_role}).eq("id", user_id).execute()
    flash("Rol del usuario actualizado correctamente.", "success")
    return redirect(url_for("users.list_users"))
