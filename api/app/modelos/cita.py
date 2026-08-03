from app.extensiones import db
from datetime import datetime, timezone


class Cita(db.Model):
    """Modelo de cita de salón de belleza."""
    __tablename__ = "citas"

    id = db.Column(db.Integer, primary_key=True)
    id_cliente = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    id_servicio = db.Column(db.Integer, db.ForeignKey("servicios.id"), nullable=False)
    id_estilista = db.Column(db.Integer, db.ForeignKey("estilistas.id"), nullable=False)
    fecha_hora = db.Column(db.DateTime, nullable=False)
    estado = db.Column(
        db.String(20),
        nullable=False,
        default="pendiente"
    )  # pendiente | confirmada | cancelada | atendida
    notas = db.Column(db.Text, nullable=True)
    fecha_creacion = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def a_dict(self) -> dict:
        """Serializa la cita a diccionario con relaciones."""
        return {
            "id": self.id,
            "id_cliente": self.id_cliente,
            "cliente_nombre": self.cliente.nombre if self.cliente else None,
            "id_servicio": self.id_servicio,
            "servicio_nombre": self.servicio.nombre if self.servicio else None,
            "servicio_precio": self.servicio.precio if self.servicio else None,
            "id_estilista": self.id_estilista,
            "estilista_nombre": self.estilista.nombre if self.estilista else None,
            "fecha_hora": self.fecha_hora.isoformat() if self.fecha_hora else None,
            "estado": self.estado,
            "notas": self.notas,
            "fecha_creacion": self.fecha_creacion.isoformat() if self.fecha_creacion else None,
        }

    def __repr__(self) -> str:
        return f"<Cita {self.id} [{self.estado}] {self.fecha_hora}>"
