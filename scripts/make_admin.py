"""
Script de utilidad: asigna el rol "admin" a un usuario existente por su correo.

Uso (con las variables de entorno ya configuradas, por ejemplo cargando .env):
    python scripts/make_admin.py correo@ejemplo.com

Esto es necesario porque todo usuario nuevo se registra con el rol "user" por
defecto; este script permite crear el primer administrador del sistema.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

load_dotenv()

from supabase_config import get_db  # noqa: E402


def make_admin(email):
    db = get_db()
    resp = db.table("profiles").select("id, name").eq("email", email).execute()

    if not resp.data:
        print(f"No existe ningún usuario registrado con el correo: {email}")
        print("Asegúrate de haberte registrado primero desde la aplicación.")
        return

    user_id = resp.data[0]["id"]
    db.table("profiles").update({"role": "admin"}).eq("id", user_id).execute()
    print(f"Listo: {email} ahora tiene el rol 'admin'.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python scripts/make_admin.py correo@ejemplo.com")
        sys.exit(1)

    make_admin(sys.argv[1].strip().lower())
