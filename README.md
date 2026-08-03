# Ongay Salón — Aplicación de Gestión de Citas

Aplicación de escritorio web completa y funcional para gestionar las citas y administración del salón de belleza **Ongay Salón**.

## Tecnologías Utilizadas

- **Backend**: Python con Flask 3, Flask-SQLAlchemy, Flask-Migrate, Flask-Login.
- **Base de Datos**: SQLite3 en `api/instance/ongay_salon.db`.
- **Frontend**: HTML5, CSS3, JavaScript ES6 (Fetch API), Tailwind CSS (CDN), Chart.js.
- **Reportes**: `fpdf2` para la generación de reportes en PDF.
- **Despliegue / Contenedores**: Docker y Docker Compose (persistencia con volumen montado).

---

## Estructura del Proyecto

```text
OngaySalon/
├── api/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── extensiones.py
│   │   ├── modelos/
│   │   │   ├── usuario.py
│   │   │   ├── servicio.py
│   │   │   ├── estilista.py
│   │   │   └── cita.py
│   │   ├── rutas/
│   │   │   ├── autenticacion.py
│   │   │   ├── clientes.py
│   │   │   ├── servicios.py
│   │   │   ├── estilistas.py
│   │   │   ├── citas.py
│   │   │   ├── estadisticas.py
│   │   │   └── reportes.py
│   │   ├── static/
│   │   └── templates/
│   │       ├── base.html
│   │       ├── base_cliente.html
│   │       ├── base_admin.html
│   │       ├── inicio.html
│   │       ├── iniciar_sesion.html
│   │       ├── registro.html
│   │       ├── agendar_cita.html
│   │       ├── mis_citas.html
│   │       ├── historial.html
│   │       ├── perfil.html
│   │       └── administrador/
│   │           ├── panel.html
│   │           ├── agenda.html
│   │           ├── clientes.html
│   │           ├── servicios.html
│   │           ├── estilistas.html
│   │           ├── estadisticas.html
│   │           └── reportes.html
│   ├── instance/
│   ├── ejecutar.py
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## Ejecución con Docker Compose

1. Clona o abre la carpeta del proyecto.
2. Ejecuta el contenedor con Docker Compose:

```bash
docker compose up --build
```

3. Inicializa la base de datos con datos de prueba (semilla):

```bash
docker compose exec api flask inicializar-bd
```

4. Abre tu navegador e ingresa a: `http://localhost:5000`

---

## Ejecución Local sin Docker

1. Navega a la carpeta `api/`:

```bash
cd api
```

2. Crea y activa un entorno virtual de Python:

```bash
python -m venv .venv
# En Windows:
.venv\Scripts\activate
# En Linux/Mac:
source .venv/bin/activate
```

3. Instala las dependencias:

```bash
pip install -r requirements.txt
```

4. Inicializa la base de datos con datos de prueba:

```bash
flask inicializar-bd
```

5. Ejecuta la aplicación:

```bash
python ejecutar.py
```

---

## Credenciales Semilla por Defecto

Al ejecutar `flask inicializar-bd` se crearán los siguientes usuarios por defecto:

- **Administrador**:
  - Correo: `admin@ongaysalon.com`
  - Contraseña: `Admin1234`

- **Clientes de prueba**:
  - Correo: `maria.garcia@email.com` | Contraseña: `Cliente123`
  - Correo: `carlos.lopez@email.com` | Contraseña: `Cliente123`
  - Correo: `ana.torres@email.com`   | Contraseña: `Cliente123`

---

## Rutas de la API REST JSON

### Autenticación
- `POST /api/autenticacion/registro`
- `POST /api/autenticacion/iniciar-sesion`
- `POST /api/autenticacion/cerrar-sesion`

### Servicios
- `GET /api/servicios`
- `POST /api/servicios`
- `PUT /api/servicios/<id>`
- `PATCH /api/servicios/<id>/estado`

### Estilistas
- `GET /api/estilistas`
- `POST /api/estilistas`
- `PUT /api/estilistas/<id>`
- `GET /api/estilistas/<id>/horarios-ocupados`

### Citas
- `GET /api/citas`
- `POST /api/citas`
- `PUT /api/citas/<id>`
- `PATCH /api/citas/<id>/estado`
- `DELETE /api/citas/<id>`

### Clientes (Admin)
- `GET /api/clientes`
- `POST /api/clientes`
- `PUT /api/clientes/<id>`
- `GET /api/clientes/<id>/historial`

### Estadísticas & Reportes
- `GET /api/estadisticas`
- `GET /api/reportes`
- `GET /api/reportes/pdf`
