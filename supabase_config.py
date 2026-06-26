"""
Configuración e inicialización del cliente de Supabase.

La app usa la SUPABASE_SERVICE_KEY (clave "service_role") porque todas las
consultas se ejecutan desde el backend (igual que el Admin SDK de Firebase):
esa clave evita las políticas de RLS y la autorización real la controla
Flask con los decoradores `login_required` / `admin_required`.

IMPORTANTE: la SUPABASE_SERVICE_KEY nunca debe exponerse al navegador ni
subirse a un repositorio público; solo vive en variables de entorno del
servidor (.env en local, "Environment Variables" en Vercel).
"""

import os

from supabase import create_client, Client

_client: "Client | None" = None


def get_db() -> "Client":
    """Devuelve el cliente de Supabase, inicializándolo una sola vez (singleton)."""
    global _client
    if _client is None:
        url = os.environ.get("SUPABASE_URL")
        key = os.environ.get("SUPABASE_SERVICE_KEY")

        if not url or not key:
            raise RuntimeError(
                "Faltan las variables de entorno SUPABASE_URL y/o SUPABASE_SERVICE_KEY."
            )

        _client = create_client(url, key)

    return _client
