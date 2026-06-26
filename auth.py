"""Rutas de autenticación: registro, inicio de sesión y cierre de sesión."""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from supabase_config import get_db
from auth_service import sign_up, sign_in, SupabaseAuthError

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/registro", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        errors = []
        if len(name) < 2:
            errors.append("El nombre debe tener al menos 2 caracteres.")
        if "@" not in email or "." not in email.split("@")[-1]:
            errors.append("Ingresa un correo electrónico válido.")
        if len(password) < 6:
            errors.append("La contraseña debe tener al menos 6 caracteres.")
        if password != confirm_password:
            errors.append("Las contraseñas no coinciden.")

        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("register.html", name=name, email=email)

        try:
            user = sign_up(email, password)
        except SupabaseAuthError as exc:
            flash(exc.message, "error")
            return render_template("register.html", name=name, email=email)

        uid = user.id
        db = get_db()
        db.table("profiles").insert({
            "id": uid,
            "name": name,
            "email": email,
            "role": "user",
        }).execute()

        session["user_id"] = uid
        session["email"] = email
        session["name"] = name
        session["role"] = "user"

        flash(f"¡Bienvenido/a, {name}! Tu cuenta fue creada correctamente.", "success")
        return redirect(url_for("reservations.dashboard"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Ingresa tu correo y tu contraseña.", "error")
            return render_template("login.html", email=email)

        try:
            user = sign_in(email, password)
        except SupabaseAuthError as exc:
            flash(exc.message, "error")
            return render_template("login.html", email=email)

        uid = user.id
        db = get_db()
        profile_resp = db.table("profiles").select("*").eq("id", uid).execute()
        profile = profile_resp.data[0] if profile_resp.data else {}

        session["user_id"] = uid
        session["email"] = email
        session["name"] = profile.get("name", email.split("@")[0])
        session["role"] = profile.get("role", "user")

        flash("Sesión iniciada correctamente.", "success")
        return redirect(url_for("reservations.dashboard"))

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    try:
        get_db().auth.sign_out()
    except Exception:  # noqa: BLE001 - el cierre de sesión local no debe romper el flujo
        pass
    session.clear()
    flash("Sesión cerrada correctamente.", "success")
    return redirect(url_for("auth.login"))
