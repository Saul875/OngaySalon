"""
Rutas de la API para gestión de estilistas del salón.
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app.extensiones import db
from app.modelos.estilista import Estilista

bp_estilistas = Blueprint("estilistas", __name__)


def _solo_admin():
    if not current_user.es_administrador():
        return jsonify({"error": "Acceso denegado."}), 403
    return None


@bp_estilistas.route("/api/estilistas", methods=["GET"])
def api_listar_estilistas():
    """Lista todos los estilistas. Disponibles para agendar citas."""
    solo_disponibles = request.args.get("disponibles", "false").lower() == "true"
    query = Estilista.query
    if solo_disponibles:
        query = query.filter_by(disponible=True)
    estilistas = query.order_by(Estilista.nombre).all()
    return jsonify([e.a_dict() for e in estilistas]), 200


@bp_estilistas.route("/api/estilistas", methods=["POST"])
@login_required
def api_crear_estilista():
    """Crea un nuevo estilista. Solo administradores."""
    error = _solo_admin()
    if error:
        return error

    datos = request.get_json()
    if not datos:
        return jsonify({"error": "Datos inválidos"}), 400

    nombre = datos.get("nombre", "").strip()
    if not nombre:
        return jsonify({"error": "El nombre del estilista es obligatorio."}), 422

    estilista = Estilista(
        nombre=nombre,
        especialidad=datos.get("especialidad", ""),
        horario_inicio=datos.get("horario_inicio", "09:00"),
        horario_fin=datos.get("horario_fin", "18:00"),
        disponible=datos.get("disponible", True),
    )
    db.session.add(estilista)
    db.session.commit()
    return jsonify(estilista.a_dict()), 201


@bp_estilistas.route("/api/estilistas/<int:id>", methods=["PUT"])
@login_required
def api_actualizar_estilista(id: int):
    """Actualiza un estilista existente. Solo administradores."""
    error = _solo_admin()
    if error:
        return error

    estilista = db.session.get(Estilista, id)
    if not estilista:
        return jsonify({"error": "Estilista no encontrado."}), 404

    datos = request.get_json()
    if not datos:
        return jsonify({"error": "Datos inválidos"}), 400

    estilista.nombre = datos.get("nombre", estilista.nombre).strip()
    estilista.especialidad = datos.get("especialidad", estilista.especialidad)
    estilista.horario_inicio = datos.get("horario_inicio", estilista.horario_inicio)
    estilista.horario_fin = datos.get("horario_fin", estilista.horario_fin)
    estilista.disponible = datos.get("disponible", estilista.disponible)
    db.session.commit()
    return jsonify(estilista.a_dict()), 200


@bp_estilistas.route("/api/estilistas/<int:id>/horarios-ocupados", methods=["GET"])
def api_horarios_ocupados(id: int):
    """Retorna las fechas y horas ocupadas de un estilista en un día."""
    from app.modelos.cita import Cita
    from datetime import datetime

    fecha_str = request.args.get("fecha")
    if not fecha_str:
        return jsonify({"error": "Parámetro 'fecha' requerido (YYYY-MM-DD)."}), 400

    try:
        fecha = datetime.strptime(fecha_str, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "Formato de fecha inválido. Use YYYY-MM-DD."}), 400

    desde = fecha.replace(hour=0, minute=0, second=0)
    hasta = fecha.replace(hour=23, minute=59, second=59)

    citas = Cita.query.filter(
        Cita.id_estilista == id,
        Cita.fecha_hora >= desde,
        Cita.fecha_hora <= hasta,
        Cita.estado.in_(["pendiente", "confirmada"]),
    ).all()

    horarios = [c.fecha_hora.strftime("%H:%M") for c in citas]
    return jsonify({"estilista_id": id, "fecha": fecha_str, "horarios_ocupados": horarios}), 200
