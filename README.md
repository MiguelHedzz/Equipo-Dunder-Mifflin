# Sistema de Punto de Venta e Inventario — Papelería Dunder Mifflin

Aplicación de escritorio en **arquitectura de 3 capas** (Presentación Tkinter, Lógica de Negocio Python, Acceso a Datos SQLite) desarrollada para el Proyecto Integrador de la asignatura **Ingeniería de Software** (UAS — Facultad de Informática Culiacán).

## Requisitos Previos
- Python 3.10 o superior (con `tkinter` y `sqlite3`, incluidos por defecto en Windows y macOS).
- En Linux (si falta Tkinter): `sudo apt install python3-tk` (Ubuntu/Debian) o `sudo pacman -S tk` (Arch).

## Instalación y Ejecución
```bash
# 1. Crear y activar entorno virtual (recomendado)
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Ejecutar la aplicación
python main.py
```

## Credenciales de Demostración (datos ficticios)
Al iniciar por primera vez se crea automáticamente la base de datos local `data_storage/dunder_mifflin_pos.db` con datos ficticios de prueba:
- **Administrador:** usuario `admin` / contraseña `Admin123!`
- **Vendedor:** usuario `vendedor` / contraseña `Venta123!`
- **Cuenta inactiva (para pruebas de bloqueo):** usuario `inactivo` / contraseña `Inactivo123!`

## Ejecución de Pruebas Automatizadas
```bash
pytest -v
```
Las pruebas cubren los casos funcionales (`tests/test_functional.py`, `RF-01` a `RF-11` y `RN-01` a `RN-03`) y no funcionales (`tests/test_non_functional.py`, `RNF-01`, `RNF-02`, `RNF-04`, `RNF-05`).
