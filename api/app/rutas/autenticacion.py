"""
Rutas de autenticación: registro, inicio de sesión y cierre de sesión.
"""
from flask import (
    Blueprint, request, jsonify, render_template,
    redirect, url_for, session
)
from flask_login import login_user, logout_user, login_required, current_user
from app.extensiones import db
from app.modelos.usuario import Usuario

bp_auth = Blueprint("autenticacion", __name__)


# ── Vistas HTML ─────────────────────────────────────────────────────────────

@bp_auth.route("/")
def vista_inicio():
    """Página pública de inicio del salón."""
    if current_user.is_authenticated:
        if current_user.es_administrador():
            return redirect(url_for("autenticacion.vista_panel_admin"))
        return redirect(url_for("autenticacion.vista_panel_cliente"))
    return render_template("inicio.html")


@bp_auth.route("/iniciar-sesion")
def vista_iniciar_sesion():
    """Página de inicio de sesión."""
    if current_user.is_authenticated:
        return redirect(url_for("autenticacion.vista_inicio"))
    return render_template("iniciar_sesion.html")


@bp_auth.route("/registro")
def vista_registro():
    """Página de registro de nuevos clientes."""
    if current_user.is_authenticated:
        return redirect(url_for("autenticacion.vista_inicio"))
    return render_template("registro.html")


@bp_auth.route("/panel")
@login_required
def vista_panel_cliente():
    """Panel principal del cliente."""
    if current_user.es_administrador():
        return redirect(url_for("autenticacion.vista_panel_admin"))
    return render_template("inicio_cliente.html", usuario=current_user)


@bp_auth.route("/administrador")
@login_required
def vista_panel_admin():
    """Panel de administración."""
    if not current_user.es_administrador():
        return redirect(url_for("autenticacion.vista_panel_cliente"))
    return render_template("administrador/panel.html", usuario=current_user)


@bp_auth.route("/mis-citas")
@login_required
def vista_mis_citas():
    """Vista de citas del cliente."""
    if current_user.es_administrador():
        return redirect(url_for("autenticacion.vista_panel_admin"))
    return render_template("mis_citas.html", usuario=current_user)


@bp_auth.route("/historial")
@login_required
def vista_historial():
    """Vista del historial de citas del cliente."""
    if current_user.es_administrador():
        return redirect(url_for("autenticacion.vista_panel_admin"))
    return render_template("historial.html", usuario=current_user)


@bp_auth.route("/agendar-cita")
@login_required
def vista_agendar_cita():
    """Flujo para agendar una nueva cita."""
    if current_user.es_administrador():
        return redirect(url_for("autenticacion.vista_panel_admin"))
    return render_template("agendar_cita.html", usuario=current_user)


@bp_auth.route("/perfil")
@login_required
def vista_perfil():
    """Vista del perfil del usuario."""
    return render_template("perfil.html", usuario=current_user)


# ── Vistas de administrador ─────────────────────────────────────────────────

@bp_auth.route("/administrador/agenda")
@login_required
def vista_admin_agenda():
    if not current_user.es_administrador():
        return redirect(url_for("autenticacion.vista_panel_cliente"))
    return render_template("administrador/agenda.html", usuario=current_user)


@bp_auth.route("/administrador/clientes")
@login_required
def vista_admin_clientes():
    if not current_user.es_administrador():
        return redirect(url_for("autenticacion.vista_panel_cliente"))
    return render_template("administrador/clientes.html", usuario=current_user)


@bp_auth.route("/administrador/servicios")
@login_required
def vista_admin_servicios():
    if not current_user.es_administrador():
        return redirect(url_for("autenticacion.vista_panel_cliente"))
    return render_template("administrador/servicios.html", usuario=current_user)


@bp_auth.route("/administrador/estilistas")
@login_required
def vista_admin_estilistas():
    if not current_user.es_administrador():
        return redirect(url_for("autenticacion.vista_panel_cliente"))
    return render_template("administrador/estilistas.html", usuario=current_user)


@bp_auth.route("/administrador/estadisticas")
@login_required
def vista_admin_estadisticas():
    if not current_user.es_administrador():
        return redirect(url_for("autenticacion.vista_panel_cliente"))
    return render_template("administrador/estadisticas.html", usuario=current_user)


@bp_auth.route("/administrador/reportes")
@login_required
def vista_admin_reportes():
    if not current_user.es_administrador():
        return redirect(url_for("autenticacion.vista_panel_cliente"))
    return render_template("administrador/reportes.html", usuario=current_user)


# ── API REST ─────────────────────────────────────────────────────────────────

@bp_auth.route("/api/autenticacion/registro", methods=["POST"])
def api_registro():
    """Registra un nuevo cliente."""
    datos = request.get_json()
    if not datos:
        return jsonify({"error": "Datos inválidos"}), 400

    nombre = datos.get("nombre", "").strip()
    correo = datos.get("correo", "").strip().lower()
    telefono = datos.get("telefono", "").strip()
    contrasena = datos.get("contrasena", "")
    confirmar = datos.get("confirmar_contrasena", "")

    # Validaciones
    errores = []
    if not nombre:
        errores.append("El nombre es obligatorio.")
    if not correo or "@" not in correo:
        errores.append("El correo no es válido.")
    if not contrasena or len(contrasena) < 8:
        errores.append("La contraseña debe tener al menos 8 caracteres.")
    if contrasena != confirmar:
        errores.append("Las contraseñas no coinciden.")
    if errores:
        return jsonify({"error": "; ".join(errores)}), 422

    if Usuario.query.filter_by(correo=correo).first():
        return jsonify({"error": "Ya existe una cuenta con este correo."}), 409

    usuario = Usuario(nombre=nombre, correo=correo, telefono=telefono, rol="cliente")
    usuario.establecer_contrasena(contrasena)
    db.session.add(usuario)
    db.session.commit()

    login_user(usuario, remember=True)
    return jsonify({"mensaje": "Cuenta creada exitosamente.", "usuario": usuario.a_dict()}), 201


@bp_auth.route("/api/autenticacion/iniciar-sesion", methods=["POST"])
def api_iniciar_sesion():
    """Inicia sesión con correo y contraseña."""
    datos = request.get_json()
    if not datos:
        return jsonify({"error": "Datos inválidos"}), 400

    correo = datos.get("correo", "").strip().lower()
    contrasena = datos.get("contrasena", "")
    recordar = datos.get("recordar", False)

    usuario = Usuario.query.filter_by(correo=correo).first()
    if not usuario or not usuario.verificar_contrasena(contrasena):
        return jsonify({"error": "Correo o contraseña incorrectos."}), 401

    login_user(usuario, remember=recordar)
    return jsonify({
        "mensaje": "Sesión iniciada correctamente.",
        "usuario": usuario.a_dict(),
        "redirigir": "/administrador" if usuario.es_administrador() else "/panel"
    }), 200


@bp_auth.route("/api/autenticacion/cerrar-sesion", methods=["POST"])
@login_required
def api_cerrar_sesion():
    """Cierra la sesión del usuario actual."""
    logout_user()
    return jsonify({"mensaje": "Sesión cerrada.", "redirigir": "/iniciar-sesion"}), 200
