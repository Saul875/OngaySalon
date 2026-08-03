"""
Rutas de la API para reportes del salón (solo administradores).
Incluye generación de PDF con fpdf2.
"""
from flask import Blueprint, request, jsonify, make_response
from flask_login import login_required, current_user
from app.extensiones import db
from app.modelos.cita import Cita
from app.modelos.usuario import Usuario
from app.modelos.servicio import Servicio
from app.modelos.estilista import Estilista
from sqlalchemy import func
from datetime import datetime, timezone
from io import BytesIO

bp_reportes = Blueprint("reportes", __name__)


def _solo_admin():
    if not current_user.es_administrador():
        return jsonify({"error": "Acceso denegado."}), 403
    return None


def _obtener_filtros():
    """Extrae y valida los filtros de la solicitud."""
    fecha_inicio_str = request.args.get("fecha_inicio")
    fecha_fin_str = request.args.get("fecha_fin")
    tipo = request.args.get("tipo", "citas")
    estilista_id = request.args.get("estilista_id", type=int)
    servicio_id = request.args.get("servicio_id", type=int)
    estado = request.args.get("estado")

    ahora = datetime.now(timezone.utc)
    try:
        inicio = datetime.strptime(fecha_inicio_str, "%Y-%m-%d") if fecha_inicio_str else ahora.replace(day=1)
        fin = datetime.strptime(fecha_fin_str, "%Y-%m-%d").replace(hour=23, minute=59, second=59) if fecha_fin_str else ahora
    except ValueError:
        inicio = ahora.replace(day=1)
        fin = ahora

    return {
        "inicio": inicio,
        "fin": fin,
        "tipo": tipo,
        "estilista_id": estilista_id,
        "servicio_id": servicio_id,
        "estado": estado,
    }


def _construir_datos_reporte(filtros: dict) -> dict:
    """Genera los datos del reporte según los filtros."""
    tipo = filtros["tipo"]
    inicio = filtros["inicio"]
    fin = filtros["fin"]

    base_citas = Cita.query.filter(
        Cita.fecha_hora >= inicio,
        Cita.fecha_hora <= fin,
    )
    if filtros["estilista_id"]:
        base_citas = base_citas.filter_by(id_estilista=filtros["estilista_id"])
    if filtros["servicio_id"]:
        base_citas = base_citas.filter_by(id_servicio=filtros["servicio_id"])
    if filtros["estado"]:
        base_citas = base_citas.filter_by(estado=filtros["estado"])

    if tipo == "citas":
        registros = [c.a_dict() for c in base_citas.order_by(Cita.fecha_hora.desc()).all()]
        columnas = ["Fecha", "Cliente", "Servicio", "Estilista", "Estado"]

    elif tipo == "ingresos":
        citas_atendidas = base_citas.filter_by(estado="atendida").all()
        ingresos_total = sum(c.servicio.precio for c in citas_atendidas if c.servicio)
        registros = [
            {
                "fecha": c.fecha_hora.strftime("%d/%m/%Y %H:%M"),
                "cliente": c.cliente.nombre if c.cliente else "",
                "servicio": c.servicio.nombre if c.servicio else "",
                "precio": f"${c.servicio.precio:,.2f}" if c.servicio else "$0.00",
                "estilista": c.estilista.nombre if c.estilista else "",
            }
            for c in citas_atendidas
        ]
        columnas = ["Fecha", "Cliente", "Servicio", "Precio", "Estilista"]

    elif tipo == "clientes":
        clientes = Usuario.query.filter_by(rol="cliente").order_by(Usuario.nombre).all()
        registros = []
        for cl in clientes:
            total = Cita.query.filter_by(id_cliente=cl.id).count()
            registros.append({
                "nombre": cl.nombre,
                "correo": cl.correo,
                "telefono": cl.telefono or "",
                "total_citas": total,
                "registro": cl.fecha_registro.strftime("%d/%m/%Y") if cl.fecha_registro else "",
            })
        columnas = ["Nombre", "Correo", "Teléfono", "Total Citas", "Fecha Registro"]

    elif tipo == "servicios":
        servicios_stats = db.session.query(
            Servicio.nombre,
            func.count(Cita.id).label("total"),
            func.sum(Servicio.precio).label("ingresos"),
        ).join(Cita, Cita.id_servicio == Servicio.id).filter(
            Cita.fecha_hora >= inicio,
            Cita.fecha_hora <= fin,
        ).group_by(Servicio.nombre).order_by(func.count(Cita.id).desc()).all()
        registros = [
            {"servicio": r.nombre, "total_citas": r.total, "ingresos": f"${float(r.ingresos or 0):,.2f}"}
            for r in servicios_stats
        ]
        columnas = ["Servicio", "Total Citas", "Ingresos Generados"]

    elif tipo == "estilistas":
        est_stats = db.session.query(
            Estilista.nombre,
            func.count(Cita.id).label("citas"),
            func.sum(Servicio.precio).label("ingresos"),
        ).join(Cita, Cita.id_estilista == Estilista.id).join(
            Servicio, Servicio.id == Cita.id_servicio
        ).filter(
            Cita.estado == "atendida",
            Cita.fecha_hora >= inicio,
            Cita.fecha_hora <= fin,
        ).group_by(Estilista.nombre).order_by(func.count(Cita.id).desc()).all()
        registros = [
            {"estilista": r.nombre, "citas_atendidas": r.citas, "ingresos": f"${float(r.ingresos or 0):,.2f}"}
            for r in est_stats
        ]
        columnas = ["Estilista", "Citas Atendidas", "Ingresos Generados"]
    else:
        registros = []
        columnas = []

    return {
        "tipo": tipo,
        "periodo": {"inicio": inicio.strftime("%d/%m/%Y"), "fin": fin.strftime("%d/%m/%Y")},
        "total_registros": len(registros),
        "columnas": columnas,
        "registros": registros,
    }


@bp_reportes.route("/api/reportes", methods=["GET"])
@login_required
def api_reportes():
    """Genera datos de reporte según los filtros."""
    error = _solo_admin()
    if error:
        return error

    filtros = _obtener_filtros()
    datos = _construir_datos_reporte(filtros)
    return jsonify(datos), 200


@bp_reportes.route("/api/reportes/pdf", methods=["GET"])
@login_required
def api_reportes_pdf():
    """Genera y descarga un reporte en formato PDF."""
    error = _solo_admin()
    if error:
        return error

    from fpdf import FPDF

    filtros = _obtener_filtros()
    datos = _construir_datos_reporte(filtros)

    # ── Construir PDF ───────────────────────────────────────────────────────
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Encabezado
    pdf.set_fill_color(212, 175, 55)  # Dorado
    pdf.set_text_color(18, 18, 18)
    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(0, 14, "Ongay Salon", ln=True, align="C", fill=True)

    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "B", 13)
    tipos_es = {
        "citas": "Reporte de Citas",
        "ingresos": "Reporte de Ingresos",
        "clientes": "Reporte de Clientes",
        "servicios": "Servicios Mas Solicitados",
        "estilistas": "Desempeno de Estilistas",
    }
    pdf.ln(6)
    pdf.cell(0, 8, tipos_es.get(datos["tipo"], "Reporte"), ln=True, align="C")

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 6,
             f"Periodo: {datos['periodo']['inicio']} - {datos['periodo']['fin']}  |  "
             f"Total de registros: {datos['total_registros']}",
             ln=True, align="C")
    pdf.ln(8)

    # Tabla
    if datos["registros"]:
        columnas = datos["columnas"]
        num_cols = len(columnas)
        col_width = (pdf.w - pdf.l_margin - pdf.r_margin) / num_cols

        # Cabecera de tabla
        pdf.set_fill_color(30, 30, 30)
        pdf.set_text_color(212, 175, 55)
        pdf.set_font("Helvetica", "B", 9)
        for col in columnas:
            pdf.cell(col_width, 9, col[:20], border=0, fill=True, align="C")
        pdf.ln()

        # Filas
        pdf.set_text_color(30, 30, 30)
        pdf.set_font("Helvetica", "", 8)
        fill_toggle = False
        for reg in datos["registros"]:
            if fill_toggle:
                pdf.set_fill_color(240, 240, 240)
            else:
                pdf.set_fill_color(255, 255, 255)
            fill_toggle = not fill_toggle

            valores = list(reg.values())
            for val in valores:
                texto = str(val)[:25] if val else ""
                pdf.cell(col_width, 7, texto, border=0, fill=True, align="C")
            pdf.ln()
    else:
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(120, 120, 120)
        pdf.cell(0, 10, "No se encontraron registros para los filtros seleccionados.", ln=True, align="C")

    # Pie de página
    pdf.ln(10)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(150, 150, 150)
    pdf.cell(0, 6,
             f"Generado el {datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')} UTC - Ongay Salon",
             ln=True, align="C")

    # Enviar como descarga
    pdf_bytes = pdf.output()
    nombre_archivo = f"reporte_{datos['tipo']}_{filtros['inicio'].strftime('%Y%m%d')}.pdf"

    response = make_response(bytes(pdf_bytes))
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = f"attachment; filename={nombre_archivo}"
    return response
