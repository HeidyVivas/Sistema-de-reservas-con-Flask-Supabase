"""
Aplicación principal Flask — Sistema de Reservas de Espacios y Recursos.
Base de datos: Supabase (PostgreSQL). Autenticación: Supabase Auth.
"""

import os

from dotenv import load_dotenv

load_dotenv()  # Carga variables de .env en desarrollo local (no afecta producción en Vercel)

from flask import Flask, render_template, redirect, url_for, session

from auth import auth_bp
from resources import resources_bp
from reservations import reservations_bp
from users import users_bp

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-cambia-esto-en-produccion")

app.register_blueprint(auth_bp)
app.register_blueprint(resources_bp)
app.register_blueprint(reservations_bp)
app.register_blueprint(users_bp)


@app.context_processor
def inject_user_context():
    return {
        "current_user_name": session.get("name"),
        "current_user_role": session.get("role"),
        "is_logged_in": "user_id" in session,
    }


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("reservations.dashboard"))
    return redirect(url_for("auth.login"))


@app.errorhandler(404)
def handle_not_found(error):
    return render_template("errors/404.html"), 404


@app.errorhandler(500)
def handle_server_error(error):
    return render_template("errors/500.html"), 500


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
