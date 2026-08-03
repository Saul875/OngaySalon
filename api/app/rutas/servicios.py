"""
Rutas de la API para gestión de servicios del salón.
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app.extensiones import db
from app.modelos.servicio import Servicio

bp_servicios = Blueprint("servicios", __name__)


def _solo_admin():
    """Retorna error si el usuario no es administrador."""
    if not current_user.es_administrador():
        return jsonify({"error": "Acceso denegado. Se requiere rol de administrador."}), 403
    return None


@bp_servicios.route("/api/servicios", methods=["GET"])
def api_listar_servicios():
    """Lista todos los servicios. Los clientes solo ven los activos."""
    solo_activos = request.args.get("activos", "false").lower() == "true"
    query = Servicio.query
    if solo_activos or (not current_user.is_authenticated or not current_user.es_administrador()):
        query = query.filter_by(activo=True)
    servicios = query.order_by(Servicio.nombre).all()
    return jsonify([s.a_dict() for s in servicios]), 200


@bp_servicios.route("/api/servicios", methods=["POST"])
@login_required
def api_crear_servicio():
    """Crea un nuevo servicio. Solo administradores."""
    error = _solo_admin()
    if error:
        return error

    datos = request.get_json()
    if not datos:
        return jsonify({"error": "Datos inválidos"}), 400

    nombre = datos.get("nombre", "").strip()
    if not nombre:
        return jsonify({"error": "El nombre del servicio es obligatorio."}), 422

    servicio = Servicio(
        nombre=nombre,
        descripcion=datos.get("descripcion", ""),
        duracion_minutos=int(datos.get("duracion_minutos", 60)),
        precio=float(datos.get("precio", 0)),
        activo=datos.get("activo", True),
    )
    db.session.add(servicio)
    db.session.commit()
    return jsonify(servicio.a_dict()), 201


@bp_servicios.route("/api/servicios/<int:id>", methods=["PUT"])
@login_required
def api_actualizar_servicio(id: int):
    """Actualiza un servicio existente. Solo administradores."""
    error = _solo_admin()
    if error:
        return error

    servicio = db.session.get(Servicio, id)
    if not servicio:
        return jsonify({"error": "Servicio no encontrado."}), 404

    datos = request.get_json()
    if not datos:
        return jsonify({"error": "Datos inválidos"}), 400

    servicio.nombre = datos.get("nombre", servicio.nombre).strip()
    servicio.descripcion = datos.get("descripcion", servicio.descripcion)
    servicio.duracion_minutos = int(datos.get("duracion_minutos", servicio.duracion_minutos))
    servicio.precio = float(datos.get("precio", servicio.precio))
    servicio.activo = datos.get("activo", servicio.activo)
    db.session.commit()
    return jsonify(servicio.a_dict()), 200


@bp_servicios.route("/api/servicios/<int:id>/estado", methods=["PATCH"])
@login_required
def api_cambiar_estado_servicio(id: int):
    """Activa o desactiva un servicio. Solo administradores."""
    error = _solo_admin()
    if error:
        return error

    servicio = db.session.get(Servicio, id)
    if not servicio:
        return jsonify({"error": "Servicio no encontrado."}), 404

    datos = request.get_json()
    servicio.activo = datos.get("activo", not servicio.activo)
    db.session.commit()
    return jsonify(servicio.a_dict()), 200
