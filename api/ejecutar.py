"""Punto de entrada de la aplicación Ongay Salón."""
import os
from app import crear_app

app = crear_app()

if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_ENV", "production") == "development"
    app.run(host="0.0.0.0", port=puerto, debug=debug)
