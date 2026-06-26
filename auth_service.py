"""Autenticación de usuarios mediante Supabase Auth (GoTrue)."""

from supabase_config import get_db

_ERROR_MESSAGES = {
    "User already registered": "Ese correo electrónico ya está registrado.",
    "Invalid login credentials": "Correo o contraseña incorrectos.",
    "Email not confirmed": "Debes confirmar tu correo antes de iniciar sesión.",
    "Password should be at least 6 characters": "La contraseña debe tener al menos 6 caracteres.",
    "Unable to validate email address: invalid format": "El correo electrónico no es válido.",
}


class SupabaseAuthError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


def _translate(raw_message):
    return _ERROR_MESSAGES.get(raw_message, raw_message)


def sign_up(email, password):
    client = get_db()
    try:
        result = client.auth.sign_up({"email": email, "password": password})
    except Exception as exc:  # noqa: BLE001 - traducimos cualquier error de GoTrue
        message = getattr(exc, "message", str(exc))
        raise SupabaseAuthError(_translate(message)) from exc

    if result.user is None:
        raise SupabaseAuthError("No se pudo crear la cuenta. Intenta nuevamente.")

    return result.user


def sign_in(email, password):
    client = get_db()
    try:
        result = client.auth.sign_in_with_password({"email": email, "password": password})
    except Exception as exc:  # noqa: BLE001
        message = getattr(exc, "message", str(exc))
        raise SupabaseAuthError(_translate(message)) from exc

    if result.user is None:
        raise SupabaseAuthError("Correo o contraseña incorrectos.")

    return result.user
