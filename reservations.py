"""Panel principal, CRUD de reservas, validación de conflictos y calendario."""

from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash, session

from supabase_config import get_db
from decorators import login_required
from utils import validate_reservation_times, times_overlap

reservations_bp = Blueprint("reservations", __name__)


@reservations_bp.route("/panel")
@login_required
def dashboard():
    db = get_db()
    is_admin = session.get("role") == "admin"

    resources_resp = db.table("resources").select("*").execute()
    resources_map = {r["id"]: r for r in (resources_resp.data or [])}

    query = db.table("reservations").select("*")
    if not is_admin:
        query = query.eq("user_id", session["user_id"])
    reservation_docs = query.execute().data or []

    today = datetime.now().date().isoformat()
    activas = canceladas = hoy = 0
    proximas = []

    for reserva in reservation_docs:
        if reserva.get("status") == "active":
            activas += 1
            if reserva.get("date") == today:
                hoy += 1
            if reserva.get("date", "") >= today:
                reserva["resource_name"] = resources_map.get(
                    reserva.get("resource_id"), {}
                ).get("name", "Recurso eliminado")
                proximas.append(reserva)
        else:
            canceladas += 1

    proximas.sort(key=lambda r: (r.get("date", ""), r.get("start_time", "")))

    stats = {
        "total_recursos": len(resources_map),
        "total_reservas": len(reservation_docs),
        "reservas_activas": activas,
        "reservas_canceladas": canceladas,
        "reservas_hoy": hoy,
    }

    return render_template(
        "dashboard.html", stats=stats, proximas=proximas[:6], is_admin=is_admin
    )


@reservations_bp.route("/reservas")
@login_required
def list_reservations():
    db = get_db()
    is_admin = session.get("role") == "admin"

    resources_map = {r["id"]: r for r in (db.table("resources").select("*").execute().data or [])}

    query = db.table("reservations").select("*")
    if not is_admin:
        query = query.eq("user_id", session["user_id"])
    reservas = query.execute().data or []

    for reserva in reservas:
        reserva["resource_name"] = resources_map.get(
            reserva.get("resource_id"), {}
        ).get("name", "Recurso eliminado")

    estado_filtro = request.args.get("estado", "")
    if estado_filtro:
        reservas = [r for r in reservas if r.get("status") == estado_filtro]

    reservas.sort(key=lambda r: (r.get("date", ""), r.get("start_time", "")), reverse=True)

    return render_template(
        "reservations/list.html", reservas=reservas, is_admin=is_admin, estado_filtro=estado_filtro
    )


@reservations_bp.route("/reservas/nueva", methods=["GET", "POST"])
@login_required
def create_reservation():
    db = get_db()
    resources = db.table("resources").select("*").eq("status", "disponible").execute().data or []

    if request.method == "POST":
        resource_id = request.form.get("resource_id", "")
        date_str = request.form.get("date", "")
        start_time = request.form.get("start_time", "")
        end_time = request.form.get("end_time", "")
        notes = request.form.get("notes", "").strip()

        errors = validate_reservation_times(date_str, start_time, end_time)
        if not resource_id:
            errors.append("Selecciona un recurso para reservar.")

        if not errors:
            errors += _find_conflicts(db, resource_id, date_str, start_time, end_time)

        if errors:
            for error in errors:
                flash(error, "error")
            return render_template(
                "reservations/form.html", resources=resources, reserva=request.form, modo="crear"
            )

        db.table("reservations").insert({
            "resource_id": resource_id,
            "user_id": session["user_id"],
            "user_name": session.get("name", session.get("email")),
            "date": date_str,
            "start_time": start_time,
            "end_time": end_time,
            "notes": notes,
            "status": "active",
        }).execute()
        flash("Reserva creada correctamente.", "success")
        return redirect(url_for("reservations.list_reservations"))

    return render_template("reservations/form.html", resources=resources, reserva={}, modo="crear")


@reservations_bp.route("/reservas/<reservation_id>/editar", methods=["GET", "POST"])
@login_required
def edit_reservation(reservation_id):
    db = get_db()
    existing = db.table("reservations").select("*").eq("id", reservation_id).execute()
    if not existing.data:
        flash("La reserva solicitada no existe.", "error")
        return redirect(url_for("reservations.list_reservations"))

    reserva_actual = existing.data[0]
    is_admin = session.get("role") == "admin"
    if not is_admin and reserva_actual.get("user_id") != session["user_id"]:
        flash("No tienes permiso para editar esta reserva.", "error")
        return redirect(url_for("reservations.list_reservations"))

    resources = db.table("resources").select("*").execute().data or []

    if request.method == "POST":
        resource_id = request.form.get("resource_id", "")
        date_str = request.form.get("date", "")
        start_time = request.form.get("start_time", "")
        end_time = request.form.get("end_time", "")
        notes = request.form.get("notes", "").strip()

        errors = validate_reservation_times(date_str, start_time, end_time)
        if not resource_id:
            errors.append("Selecciona un recurso para reservar.")

        if not errors:
            errors += _find_conflicts(
                db, resource_id, date_str, start_time, end_time, ignore_id=reservation_id
            )

        if errors:
            for error in errors:
                flash(error, "error")
            data = dict(request.form)
            data["id"] = reservation_id
            return render_template(
                "reservations/form.html", resources=resources, reserva=data, modo="editar"
            )

        db.table("reservations").update({
            "resource_id": resource_id,
            "date": date_str,
            "start_time": start_time,
            "end_time": end_time,
            "notes": notes,
        }).eq("id", reservation_id).execute()
        flash("Reserva actualizada correctamente.", "success")
        return redirect(url_for("reservations.list_reservations"))

    reserva_actual["id"] = reservation_id
    return render_template(
        "reservations/form.html", resources=resources, reserva=reserva_actual, modo="editar"
    )


@reservations_bp.route("/reservas/<reservation_id>/cancelar", methods=["POST"])
@login_required
def cancel_reservation(reservation_id):
    db = get_db()
    existing = db.table("reservations").select("*").eq("id", reservation_id).execute()
    if not existing.data:
        flash("La reserva solicitada no existe.", "error")
        return redirect(url_for("reservations.list_reservations"))

    reserva = existing.data[0]
    is_admin = session.get("role") == "admin"
    if not is_admin and reserva.get("user_id") != session["user_id"]:
        flash("No tienes permiso para cancelar esta reserva.", "error")
        return redirect(url_for("reservations.list_reservations"))

    db.table("reservations").update({"status": "cancelled"}).eq("id", reservation_id).execute()
    flash("Reserva cancelada correctamente.", "success")
    return redirect(url_for("reservations.list_reservations"))


@reservations_bp.route("/calendario")
@login_required
def calendar_view():
    db = get_db()
    resources = db.table("resources").select("*").execute().data or []

    resource_id = request.args.get("resource_id", "")
    reservas = []
    if resource_id:
        reservas = db.table("reservations") \
            .select("*") \
            .eq("resource_id", resource_id) \
            .eq("status", "active") \
            .execute().data or []
        reservas.sort(key=lambda r: (r.get("date", ""), r.get("start_time", "")))

    return render_template(
        "calendar.html", resources=resources, reservas=reservas, resource_sel=resource_id
    )


def _find_conflicts(db, resource_id, date_str, start_time, end_time, ignore_id=None):
    """Consulta reservas activas del mismo recurso y fecha, y detecta solapamientos."""
    errors = []
    existing = db.table("reservations") \
        .select("*") \
        .eq("resource_id", resource_id) \
        .eq("date", date_str) \
        .eq("status", "active") \
        .execute().data or []

    for reserva in existing:
        if reserva.get("id") == ignore_id:
            continue
        if times_overlap(start_time, end_time, reserva.get("start_time"), reserva.get("end_time")):
            errors.append(
                f"Conflicto de horario: ya existe una reserva de "
                f"{reserva.get('start_time')} a {reserva.get('end_time')} para ese recurso."
            )
            break

    return errors
