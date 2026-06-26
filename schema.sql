-- ============================================================
-- Esquema de base de datos — Sistema de Reservas
-- Ejecutar en: Supabase Dashboard > SQL Editor > New query
-- ============================================================

-- Extensión necesaria para generar UUID por defecto
create extension if not exists "pgcrypto";

-- ------------------------------------------------------------
-- Tabla: profiles
-- Perfil de cada usuario registrado (vinculado a Supabase Auth)
-- ------------------------------------------------------------
create table if not exists profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  name text not null,
  email text not null unique,
  role text not null default 'user' check (role in ('admin', 'user')),
  created_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- Tabla: resources
-- Recursos reservables (salas, equipos, laboratorios, etc.)
-- ------------------------------------------------------------
create table if not exists resources (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  type text not null,
  location text not null,
  capacity integer not null check (capacity > 0),
  description text,
  status text not null default 'disponible'
    check (status in ('disponible', 'mantenimiento', 'fuera de servicio')),
  created_at timestamptz not null default now()
);

-- ------------------------------------------------------------
-- Tabla: reservations
-- Reservas de un recurso por parte de un usuario
-- ------------------------------------------------------------
create table if not exists reservations (
  id uuid primary key default gen_random_uuid(),
  resource_id uuid not null references resources(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  user_name text,
  date date not null,
  start_time time not null,
  end_time time not null,
  notes text,
  status text not null default 'active' check (status in ('active', 'cancelled')),
  created_at timestamptz not null default now()
);

create index if not exists idx_reservations_resource_date
  on reservations (resource_id, date, status);
create index if not exists idx_reservations_user
  on reservations (user_id);

-- ------------------------------------------------------------
-- Row Level Security (RLS)
-- El backend de Flask usa la clave "service_role", que IGNORA estas
-- políticas (igual que el Admin SDK de Firebase). Se habilita RLS por
-- buenas prácticas, por si en el futuro se usa la clave "anon" desde
-- algún cliente directo.
-- ------------------------------------------------------------
alter table profiles enable row level security;
alter table resources enable row level security;
alter table reservations enable row level security;

create policy "Los usuarios pueden ver su propio perfil"
  on profiles for select
  using (auth.uid() = id);

create policy "Cualquiera autenticado puede ver recursos"
  on resources for select
  using (auth.role() = 'authenticated');

create policy "Los usuarios pueden ver sus propias reservas"
  on reservations for select
  using (auth.uid() = user_id);
