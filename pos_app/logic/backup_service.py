"""C-06: Servicio de Respaldos y Recuperación Reforzados (RF-10, RN-03, Obs. Docente Avance 3)."""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from pos_app.config import BACKUPS_DIR
from pos_app.data.database import DatabaseManager
from pos_app.logic.security import require_admin


class BackupService:
    """
    Crea y restaura copias de seguridad .db usando la API nativa sqlite3.Connection.backup(),
    verificando integridad con PRAGMA integrity_check, generando respaldo preventivo antes
    de restaurar y registrando cada evento en bitacora_respaldos.
    """

    def __init__(self, db: DatabaseManager, backups_dir: Path = BACKUPS_DIR) -> None:
        self.db = db
        self.backups_dir = Path(backups_dir)
        self.backups_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def verify_db_file(db_file: Path) -> tuple[bool, str]:
        """Valida que un archivo .db sea un SQLite válido e íntegro (PRAGMA integrity_check)."""
        if not db_file.exists() or not db_file.is_file():
            return False, "Archivo inexistente"
        try:
            conn = sqlite3.connect(str(db_file))
            try:
                row = conn.execute("PRAGMA integrity_check;").fetchone()
                result = row[0] if row else "error"
                return (result == "ok", str(result))
            finally:
                conn.close()
        except sqlite3.DatabaseError as exc:
            return False, f"Archivo corrupto o inválido: {exc}"

    def create_backup(
        self,
        current_user: dict[str, Any],
        destination: Path | None = None,
        action_type: str = "RESPALDO",
        notas: str = "",
    ) -> dict[str, Any]:
        """Genera una copia en caliente segura con sqlite3.Connection.backup() y valida su integridad."""
        require_admin(current_user)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        prefix = "preventivo_" if action_type == "RESPALDO_PREVENTIVO" else "respaldo_dm_"
        target = Path(destination) if destination else self.backups_dir / f"{prefix}{timestamp}.db"
        target.parent.mkdir(parents=True, exist_ok=True)

        src_conn = self.db.get_connection()
        dst_conn = sqlite3.connect(str(target))
        try:
            src_conn.backup(dst_conn)
        finally:
            dst_conn.close()
            src_conn.close()

        ok, integrity_msg = self.verify_db_file(target)
        if not ok:
            target.unlink(missing_ok=True)
            raise RuntimeError(f"El respaldo generado no superó la verificación de integridad: {integrity_msg}")

        self._log_event(action_type, target.name, integrity_msg, current_user["id"], notas)
        return {
            "archivo": str(target),
            "nombre": target.name,
            "integridad": integrity_msg,
            "accion": action_type,
        }

    def restore_backup(self, current_user: dict[str, Any], backup_file: Path) -> dict[str, Any]:
        """
        Restaura una base de datos .db validando primero su integridad y creando
        automáticamente un respaldo preventivo del estado actual antes de sobrescribir.
        """
        require_admin(current_user)
        backup_path = Path(backup_file)
        ok, integrity_msg = self.verify_db_file(backup_path)
        if not ok:
            raise ValueError(f"Restauración cancelada: el archivo no es íntegro ({integrity_msg}).")

        # Respaldo preventivo automático antes de restaurar
        preventive = self.create_backup(
            current_user=current_user,
            action_type="RESPALDO_PREVENTIVO",
            notas=f"Previo a restaurar {backup_path.name}",
        )

        # Preservar la bitácora de auditoría de respaldos antes de sobrescribir la BD
        with self.db.get_connection() as conn:
            preserved_logs = [
                tuple(r)
                for r in conn.execute(
                    "SELECT fecha, accion, archivo, integridad, usuario_id, notas FROM bitacora_respaldos"
                ).fetchall()
            ]

        # Restauración atómica mediante API nativa backup()
        src_conn = sqlite3.connect(str(backup_path))
        dst_conn = sqlite3.connect(str(self.db.db_path))
        try:
            src_conn.backup(dst_conn)
        finally:
            dst_conn.close()
            src_conn.close()

        self.db.initialize_schema()
        ok_after, msg_after = self.db.check_integrity()
        if not ok_after:
            raise RuntimeError(f"La base restaurada falló la verificación de integridad: {msg_after}")

        # Reincorporar eventos de bitácora previos no presentes en la copia restaurada
        with self.db.get_connection() as conn:
            existing = {
                tuple(r)
                for r in conn.execute(
                    "SELECT fecha, accion, archivo, integridad, usuario_id, notas FROM bitacora_respaldos"
                ).fetchall()
            }
            for row in preserved_logs:
                if row not in existing:
                    conn.execute(
                        """
                        INSERT INTO bitacora_respaldos (fecha, accion, archivo, integridad, usuario_id, notas)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        row,
                    )

        self._log_event(
            "RESTAURACION",
            backup_path.name,
            msg_after,
            current_user["id"],
            f"Preventivo guardado en {preventive['nombre']}",
        )
        return {
            "restaurado_desde": str(backup_path),
            "respaldo_preventivo": preventive["archivo"],
            "integridad": msg_after,
        }

    def list_backups(self) -> list[dict[str, Any]]:
        """Lista archivos .db disponibles en la carpeta de respaldos."""
        files = sorted(self.backups_dir.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
        return [
            {
                "nombre": f.name,
                "ruta": str(f),
                "tamano_kb": round(f.stat().st_size / 1024, 2),
                "modificado": datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            }
            for f in files
        ]

    def list_backup_log(self, current_user: dict[str, Any], limit: int = 50) -> list[dict[str, Any]]:
        require_admin(current_user)
        with self.db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT b.id, b.fecha, b.accion, b.archivo, b.integridad,
                       COALESCE(u.username, '-') AS usuario, b.notas
                FROM bitacora_respaldos b
                LEFT JOIN usuarios u ON b.usuario_id = u.id
                ORDER BY b.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def _log_event(self, accion: str, archivo: str, integridad: str, usuario_id: int | None, notas: str) -> None:
        with self.db.get_connection() as conn:
            conn.execute(
                """
                INSERT INTO bitacora_respaldos (accion, archivo, integridad, usuario_id, notas)
                VALUES (?, ?, ?, ?, ?)
                """,
                (accion, archivo, integridad, usuario_id, notas),
            )
