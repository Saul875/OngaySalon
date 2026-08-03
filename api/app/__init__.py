"""
Paquete principal de la aplicación Ongay Salón.
Usa el patrón Application Factory para mayor flexibilidad.
"""
import os
import click
from flask import Flask
from app.extensiones import db, migrate, login_manager


def crear_app(config: dict | None = None) -> Flask:
    """Factory de la aplicación Flask."""
    app = Flask(
        __name__,
        static_folder="static",
        template_folder="templates",
    )

    # ── Configuración base ──────────────────────────────────────────────────
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "cambia-esta-clave-en-produccion")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL",
        "sqlite:///ongay_salon.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    if config:
        app.config.update(config)

    # ── Inicializar extensiones ─────────────────────────────────────────────
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    # ── Cargar usuario para flask-login ─────────────────────────────────────
    from app.modelos.usuario import Usuario

    @login_manager.user_loader
    def cargar_usuario(user_id: str):
        return db.session.get(Usuario, int(user_id))

    # ── Registrar blueprints ────────────────────────────────────────────────
    from app.rutas.autenticacion import bp_auth
    from app.rutas.servicios import bp_servicios
    from app.rutas.estilistas import bp_estilistas
    from app.rutas.citas import bp_citas
    from app.rutas.clientes import bp_clientes
    from app.rutas.estadisticas import bp_estadisticas
    from app.rutas.reportes import bp_reportes

    app.register_blueprint(bp_auth)
    app.register_blueprint(bp_servicios)
    app.register_blueprint(bp_estilistas)
    app.register_blueprint(bp_citas)
    app.register_blueprint(bp_clientes)
    app.register_blueprint(bp_estadisticas)
    app.register_blueprint(bp_reportes)

    # ── Auto-creación de tablas y datos iniciales al arrancar ───────────────
    with app.app_context():
        from app.modelos import Usuario, Servicio, Estilista, Cita
        db.create_all()
        _cargar_datos_semilla()

    # ── Comando CLI para inicializar la base de datos con datos de ejemplo ──
    @app.cli.command("inicializar-bd")
    def inicializar_bd():
        """Crea las tablas y carga datos de ejemplo en la base de datos."""
        click.echo("Creando tablas...")
        db.create_all()
        click.echo("Cargando datos de ejemplo...")
        _cargar_datos_semilla()
        click.echo("¡Base de datos inicializada con éxito!")

    return app


def _cargar_datos_semilla():
    """Inserta datos de ejemplo si la base de datos está vacía."""
    from app.modelos.usuario import Usuario
    from app.modelos.servicio import Servicio
    from app.modelos.estilista import Estilista
    from app.modelos.cita import Cita
    from datetime import datetime, timedelta, timezone

    # No volver a cargar si ya hay datos
    if Usuario.query.first():
        click.echo("La base de datos ya tiene datos. Omitiendo semilla.")
        return

    ahora = datetime.now(timezone.utc)

    # ── Administrador ───────────────────────────────────────────────────────
    admin = Usuario(nombre="Administrador Ongay", correo="admin@ongaysalon.com",
                    telefono="5512345678", rol="administrador")
    admin.establecer_contrasena("Admin1234")
    db.session.add(admin)

    # ── Clientes ────────────────────────────────────────────────────────────
    clientes_data = [
        ("María García", "maria.garcia@email.com", "5598765432"),
        ("Carlos López", "carlos.lopez@email.com", "5587654321"),
        ("Ana Torres", "ana.torres@email.com", "5576543210"),
    ]
    clientes = []
    for nombre, correo, tel in clientes_data:
        c = Usuario(nombre=nombre, correo=correo, telefono=tel, rol="cliente")
        c.establecer_contrasena("Cliente123")
        db.session.add(c)
        clientes.append(c)

    # ── Estilistas ──────────────────────────────────────────────────────────
    estilistas_data = [
        ("Valentina Ruiz", "Colorimetría y Tintes", "09:00", "18:00"),
        ("Roberto Méndez", "Cortes y Barba", "10:00", "19:00"),
        ("Sofía Castillo", "Tratamientos y Keratina", "09:00", "17:00"),
    ]
    estilistas = []
    for nombre, esp, inicio, fin in estilistas_data:
        e = Estilista(nombre=nombre, especialidad=esp,
                      horario_inicio=inicio, horario_fin=fin, disponible=True)
        db.session.add(e)
        estilistas.append(e)

    # ── Servicios ───────────────────────────────────────────────────────────
    servicios_data = [
        ("Corte y Peinado", "Diseño de corte personalizado seguido de un peinado profesional.", 60, 850.0),
        ("Colorimetría Global", "Cambio de color completo con técnicas avanzadas y productos premium.", 120, 2450.0),
        ("Tratamiento de Keratina", "Alisado progresivo e hidratación profunda para cabello sedoso.", 180, 3200.0),
        ("Manicura Spa", "Manicura completa con exfoliación, masaje y esmaltado permanente.", 60, 450.0),
        ("Pedicura Premium", "Pedicura completa con tratamiento de talones y esmaltado.", 75, 550.0),
        ("Tratamiento Facial", "Limpieza profunda, hidratación e iluminación del rostro.", 90, 1200.0),
    ]
    servicios = []
    for nombre, desc, dur, precio in servicios_data:
        s = Servicio(nombre=nombre, descripcion=desc,
                     duracion_minutos=dur, precio=precio, activo=True)
        db.session.add(s)
        servicios.append(s)

    # Necesitamos hacer flush para obtener IDs antes de crear citas
    db.session.flush()

    # ── Citas de ejemplo ────────────────────────────────────────────────────
    citas_data = [
        # (cliente_idx, servicio_idx, estilista_idx, dias_desde_ahora, estado, notas)
        (0, 0, 1, 3, "pendiente", "Primera vez"),
        (0, 1, 0, 7, "confirmada", "Le gusta el balayage"),
        (1, 3, 2, -7, "atendida", ""),
        (1, 0, 1, -14, "atendida", ""),
        (2, 2, 2, 5, "confirmada", "Alergia a ciertos productos"),
        (2, 5, 0, -3, "atendida", ""),
        (0, 4, 2, -21, "atendida", ""),
        (1, 5, 0, -30, "cancelada", "Cliente no se presentó"),
        (2, 1, 0, 14, "pendiente", ""),
        (0, 2, 2, -5, "atendida", "Excelente resultado"),
    ]

    for cli_idx, srv_idx, est_idx, dias, estado, notas in citas_data:
        fecha = ahora + timedelta(days=dias)
        fecha = fecha.replace(hour=10 + (cli_idx * 2), minute=0, second=0, microsecond=0)
        cita = Cita(
            id_cliente=clientes[cli_idx].id,
            id_servicio=servicios[srv_idx].id,
            id_estilista=estilistas[est_idx].id,
            fecha_hora=fecha,
            estado=estado,
            notas=notas,
        )
        db.session.add(cita)

    db.session.commit()
    click.echo("Datos de ejemplo cargados correctamente.")
