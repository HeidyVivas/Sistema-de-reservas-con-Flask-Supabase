"""CRUD de recursos reservables: salas, equipos, laboratorios, auditorios, etc."""

from flask import Blueprint, render_template, request, redirect, url_for, flash

from supabase_config import get_db
from decorators import login_required, admin_required

resources_bp = Blueprint("resources", __name__, url_prefix="/recursos")

TIPOS_RECURSO = ["Sala de estudio", "Laboratorio", "Equipo audiovisual", "Auditorio", "Otro"]
ESTADOS_RECURSO = ["disponible", "mantenimiento", "fuera de servicio"]


@resources_bp.route("/")
@login_required
def list_resources():
    db = get_db()
    query = request.args.get("q", "").strip().lower()
    tipo_filtro = request.args.get("tipo", "")

    response = db.table("resources").select("*").execute()
    resources = response.data or []

    if query:
        resources = [
            r for r in resources
            if query in (r.get("name") or "").lower() or query in (r.get("location") or "").lower()
        ]
    if tipo_filtro:
        resources = [r for r in resources if r.get("type") == tipo_filtro]

    resources.sort(key=lambda r: (r.get("name") or "").lower())

    return render_template(
        "resources/list.html",
        resources=resources,
        tipos=TIPOS_RECURSO,
        q=query,
        tipo_sel=tipo_filtro,
    )


@resources_bp.route("/nuevo", methods=["GET", "POST"])
@admin_required
def create_resource():
    if request.method == "POST":
        data, errors = _validate_resource_form(request.form)
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template(
                "resources/form.html", resource=data, tipos=TIPOS_RECURSO,
                estados=ESTADOS_RECURSO, modo="crear",
            )

        db = get_db()
        db.table("resources").insert(data).execute()
        flash(f"Recurso «{data['name']}» creado correctamente.", "success")
        return redirect(url_for("resources.list_resources"))

    return render_template(
        "resources/form.html", resource={}, tipos=TIPOS_RECURSO,
        estados=ESTADOS_RECURSO, modo="crear",
    )


@resources_bp.route("/<resource_id>/editar", methods=["GET", "POST"])
@admin_required
def edit_resource(resource_id):
    db = get_db()
    existing = db.table("resources").select("*").eq("id", resource_id).execute()
    if not existing.data:
        flash("El recurso solicitado no existe.", "error")
        return redirect(url_for("resources.list_resources"))

    if request.method == "POST":
        data, errors = _validate_resource_form(request.form)
        if errors:
            for error in errors:
                flash(error, "error")
            data["id"] = resource_id
            return render_template(
                "resources/form.html", resource=data, tipos=TIPOS_RECURSO,
                estados=ESTADOS_RECURSO, modo="editar",
            )

        db.table("resources").update(data).eq("id", resource_id).execute()
        flash(f"Recurso «{data['name']}» actualizado correctamente.", "success")
        return redirect(url_for("resources.list_resources"))

    resource = existing.data[0]
    return render_template(
        "resources/form.html", resource=resource, tipos=TIPOS_RECURSO,
        estados=ESTADOS_RECURSO, modo="editar",
    )


@resources_bp.route("/<resource_id>/eliminar", methods=["POST"])
@admin_required
def delete_resource(resource_id):
    db = get_db()

    tiene_activas = db.table("reservations") \
        .select("id") \
        .eq("resource_id", resource_id) \
        .eq("status", "active") \
        .limit(1) \
        .execute()
    if tiene_activas.data:
        flash("No se puede eliminar: este recurso tiene reservas activas.", "error")
        return redirect(url_for("resources.list_resources"))

    db.table("resources").delete().eq("id", resource_id).execute()
    flash("Recurso eliminado correctamente.", "success")
    return redirect(url_for("resources.list_resources"))


def _validate_resource_form(form):
    name = form.get("name", "").strip()
    tipo = form.get("type", "").strip()
    location = form.get("location", "").strip()
    capacity_raw = form.get("capacity", "").strip()
    description = form.get("description", "").strip()
    status = form.get("status", "disponible")

    errors = []
    if len(name) < 3:
        errors.append("El nombre del recurso debe tener al menos 3 caracteres.")
    if tipo not in TIPOS_RECURSO:
        errors.append("Selecciona un tipo de recurso válido.")
    if len(location) < 2:
        errors.append("Indica una ubicación válida.")
    if status not in ESTADOS_RECURSO:
        status = "disponible"

    capacity = 0
    try:
        capacity = int(capacity_raw)
        if capacity <= 0:
            errors.append("La capacidad debe ser un número mayor a 0.")
    except ValueError:
        errors.append("La capacidad debe ser un número entero.")

    data = {
        "name": name,
        "type": tipo,
        "location": location,
        "capacity": capacity,
        "description": description,
        "status": status,
    }
    return data, errors
