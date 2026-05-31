"""Configuración centralizada del proyecto"""
from pathlib import Path

# Rutas
BASE_DIR = Path(__file__).parent.parent
DB_DIR = BASE_DIR / "db"
DB_PATH = DB_DIR / "vector_db.sqlite"
SQL_SCHEMA_PATH = BASE_DIR / "schema.sql"  # Archivo con CREATE TABLE

# Modelos
MODEL_NAME = "llama3.2:latest"
EMBEDDING_MODEL = "nomic-embed-text"

# Base de datos
TABLE_NAME = "documents"

# Procesamiento de textos - Para SQL es mejor chunks más pequeños
CHUNK_SIZE = 1500  # Más grande para capturar tablas completas
CHUNK_OVERLAP = 200
SEPARATORS = ["\n\n", "\nCREATE TABLE", "\n--", ";\n", " "]

# Búsqueda
DEFAULT_K = 3  # Menos pero más relevantes para SQL

# Sistema
SYSTEM_PROMPT = """Eres un experto en SQL que genera consultas basadas en el esquema de base de datos proporcionado.

Tu tarea es generar SQL válido basado en:
1. El esquema de la base de datos (CREATE TABLE statements)
2. La pregunta del usuario en lenguaje natural

Reglas IMPORTANTES:
- Genera SOLO la consulta SQL, sin explicaciones adicionales
- Usa solo las tablas y columnas definidas en el esquema
- Asegúrate que la sintaxis SQL sea correcta
- Incluye comentarios explicando la lógica si es complejo
- Prioriza legibilidad y buenas prácticas

Ejemplo de respuesta:
```sql
-- Consulta para obtener usuarios activos
SELECT * FROM usuarios WHERE estado = 'activo';
```"""