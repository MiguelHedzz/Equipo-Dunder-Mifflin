"""C-01: Servicio de Autenticación, Usuarios y Autorizaciones (RF-08, RF-09, RNF-01, RN-02, RN-03)."""

import sqlite3
from typing import Any

from pos_app.config import ROLES
from pos_app.data.database import DatabaseManager
from pos_app.logic.security import hash_password, require_admin, verify_password


class AuthService:
    """Gestiona inicio de sesión, CRUD de usuarios y autorización de Administrador en tiempo real."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def authenticate(self, username: str, password: str) -> dict[str, Any]:
        """Valida credenciales y estado activo (RF-08, RNF-01)."""
        clean_user = (username or "").strip()
        if not clean_user or not password:
            raise ValueError("Debe ingresar usuario y contraseña.")

        with self.db.get_connection() as conn:
            row = conn.execute(
                "SELECT id, username, nombre_completo, password_hash, rol, activo FROM usuarios WHERE username = ?",
                (clean_user,),
            ).fetchone()

        if not row or not verify_password(password, row["password_hash"]):
            raise PermissionError("Usuario o contraseña incorrectos.")

        if not bool(row["activo"]):
            raise PermissionError("La cuenta se encuentra inactiva. Contacte al Administrador.")

        return {
            "id": row["id"],
            "username": row["username"],
            "nombre_completo": row["nombre_completo"],
            "rol": row["rol"],
            "activo": bool(row["activo"]),
        }

    def authorize_admin(self, username: str, password: str) -> dict[str, Any]:
        """Valida credenciales de un Administrador activo en tiempo real (RN-02, RNF-05)."""
        user = self.authenticate(username, password)
        if user["rol"] != "Administrador":
            raise PermissionError(
                "Autorización denegada (RN-02): solo un Administrador activo puede autorizar esta operación."
            )
        return user

    def list_users(self, current_user: dict[str, Any]) -> list[dict[str, Any]]:
        """Lista todos los usuarios del sistema (solo Administrador, RN-03)."""
        require_admin(current_user)
        with self.db.get_connection() as conn:
            rows = conn.execute(
                "SELECT id, username, nombre_completo, rol, activo, creado_en FROM usuarios ORDER BY id ASC"
            ).fetchall()
        return [dict(r) for r in rows]

    def create_user(
        self,
        current_user: dict[str, Any],
        username: str,
        nombre_completo: str,
        password: str,
        rol: str,
        activo: bool = True,
    ) -> int:
        """Crea un nuevo usuario con rol y estado activo/inactivo (RF-09, RN-03)."""
        require_admin(current_user)
        username = (username or "").strip()
        nombre_completo = (nombre_completo or "").strip()
        if not username or not nombre_completo or not password:
            raise ValueError("Todos los campos del usuario son obligatorios.")
        if len(password) < 6:
            raise ValueError("La contraseña debe tener al menos 6 caracteres.")
        if rol not in ROLES:
            raise ValueError(f"Rol inválido. Debe ser uno de: {', '.join(ROLES)}.")

        pwd_hash = hash_password(password)
        try:
            with self.db.get_connection() as conn:
                cur = conn.execute(
                    """
                    INSERT INTO usuarios (username, nombre_completo, password_hash, rol, activo)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (username, nombre_completo, pwd_hash, rol, 1 if activo else 0),
                )
                return int(cur.lastrowid)
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"El nombre de usuario '{username}' ya existe.") from exc

    def update_user_role_and_status(
        self,
        current_user: dict[str, Any],
        user_id: int,
        rol: str,
        activo: bool,
        new_password: str | None = None,
    ) -> None:
        """Actualiza rol, estado activo/inactivo y opcionalmente contraseña (RF-09, RN-03)."""
        require_admin(current_user)
        if rol not in ROLES:
            raise ValueError(f"Rol inválido. Debe ser uno de: {', '.join(ROLES)}.")
        if user_id == current_user["id"] and not activo:
            raise ValueError("No puede desactivar su propia cuenta mientras tiene sesión activa.")

        with self.db.get_connection() as conn:
            if new_password:
                if len(new_password) < 6:
                    raise ValueError("La contraseña debe tener al menos 6 caracteres.")
                conn.execute(
                    "UPDATE usuarios SET rol = ?, activo = ?, password_hash = ? WHERE id = ?",
                    (rol, 1 if activo else 0, hash_password(new_password), user_id),
                )
            else:
                conn.execute(
                    "UPDATE usuarios SET rol = ?, activo = ? WHERE id = ?",
                    (rol, 1 if activo else 0, user_id),
                )
