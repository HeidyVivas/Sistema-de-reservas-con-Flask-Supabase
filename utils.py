"""Utilidades de validación: fechas, horas y solapamiento de reservas."""

from datetime import datetime


def _parse_time(value):
    return datetime.strptime(value, "%H:%M")


def times_overlap(start_a, end_a, start_b, end_b):
    """True si el rango [start_a, end_a) se solapa con [start_b, end_b)."""
    sa, ea = _parse_time(start_a), _parse_time(end_a)
    sb, eb = _parse_time(start_b), _parse_time(end_b)
    return sa < eb and sb < ea


def validate_reservation_times(date_str, start_time, end_time):
    """Devuelve una lista de mensajes de error (vacía si todo es válido)."""
    errors = []

    try:
        reservation_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        errors.append("La fecha indicada no es válida.")
        reservation_date = None

    try:
        start = _parse_time(start_time)
        end = _parse_time(end_time)
        if start >= end:
            errors.append("La hora de inicio debe ser anterior a la hora de fin.")
    except (ValueError, TypeError):
        errors.append("El formato de hora no es válido (usa HH:MM).")

    if reservation_date is not None and reservation_date < datetime.now().date():
        errors.append("No puedes crear una reserva en una fecha pasada.")

    return errors
