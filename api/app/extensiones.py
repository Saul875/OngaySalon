# Extensiones de Flask inicializadas sin app (patrón Application Factory)
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager

# Instancia de la base de datos
db = SQLAlchemy()

# Instancia de migraciones
migrate = Migrate()

# Instancia del gestor de sesiones
login_manager = LoginManager()
login_manager.login_view = "autenticacion.vista_iniciar_sesion"
login_manager.login_message = "Por favor inicia sesión para acceder a esta página."
login_manager.login_message_category = "info"
