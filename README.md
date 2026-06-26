# Sistema de Reservas de Espacios y Recursos

Aplicación web CRUD para gestionar la reserva de espacios y recursos (salas
de estudio, laboratorios, equipos audiovisuales, auditorios, etc.), con
autenticación de usuarios, roles, validación de conflictos de horario,
calendario de disponibilidad y panel de estadísticas.

## 1. Descripción del proyecto

El sistema permite:

- **Gestión de recursos** (solo administradores): crear, listar, editar y
  eliminar recursos reservables.
- **Gestión de reservas** (todos los usuarios autenticados): crear, listar,
  editar y cancelar reservas, con validación automática de conflictos de
  horario para un mismo recurso.
- **Gestión de usuarios y roles**: registro, inicio de sesión y
  administración de roles `admin` / `user`.
- **Calendario de disponibilidad** por recurso.
- **Historial de reservas** propio (usuario) o global (administrador).
- **Panel con estadísticas básicas**: recursos totales, reservas activas,
  reservas del día, reservas canceladas.

## 2. Tecnologías utilizadas

| Capa                 | Tecnología                                   |
|----------------------|-----------------------------------------------|
| Backend              | Python 3 + Flask                              |
| Base de datos        | Supabase (PostgreSQL en la nube)              |
| Autenticación        | Supabase Auth (Email/Password)                |
| Frontend             | HTML + Jinja2 + CSS propio (sin frameworks JS) |
| Control de versiones | Git + GitHub                                  |
| Despliegue           | Vercel (runtime `@vercel/python`)             |

## 3. Estructura del proyecto

```
reservas-app/
├── app.py                  # App Flask principal y registro de blueprints
├── supabase_config.py      # Inicialización del cliente de Supabase
├── auth_service.py         # Funciones de registro/login (Supabase Auth)
├── auth.py                 # Blueprint: registro, login, logout
├── resources.py            # Blueprint: CRUD de recursos
├── reservations.py         # Blueprint: dashboard, CRUD de reservas, calendario
├── users.py                # Blueprint: administración de usuarios/roles
├── decorators.py            # login_required / admin_required
├── utils.py                 # Validaciones de fecha/hora y conflictos de horario
├── scripts/make_admin.py    # Utilidad para asignar el primer administrador
├── schema.sql                # Script SQL para crear las tablas en Supabase
├── api/index.py              # Punto de entrada serverless para Vercel
├── templates/                # Vistas Jinja2
├── static/css/style.css      # Estilos
├── requirements.txt
├── vercel.json
├── .env.example
└── .gitignore
```

## 4. Modelo de datos (Supabase / PostgreSQL)

**Tabla `profiles`** (id = mismo UUID que `auth.users`)
```
id (uuid, PK) · name · email · role ("admin" | "user") · created_at
```

**Tabla `resources`**
```
id (uuid, PK) · name · type · location · capacity · description · status · created_at
```

**Tabla `reservations`**
```
id (uuid, PK) · resource_id (FK → resources) · user_id (FK → auth.users)
user_name · date · start_time · end_time · notes
status ("active" | "cancelled") · created_at
```

Las reservas se relacionan con `resources` (por `resource_id`) y con los
usuarios (por `user_id`), cumpliendo el requisito de relaciones entre
entidades. El script completo está en [`schema.sql`](./schema.sql).

## 5. Configuración de Supabase (paso a paso)

1. Crea una cuenta y un proyecto nuevo en [supabase.com](https://supabase.com/).
2. Ve a **SQL Editor → New query**, pega el contenido de [`schema.sql`](./schema.sql)
   y ejecútalo. Esto crea las tablas `profiles`, `resources` y `reservations`.
3. Ve a **Authentication → Providers → Email** y, para simplificar las
   pruebas del proyecto, **desactiva** la opción *"Confirm email"* (así los
   usuarios pueden iniciar sesión inmediatamente después de registrarse,
   sin necesidad de configurar un servidor de correo).
4. Ve a **Project Settings → API** y copia:
   - **Project URL** → será tu `SUPABASE_URL`
   - **service_role key** (en "Project API keys") → será tu `SUPABASE_SERVICE_KEY`

> ⚠️ La clave **service_role** tiene permisos totales sobre la base de
> datos (ignora las políticas de seguridad RLS). Por eso solo se usa en el
> backend (Flask) y nunca debe exponerse en el navegador ni subirse a un
> repositorio público. La autorización real (quién puede crear, editar o
> eliminar qué) la controla el código de Flask con los decoradores
> `login_required` y `admin_required`.

## 6. Instalación y ejecución local

```bash
git clone <url-del-repositorio>
cd reservas-app

python -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Edita .env con tus valores reales de Supabase

python app.py
```

La aplicación quedará disponible en `http://localhost:5000`.

### Crear el primer administrador

Todo usuario nuevo se registra con el rol `user`. Para crear el primer
administrador, regístrate normalmente desde la app y luego ejecuta:

```bash
python scripts/make_admin.py tu_correo@ejemplo.com
```

Desde ese momento podrás asignar el rol de administrador a otros usuarios
desde la sección **Usuarios** dentro de la aplicación.

## 7. Despliegue en Vercel

1. Sube el proyecto a un repositorio de GitHub.
2. En [vercel.com](https://vercel.com/), haz clic en **Add New → Project**
   y selecciona el repositorio.
3. Vercel detectará `vercel.json` y usará el runtime `@vercel/python`.
4. En **Settings → Environment Variables** agrega:
   - `SECRET_KEY`
   - `SUPABASE_URL`
   - `SUPABASE_SERVICE_KEY`
5. Haz clic en **Deploy**.
6. Al finalizar, Vercel entrega una URL pública (`https://tu-proyecto.vercel.app`).

### URL del despliegue
> Reemplaza esta línea con la URL pública una vez completado el despliegue:
> `https://TU-PROYECTO.vercel.app`

## 8. Funcionalidades de complejidad media-alta implementadas

- ✅ Autenticación de usuarios (Supabase Auth)
- ✅ Roles de usuario (`admin` / `user`) con rutas protegidas
- ✅ Relaciones entre entidades (usuarios ↔ reservas ↔ recursos, vía claves foráneas)
- ✅ Validaciones avanzadas de formularios (fechas, horarios, conflictos de
  horario, capacidad, formato de correo, longitud de contraseña, etc.)
- ✅ Dashboard con estadísticas básicas (recursos, reservas activas, del
  día y canceladas)
- ✅ Buscador y filtros (por nombre/ubicación, tipo de recurso y estado de
  reserva)

## 9. Notas de seguridad

- Las operaciones contra la base de datos se realizan siempre desde el
  backend con la clave `service_role` (nunca se expone al navegador).
- Las contraseñas nunca se almacenan en las tablas propias: las gestiona
  exclusivamente Supabase Auth.
- Las rutas de creación/edición/eliminación de recursos y de cambio de
  roles están protegidas con el decorador `@admin_required`.
- Cada usuario solo puede editar o cancelar sus propias reservas (salvo
  los administradores, que pueden gestionar todas).

## 10. Solución de problemas

**Error "API key not valid" / "Invalid API key" al registrarte o iniciar sesión**
→ Revisa que `SUPABASE_URL` y `SUPABASE_SERVICE_KEY` en tu `.env` (o en las
variables de entorno de Vercel) sean exactamente los valores que copiaste
de **Project Settings → API** en el dashboard de Supabase, sin espacios ni
comillas adicionales, y que estés usando la clave **service_role** (no la
`anon`).

**Error al crear una reserva sobre "ya existe una reserva en ese horario"
cuando no debería**
→ Verifica en Supabase que la tabla `reservations` se haya creado
correctamente con el script `schema.sql` y que las fechas se estén
guardando en formato `YYYY-MM-DD`.
