from app.extensiones import db
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from datetime import datetime, timezone


class Usuario(UserMixin, db.Model):
    """Modelo de usuario con roles administrador y cliente."""
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(150), nullable=False)
    correo = db.Column(db.String(150), unique=True, nullable=False, index=True)
    telefono = db.Column(db.String(20), nullable=True)
    contrasena_hash = db.Column(db.String(256), nullable=False)
    rol = db.Column(db.String(20), nullable=False, default="cliente")  # administrador | cliente
    fecha_registro = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relación con citas (como cliente)
    citas = db.relationship("Cita", backref="cliente", lazy="dynamic",
                            foreign_keys="Cita.id_cliente")

    def establecer_contrasena(self, contrasena: str) -> None:
        """Hashea y almacena la contraseña del usuario."""
        self.contrasena_hash = generate_password_hash(contrasena)

    def verificar_contrasena(self, contrasena: str) -> bool:
        """Verifica si la contraseña proporcionada coincide con el hash almacenado."""
        return check_password_hash(self.contrasena_hash, contrasena)

    def es_administrador(self) -> bool:
        """Retorna True si el usuario tiene rol de administrador."""
        return self.rol == "administrador"

    def a_dict(self) -> dict:
        """Serializa el usuario a diccionario (sin contraseña)."""
        return {
            "id": self.id,
            "nombre": self.nombre,
            "correo": self.correo,
            "telefono": self.telefono,
            "rol": self.rol,
            "fecha_registro": self.fecha_registro.isoformat() if self.fecha_registro else None,
        }

    def __repr__(self) -> str:
        return f"<Usuario {self.correo} [{self.rol}]>"
