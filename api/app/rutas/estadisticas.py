"""
Rutas de la API para estadísticas del salón (solo administradores).
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app.extensiones import db
from app.modelos.cita import Cita
from app.modelos.usuario import Usuario
from app.modelos.servicio import Servicio
from app.modelos.estilista import Estilista
from sqlalchemy import func
from datetime import datetime, timedelta, timezone

bp_estadisticas = Blueprint("estadisticas", __name__)


@bp_estadisticas.route("/api/estadisticas", methods=["GET"])
@login_required
def api_estadisticas():
    """
    Retorna estadísticas del salón.
    Parámetros opcionales: periodo (semana|mes|año|personalizado), fecha_inicio, fecha_fin
    """
    if not current_user.es_administrador():
        return jsonify({"error": "Acceso denegado."}), 403

    ahora = datetime.now(timezone.utc)
    periodo = request.args.get("periodo", "mes")

    # Calcular rango de fechas según periodo
    if periodo == "semana":
        inicio = ahora - timedelta(days=7)
        fin = ahora
    elif periodo == "año":
        inicio = ahora.replace(month=1, day=1, hour=0, minute=0, second=0)
        fin = ahora
    elif periodo == "personalizado":
        fecha_inicio_str = request.args.get("fecha_inicio")
        fecha_fin_str = request.args.get("fecha_fin")
        try:
            inicio = datetime.strptime(fecha_inicio_str, "%Y-%m-%d")
            fin = datetime.strptime(fecha_fin_str, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
        except (ValueError, TypeError):
            return jsonify({"error": "Fechas inválidas para periodo personalizado."}), 422
    else:  # mes por defecto
        inicio = ahora.replace(day=1, hour=0, minute=0, second=0)
        fin = ahora

    # ── Tarjetas resumen ────────────────────────────────────────────────────
    citas_periodo = Cita.query.filter(
        Cita.fecha_hora >= inicio,
        Cita.fecha_hora <= fin,
    )

    total_citas = citas_periodo.count()
    atendidas = citas_periodo.filter_by(estado="atendida").count()
    canceladas = citas_periodo.filter_by(estado="cancelada").count()
    pendientes = citas_periodo.filter_by(estado="pendiente").count()
    confirmadas = citas_periodo.filter_by(estado="confirmada").count()

    # Ingresos: suma de precios de servicios de citas atendidas
    ingresos_q = db.session.query(func.sum(Servicio.precio)).join(
        Cita, Cita.id_servicio == Servicio.id
    ).filter(
        Cita.estado == "atendida",
        Cita.fecha_hora >= inicio,
        Cita.fecha_hora <= fin,
    ).scalar() or 0

    # ── Citas de hoy (para el panel principal) ──────────────────────────────
    hoy = ahora.replace(hour=0, minute=0, second=0, microsecond=0)
    manana = hoy + timedelta(days=1)
    citas_hoy = Cita.query.filter(
        Cita.fecha_hora >= hoy,
        Cita.fecha_hora < manana,
    ).count()

    clientes_registrados = Usuario.query.filter_by(rol="cliente").count()

    # ── Citas por día ───────────────────────────────────────────────────────
    citas_por_dia = db.session.query(
        func.date(Cita.fecha_hora).label("fecha"),
        func.count(Cita.id).label("total"),
    ).filter(
        Cita.fecha_hora >= inicio,
        Cita.fecha_hora <= fin,
    ).group_by(func.date(Cita.fecha_hora)).order_by("fecha").all()

    grafica_dias = [
        {"fecha": str(r.fecha), "total": r.total}
        for r in citas_por_dia
    ]

    # ── Servicios más solicitados ────────────────────────────────────────────
    servicios_top = db.session.query(
        Servicio.nombre,
        func.count(Cita.id).label("total"),
    ).join(Cita, Cita.id_servicio == Servicio.id).filter(
        Cita.fecha_hora >= inicio,
        Cita.fecha_hora <= fin,
    ).group_by(Servicio.nombre).order_by(func.count(Cita.id).desc()).limit(6).all()

    grafica_servicios = [{"nombre": r.nombre, "total": r.total} for r in servicios_top]

    # ── Desempeño de estilistas ──────────────────────────────────────────────
    estilistas_perf = db.session.query(
        Estilista.nombre,
        func.count(Cita.id).label("citas_atendidas"),
        func.sum(Servicio.precio).label("ingresos"),
    ).join(Cita, Cita.id_estilista == Estilista.id).join(
        Servicio, Servicio.id == Cita.id_servicio
    ).filter(
        Cita.estado == "atendida",
        Cita.fecha_hora >= inicio,
        Cita.fecha_hora <= fin,
    ).group_by(Estilista.nombre).order_by(func.count(Cita.id).desc()).all()

    tabla_estilistas = [
        {"nombre": r.nombre, "citas_atendidas": r.citas_atendidas, "ingresos": float(r.ingresos or 0)}
        for r in estilistas_perf
    ]

    return jsonify({
        "periodo": {"inicio": inicio.isoformat(), "fin": fin.isoformat()},
        "resumen": {
            "total_citas": total_citas,
            "atendidas": atendidas,
            "canceladas": canceladas,
            "pendientes": pendientes,
            "confirmadas": confirmadas,
            "ingresos": float(ingresos_q),
            "citas_hoy": citas_hoy,
            "clientes_registrados": clientes_registrados,
        },
        "grafica_dias": grafica_dias,
        "grafica_servicios": grafica_servicios,
        "tabla_estilistas": tabla_estilistas,
    }), 200
