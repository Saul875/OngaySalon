"""
Rutas de la API para gestión de clientes (solo administradores).
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app.extensiones import db
from app.modelos.usuario import Usuario
from app.modelos.cita import Cita

bp_clientes = Blueprint("clientes", __name__)


def _solo_admin():
    if not current_user.es_administrador():
        return jsonify({"error": "Acceso denegado."}), 403
    return None


@bp_clientes.route("/api/clientes", methods=["GET"])
@login_required
def api_listar_clientes():
    """Lista todos los clientes registrados. Solo administradores."""
    error = _solo_admin()
    if error:
        return error

    busqueda = request.args.get("q", "").strip()
    query = Usuario.query.filter_by(rol="cliente")

    if busqueda:
        query = query.filter(
            (Usuario.nombre.ilike(f"%{busqueda}%")) |
            (Usuario.correo.ilike(f"%{busqueda}%")) |
            (Usuario.telefono.ilike(f"%{busqueda}%"))
        )

    clientes = query.order_by(Usuario.nombre).all()

    # Enriquecer con estadísticas de citas
    resultado = []
    for c in clientes:
        total_citas = Cita.query.filter_by(id_cliente=c.id).count()
        ultima = Cita.query.filter_by(
            id_cliente=c.id, estado="atendida"
        ).order_by(Cita.fecha_hora.desc()).first()

        datos = c.a_dict()
        datos["total_citas"] = total_citas
        datos["ultima_visita"] = ultima.fecha_hora.isoformat() if ultima else None
        resultado.append(datos)

    return jsonify(resultado), 200


@bp_clientes.route("/api/clientes", methods=["POST"])
@login_required
def api_crear_cliente():
    """Crea un nuevo cliente desde el panel de administración."""
    error = _solo_admin()
    if error:
        return error

    datos = request.get_json()
    if not datos:
        return jsonify({"error": "Datos inválidos"}), 400

    nombre = datos.get("nombre", "").strip()
    correo = datos.get("correo", "").strip().lower()
    telefono = datos.get("telefono", "").strip()
    contrasena = datos.get("contrasena", "Cliente123")

    if not nombre or not correo:
        return jsonify({"error": "Nombre y correo son obligatorios."}), 422

    if Usuario.query.filter_by(correo=correo).first():
        return jsonify({"error": "Ya existe una cuenta con este correo."}), 409

    usuario = Usuario(nombre=nombre, correo=correo, telefono=telefono, rol="cliente")
    usuario.establecer_contrasena(contrasena)
    db.session.add(usuario)
    db.session.commit()
    return jsonify(usuario.a_dict()), 201


@bp_clientes.route("/api/clientes/<int:id>", methods=["PUT"])
@login_required
def api_actualizar_cliente(id: int):
    """Actualiza datos de un cliente. Solo administradores."""
    error = _solo_admin()
    if error:
        return error

    cliente = db.session.get(Usuario, id)
    if not cliente or cliente.rol != "cliente":
        return jsonify({"error": "Cliente no encontrado."}), 404

    datos = request.get_json()
    if not datos:
        return jsonify({"error": "Datos inválidos"}), 400

    cliente.nombre = datos.get("nombre", cliente.nombre).strip()
    cliente.telefono = datos.get("telefono", cliente.telefono)

    # Cambiar correo solo si no está en uso por otro usuario
    nuevo_correo = datos.get("correo", "").strip().lower()
    if nuevo_correo and nuevo_correo != cliente.correo:
        if Usuario.query.filter_by(correo=nuevo_correo).first():
            return jsonify({"error": "El correo ya está en uso."}), 409
        cliente.correo = nuevo_correo

    db.session.commit()
    return jsonify(cliente.a_dict()), 200


@bp_clientes.route("/api/clientes/<int:id>/historial", methods=["GET"])
@login_required
def api_historial_cliente(id: int):
    """Retorna el historial de citas de un cliente."""
    # El cliente solo puede ver su propio historial
    if not current_user.es_administrador() and current_user.id != id:
        return jsonify({"error": "Acceso denegado."}), 403

    cliente = db.session.get(Usuario, id)
    if not cliente:
        return jsonify({"error": "Cliente no encontrado."}), 404

    citas = Cita.query.filter_by(id_cliente=id).order_by(Cita.fecha_hora.desc()).all()
    return jsonify({
        "cliente": cliente.a_dict(),
        "citas": [c.a_dict() for c in citas],
    }), 200


@bp_clientes.route("/api/perfil", methods=["PUT"])
@login_required
def api_actualizar_perfil():
    """Permite al usuario actualizar su propio perfil."""
    datos = request.get_json()
    if not datos:
        return jsonify({"error": "Datos inválidos"}), 400

    current_user.nombre = datos.get("nombre", current_user.nombre).strip()
    current_user.telefono = datos.get("telefono", current_user.telefono)

    nuevo_correo = datos.get("correo", "").strip().lower()
    if nuevo_correo and nuevo_correo != current_user.correo:
        if Usuario.query.filter_by(correo=nuevo_correo).first():
            return jsonify({"error": "El correo ya está en uso."}), 409
        current_user.correo = nuevo_correo

    db.session.commit()
    return jsonify({"mensaje": "Perfil actualizado.", "usuario": current_user.a_dict()}), 200


@bp_clientes.route("/api/perfil/contrasena", methods=["PUT"])
@login_required
def api_cambiar_contrasena():
    """Permite al usuario cambiar su contraseña."""
    datos = request.get_json()
    if not datos:
        return jsonify({"error": "Datos inválidos"}), 400

    contrasena_actual = datos.get("contrasena_actual", "")
    nueva_contrasena = datos.get("nueva_contrasena", "")
    confirmar = datos.get("confirmar_contrasena", "")

    if not current_user.verificar_contrasena(contrasena_actual):
        return jsonify({"error": "La contraseña actual es incorrecta."}), 401
    if len(nueva_contrasena) < 8:
        return jsonify({"error": "La nueva contraseña debe tener al menos 8 caracteres."}), 422
    if nueva_contrasena != confirmar:
        return jsonify({"error": "Las contraseñas no coinciden."}), 422

    current_user.establecer_contrasena(nueva_contrasena)
    db.session.commit()
    return jsonify({"mensaje": "Contraseña actualizada correctamente."}), 200
