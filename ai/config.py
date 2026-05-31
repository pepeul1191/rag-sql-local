# ai/config.py
"""Configuración centralizada del proyecto"""
from pathlib import Path

# Rutas
BASE_DIR = Path(__file__).parent.parent
DB_DIR = BASE_DIR / "db"
DB_PATH = DB_DIR / "vector_db.sqlite"
DOC_PATH = BASE_DIR / "articulo.pdf"

# Modelos
MODEL_NAME = "llama3.2:latest"  # o "llama3.2:1b"
EMBEDDING_MODEL = "nomic-embed-text"

# Base de datos
TABLE_NAME = "documents"

# Procesamiento de textos
CHUNK_SIZE = 800
CHUNK_OVERLAP = 200
SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

# Búsqueda
DEFAULT_K = 5