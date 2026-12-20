"""Módulo de seguridad: hash de contraseñas y validación de permisos (RNF-01, RN-02, RN-03)."""

import hashlib
import hmac
import secrets


PBKDF2_ITERATIONS = 100_000


def hash_password(password: str, salt: str | None = None) -> str:
    """Genera un hash seguro usando PBKDF2-HMAC-SHA256 con salt aleatorio."""
    if not password:
        raise ValueError("La contraseña no puede estar vacía.")
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    )
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verifica una contraseña en texto plano contra el hash almacenado."""
    if not password or not stored_hash or "$" not in stored_hash:
        return False
    salt, expected_hex = stored_hash.split("$", 1)
    candidate = hash_password(password, salt=salt)
    return hmac.compare_digest(candidate, f"{salt}${expected_hex}")


def require_admin(user: dict | None) -> None:
    """Valida RN-03: solo usuarios con rol Administrador y estado activo."""
    if not user:
        raise PermissionError("Se requiere una sesión autenticada.")
    if user.get("rol") != "Administrador" or not bool(user.get("activo")):
        raise PermissionError(
            "Acceso denegado (RN-03): esta operación requiere un Administrador activo."
        )
