from app.extensiones import db


class Estilista(db.Model):
    """Modelo de estilista del salón."""
    __tablename__ = "estilistas"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(150), nullable=False)
    especialidad = db.Column(db.String(200), nullable=True)
    horario_inicio = db.Column(db.String(5), nullable=False, default="09:00")  # Formato HH:MM
    horario_fin = db.Column(db.String(5), nullable=False, default="18:00")     # Formato HH:MM
    disponible = db.Column(db.Boolean, nullable=False, default=True)

    # Relación con citas
    citas = db.relationship("Cita", backref="estilista", lazy="dynamic")

    def a_dict(self) -> dict:
        """Serializa el estilista a diccionario."""
        return {
            "id": self.id,
            "nombre": self.nombre,
            "especialidad": self.especialidad,
            "horario_inicio": self.horario_inicio,
            "horario_fin": self.horario_fin,
            "disponible": self.disponible,
        }

    def __repr__(self) -> str:
        return f"<Estilista {self.nombre}>"
