"""Capa de datos: gestión de conexión SQLite, esquema relacional y datos semilla."""

import sqlite3
from pathlib import Path
from typing import Union

from pos_app.config import DB_PATH
from pos_app.logic.security import hash_password


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    nombre_completo TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    rol TEXT NOT NULL CHECK (rol IN ('Administrador', 'Vendedor')),
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    creado_en TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS categorias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    descripcion TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS proveedores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    telefono TEXT DEFAULT '',
    correo TEXT DEFAULT '',
    direccion TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS productos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    categoria_id INTEGER NOT NULL,
    proveedor_id INTEGER NOT NULL,
    precio REAL NOT NULL CHECK (precio >= 0),
    stock_minimo INTEGER NOT NULL DEFAULT 5 CHECK (stock_minimo >= 0),
    existencias INTEGER NOT NULL DEFAULT 0 CHECK (existencias >= 0),
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    FOREIGN KEY (categoria_id) REFERENCES categorias(id) ON DELETE RESTRICT,
    FOREIGN KEY (proveedor_id) REFERENCES proveedores(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS ventas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    folio TEXT NOT NULL UNIQUE,
    fecha TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    usuario_id INTEGER NOT NULL,
    subtotal REAL NOT NULL CHECK (subtotal >= 0),
    descuento_porcentaje REAL NOT NULL DEFAULT 0 CHECK (descuento_porcentaje >= 0 AND descuento_porcentaje <= 100),
    descuento_monto REAL NOT NULL DEFAULT 0 CHECK (descuento_monto >= 0),
    total REAL NOT NULL CHECK (total >= 0),
    estado TEXT NOT NULL DEFAULT 'COMPLETADA' CHECK (estado IN ('COMPLETADA', 'CANCELADA')),
    autorizado_por_id INTEGER,
    motivo_autorizacion TEXT DEFAULT '',
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
    FOREIGN KEY (autorizado_por_id) REFERENCES usuarios(id)
);

CREATE TABLE IF NOT EXISTS detalle_ventas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    venta_id INTEGER NOT NULL,
    producto_id INTEGER NOT NULL,
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    precio_unitario REAL NOT NULL CHECK (precio_unitario >= 0),
    subtotal REAL NOT NULL CHECK (subtotal >= 0),
    FOREIGN KEY (venta_id) REFERENCES ventas(id) ON DELETE CASCADE,
    FOREIGN KEY (producto_id) REFERENCES productos(id)
);

CREATE TABLE IF NOT EXISTS movimientos_inventario (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    producto_id INTEGER NOT NULL,
    tipo TEXT NOT NULL CHECK (tipo IN ('ENTRADA', 'SALIDA', 'AJUSTE', 'VENTA', 'CANCELACION')),
    cantidad INTEGER NOT NULL,
    stock_anterior INTEGER NOT NULL,
    stock_nuevo INTEGER NOT NULL,
    motivo TEXT NOT NULL,
    usuario_id INTEGER NOT NULL,
    autorizado_por_id INTEGER,
    FOREIGN KEY (producto_id) REFERENCES productos(id),
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
    FOREIGN KEY (autorizado_por_id) REFERENCES usuarios(id)
);

CREATE TABLE IF NOT EXISTS bitacora_respaldos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    accion TEXT NOT NULL CHECK (accion IN ('RESPALDO', 'RESTAURACION', 'RESPALDO_PREVENTIVO')),
    archivo TEXT NOT NULL,
    integridad TEXT NOT NULL,
    usuario_id INTEGER,
    notas TEXT DEFAULT '',
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
);

CREATE INDEX IF NOT EXISTS idx_productos_codigo ON productos(codigo);
CREATE INDEX IF NOT EXISTS idx_productos_nombre ON productos(nombre);
CREATE INDEX IF NOT EXISTS idx_ventas_fecha ON ventas(fecha);
CREATE INDEX IF NOT EXISTS idx_movimientos_fecha ON movimientos_inventario(fecha);
"""


class DatabaseManager:
    """Administra conexiones y el ciclo de vida de la base de datos SQLite local."""

    def __init__(self, db_path: Union[str, Path] = DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize_schema()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def initialize_schema(self) -> None:
        with self.get_connection() as conn:
            conn.executescript(SCHEMA_SQL)

    def check_integrity(self) -> tuple[bool, str]:
        """Ejecuta PRAGMA integrity_check sobre la base de datos activa."""
        with self.get_connection() as conn:
            row = conn.execute("PRAGMA integrity_check;").fetchone()
            result = row[0] if row else "error"
            return (result == "ok", str(result))

    def seed_demo_data(self) -> None:
        """Inserta usuarios, categorías, proveedores y productos ficticios de demostración."""
        with self.get_connection() as conn:
            user_count = conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
            if user_count == 0:
                conn.executemany(
                    """
                    INSERT INTO usuarios (username, nombre_completo, password_hash, rol, activo)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    [
                        ("admin", "Michael Scott (Demo Admin)", hash_password("Admin123!"), "Administrador", 1),
                        ("vendedor", "Jim Halpert (Demo Vendedor)", hash_password("Venta123!"), "Vendedor", 1),
                        ("inactivo", "Toby Flenderson (Demo Inactivo)", hash_password("Inactivo123!"), "Vendedor", 0),
                    ],
                )

            cat_count = conn.execute("SELECT COUNT(*) FROM categorias").fetchone()[0]
            if cat_count == 0:
                conn.executemany(
                    "INSERT INTO categorias (nombre, descripcion) VALUES (?, ?)",
                    [
                        ("Papelería", "Hojas bond, cartulinas y papel de oficina"),
                        ("Escritura", "Bolígrafos, lápices, marcadores y plumones"),
                        ("Cuadernos", "Libretas profesionales, agendas y blocks"),
                        ("Archivo y Oficina", "Carpetas, clips, engrapadoras y folders"),
                    ],
                )

            prov_count = conn.execute("SELECT COUNT(*) FROM proveedores").fetchone()[0]
            if prov_count == 0:
                conn.executemany(
                    "INSERT INTO proveedores (nombre, telefono, correo, direccion) VALUES (?, ?, ?, ?)",
                    [
                        ("Papelera del Pacífico", "667-555-0101", "ventas@papelerapacifico.example", "Blvd. Central 100"),
                        ("Distribuidora Escolar MX", "667-555-0102", "contacto@distescolar.example", "Av. Reforma 250"),
                        ("OfiSuministros Norte", "667-555-0103", "pedidos@ofinorte.example", "Calle Comercio 45"),
                    ],
                )

            prod_count = conn.execute("SELECT COUNT(*) FROM productos").fetchone()[0]
            if prod_count == 0:
                cats = {r["nombre"]: r["id"] for r in conn.execute("SELECT id, nombre FROM categorias")}
                provs = {r["nombre"]: r["id"] for r in conn.execute("SELECT id, nombre FROM proveedores")}
                conn.executemany(
                    """
                    INSERT INTO productos (codigo, nombre, categoria_id, proveedor_id, precio, stock_minimo, existencias)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        ("PAP-001", "Paquete 500 Hojas Blancas Carta 75g", cats["Papelería"], provs["Papelera del Pacífico"], 115.00, 10, 45),
                        ("PAP-002", "Paquete 500 Hojas Oficio 75g", cats["Papelería"], provs["Papelera del Pacífico"], 135.00, 8, 6),
                        ("ESC-001", "Caja 12 Bolígrafos Azul Punto Mediano", cats["Escritura"], provs["Distribuidora Escolar MX"], 48.50, 10, 30),
                        ("ESC-002", "Set 4 Marcadores Permanentes Colores", cats["Escritura"], provs["Distribuidora Escolar MX"], 65.00, 5, 4),
                        ("CUA-001", "Cuaderno Profesional 100 Hojas Cuadro Chico", cats["Cuadernos"], provs["Distribuidora Escolar MX"], 38.00, 15, 50),
                        ("CUA-002", "Agenda Ejecutiva Pasta Dura 2026", cats["Cuadernos"], provs["OfiSuministros Norte"], 189.00, 5, 12),
                        ("OFI-001", "Engrapadora Metálica Uso Rudo", cats["Archivo y Oficina"], provs["OfiSuministros Norte"], 145.00, 5, 14),
                        ("OFI-002", "Paquete 25 Folders Tamaño Carta Crema", cats["Archivo y Oficina"], provs["Papelera del Pacífico"], 72.00, 10, 9),
                    ],
                )
