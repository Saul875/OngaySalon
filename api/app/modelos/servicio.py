from app.extensiones import db


class Servicio(db.Model):
    """Modelo de servicio ofrecido por el salón."""
    __tablename__ = "servicios"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(150), nullable=False)
    descripcion = db.Column(db.Text, nullable=True)
    duracion_minutos = db.Column(db.Integer, nullable=False, default=60)
    precio = db.Column(db.Float, nullable=False, default=0.0)
    activo = db.Column(db.Boolean, nullable=False, default=True)

    # Relación con citas
    citas = db.relationship("Cita", backref="servicio", lazy="dynamic")

    def a_dict(self) -> dict:
        """Serializa el servicio a diccionario."""
        return {
            "id": self.id,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "duracion_minutos": self.duracion_minutos,
            "precio": self.precio,
            "activo": self.activo,
        }

    def __repr__(self) -> str:
        return f"<Servicio {self.nombre}>"
