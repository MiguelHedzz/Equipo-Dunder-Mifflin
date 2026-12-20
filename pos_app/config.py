"""Configuración global y paleta visual del Sistema de Punto de Venta Dunder Mifflin."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data_storage"
DB_PATH = DATA_DIR / "dunder_mifflin_pos.db"
BACKUPS_DIR = DATA_DIR / "backups"
RECEIPTS_DIR = DATA_DIR / "comprobantes"
REPORTS_DIR = DATA_DIR / "reportes"

for _directory in (DATA_DIR, BACKUPS_DIR, RECEIPTS_DIR, REPORTS_DIR):
    os.makedirs(_directory, exist_ok=True)

APP_TITLE = "Dunder Mifflin — Sistema de Punto de Venta e Inventario"
APP_VERSION = "1.0.0"
STORE_NAME = "Papelería Dunder Mifflin"
STORE_ADDRESS = "Culiacán, Sinaloa, México"

# Paleta moderno claro minimalista (azul acero, fondo blanco, acentos verdes)
COLORS = {
    "primary": "#2B5B84",       # Azul acero
    "primary_dark": "#1E4263",
    "primary_light": "#EBF2F7",
    "accent": "#2E8B57",        # Verde acento (acciones positivas / cobro)
    "accent_dark": "#236B43",
    "bg_main": "#F4F6F9",       # Fondo claro minimalista
    "bg_card": "#FFFFFF",       # Superficies blancas
    "text_primary": "#1F2937",
    "text_secondary": "#6B7280",
    "border": "#D1D5DB",
    "warning": "#D97706",
    "warning_bg": "#FEF3C7",
    "danger": "#DC2626",
    "danger_bg": "#FEE2E2",
    "success_bg": "#D1FAE5",
}

ROLES = ("Administrador", "Vendedor")
