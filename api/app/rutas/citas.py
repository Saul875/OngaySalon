"""
Rutas de la API para gestión de citas del salón.
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app.extensiones import db
from app.modelos.cita import Cita
from app.modelos.usuario import Usuario
from app.modelos.servicio import Servicio
from app.modelos.estilista import Estilista
from datetime import datetime, timezone

bp_citas = Blueprint("citas", __name__)

ESTADOS_VALIDOS = {"pendiente", "confirmada", "cancelada", "atendida"}


@bp_citas.route("/api/citas", methods=["GET"])
@login_required
def api_listar_citas():
    """
    Lista citas. Administradores ven todas; clientes solo las suyas.
    Filtros opcionales: fecha_inicio, fecha_fin, estado, estilista_id, cliente_id
    """
    query = Cita.query

    # Control de acceso por rol
    if not current_user.es_administrador():
        query = query.filter_by(id_cliente=current_user.id)
    else:
        # Admin puede filtrar por cliente
        cliente_id = request.args.get("cliente_id", type=int)
        if cliente_id:
            query = query.filter_by(id_cliente=cliente_id)

    # Filtros comunes
    estado = request.args.get("estado")
    if estado and estado in ESTADOS_VALIDOS:
        query = query.filter_by(estado=estado)

    estilista_id = request.args.get("estilista_id", type=int)
    if estilista_id:
        query = query.filter_by(id_estilista=estilista_id)

    servicio_id = request.args.get("servicio_id", type=int)
    if servicio_id:
        query = query.filter_by(id_servicio=servicio_id)

    fecha_inicio = request.args.get("fecha_inicio")
    if fecha_inicio:
        try:
            fi = datetime.strptime(fecha_inicio, "%Y-%m-%d")
            query = query.filter(Cita.fecha_hora >= fi)
        except ValueError:
            pass

    fecha_fin = request.args.get("fecha_fin")
    if fecha_fin:
        try:
            ff = datetime.strptime(fecha_fin, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            query = query.filter(Cita.fecha_hora <= ff)
        except ValueError:
            pass

    citas = query.order_by(Cita.fecha_hora.desc()).all()
    return jsonify([c.a_dict() for c in citas]), 200


@bp_citas.route("/api/citas", methods=["POST"])
@login_required
def api_crear_cita():
    """Crea una nueva cita. Estado inicial: pendiente."""
    datos = request.get_json()
    if not datos:
        return jsonify({"error": "Datos inválidos"}), 400

    # El cliente siempre agenda para sí mismo; el admin puede especificar id_cliente
    if current_user.es_administrador():
        id_cliente = datos.get("id_cliente", current_user.id)
    else:
        id_cliente = current_user.id

    id_servicio = datos.get("id_servicio")
    id_estilista = datos.get("id_estilista")
    fecha_hora_str = datos.get("fecha_hora")

    errores = []
    if not id_servicio:
        errores.append("El servicio es obligatorio.")
    if not id_estilista:
        errores.append("El estilista es obligatorio.")
    if not fecha_hora_str:
        errores.append("La fecha y hora son obligatorias.")
    if errores:
        return jsonify({"error": "; ".join(errores)}), 422

    try:
        fecha_hora = datetime.fromisoformat(fecha_hora_str)
    except ValueError:
        return jsonify({"error": "Formato de fecha/hora inválido. Use ISO 8601."}), 422

    # Validar que el horario no esté ocupado por el estilista
    conflicto = Cita.query.filter(
        Cita.id_estilista == id_estilista,
        Cita.fecha_hora == fecha_hora,
        Cita.estado.in_(["pendiente", "confirmada"]),
    ).first()
    if conflicto:
        return jsonify({"error": "El estilista ya tiene una cita en ese horario."}), 409

    # Validar que entidades existen
    if not db.session.get(Servicio, id_servicio):
        return jsonify({"error": "Servicio no encontrado."}), 404
    if not db.session.get(Estilista, id_estilista):
        return jsonify({"error": "Estilista no encontrado."}), 404

    cita = Cita(
        id_cliente=id_cliente,
        id_servicio=id_servicio,
        id_estilista=id_estilista,
        fecha_hora=fecha_hora,
        estado="pendiente",
        notas=datos.get("notas", ""),
    )
    db.session.add(cita)
    db.session.commit()
    return jsonify(cita.a_dict()), 201


@bp_citas.route("/api/citas/<int:id>", methods=["PUT"])
@login_required
def api_actualizar_cita(id: int):
    """Actualiza una cita. Clientes solo pueden modificar sus propias citas pendientes/confirmadas."""
    cita = db.session.get(Cita, id)
    if not cita:
        return jsonify({"error": "Cita no encontrada."}), 404

    # Control de acceso
    if not current_user.es_administrador() and cita.id_cliente != current_user.id:
        return jsonify({"error": "Acceso denegado."}), 403

    if not current_user.es_administrador() and cita.estado in ("atendida", "cancelada"):
        return jsonify({"error": "No se puede modificar una cita atendida o cancelada."}), 422

    datos = request.get_json()
    if not datos:
        return jsonify({"error": "Datos inválidos"}), 400

    # Actualizar fecha/hora si se proporciona
    fecha_hora_str = datos.get("fecha_hora")
    if fecha_hora_str:
        try:
            nueva_fecha = datetime.fromisoformat(fecha_hora_str)
        except ValueError:
            return jsonify({"error": "Formato de fecha inválido."}), 422

        # Verificar conflicto (excluyendo la cita actual)
        conflicto = Cita.query.filter(
            Cita.id_estilista == datos.get("id_estilista", cita.id_estilista),
            Cita.fecha_hora == nueva_fecha,
            Cita.estado.in_(["pendiente", "confirmada"]),
            Cita.id != id,
        ).first()
        if conflicto:
            return jsonify({"error": "El estilista ya tiene una cita en ese horario."}), 409
        cita.fecha_hora = nueva_fecha

    if "id_servicio" in datos:
        cita.id_servicio = datos["id_servicio"]
    if "id_estilista" in datos:
        cita.id_estilista = datos["id_estilista"]
    if "notas" in datos:
        cita.notas = datos["notas"]

    db.session.commit()
    return jsonify(cita.a_dict()), 200


@bp_citas.route("/api/citas/<int:id>/estado", methods=["PATCH"])
@login_required
def api_cambiar_estado_cita(id: int):
    """Cambia el estado de una cita."""
    cita = db.session.get(Cita, id)
    if not cita:
        return jsonify({"error": "Cita no encontrada."}), 404

    datos = request.get_json()
    nuevo_estado = datos.get("estado", "")

    if nuevo_estado not in ESTADOS_VALIDOS:
        return jsonify({"error": f"Estado inválido. Valores aceptados: {', '.join(ESTADOS_VALIDOS)}"}), 422

    # Clientes solo pueden cancelar sus propias citas pendientes o confirmadas
    if not current_user.es_administrador():
        if cita.id_cliente != current_user.id:
            return jsonify({"error": "Acceso denegado."}), 403
        if nuevo_estado != "cancelada":
            return jsonify({"error": "Los clientes solo pueden cancelar sus citas."}), 422
        if cita.estado in ("atendida", "cancelada"):
            return jsonify({"error": "No se puede cancelar una cita ya atendida o cancelada."}), 422

    cita.estado = nuevo_estado
    db.session.commit()
    return jsonify(cita.a_dict()), 200


@bp_citas.route("/api/citas/<int:id>", methods=["DELETE"])
@login_required
def api_eliminar_cita(id: int):
    """Elimina una cita. Solo administradores."""
    if not current_user.es_administrador():
        return jsonify({"error": "Acceso denegado."}), 403

    cita = db.session.get(Cita, id)
    if not cita:
        return jsonify({"error": "Cita no encontrada."}), 404

    db.session.delete(cita)
    db.session.commit()
    return jsonify({"mensaje": "Cita eliminada correctamente."}), 200
