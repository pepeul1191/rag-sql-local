"""Módulo para cargar y procesar esquemas SQL"""
import logging
import re
from pathlib import Path
from langchain_core.documents import Document

def load_sql_schema(schema_path):
  """Cargar archivo SQL con CREATE TABLE statements"""
  schema_path = Path(schema_path)
  
  if not schema_path.exists():
    raise FileNotFoundError(f"Schema file not found: {schema_path}")
  
  with open(schema_path, 'r', encoding='utf-8') as f:
    schema_content = f.read()
  
  logging.info(f"Schema loaded: {schema_path.name}")
  logging.info(f"Size: {len(schema_content)} characters")
  
  return schema_content

def extract_table_definitions(schema_content):
  """Extraer definiciones de tablas individuales"""
  # Buscar CREATE TABLE statements
  pattern = r'CREATE TABLE\s+(\w+)\s*\(([^;]+)\);'
  matches = re.findall(pattern, schema_content, re.IGNORECASE | re.DOTALL)
  
  tables = []
  for table_name, table_def in matches:
    table_sql = f"CREATE TABLE {table_name} ({table_def});"
    tables.append({
      "name": table_name,
      "definition": table_sql,
      "columns": extract_columns(table_def)
    })
  
  return tables

def extract_columns(table_def):
  """Extraer nombres de columnas de una definición de tabla"""
  columns = []
  # Buscar líneas que definen columnas (no constraints)
  lines = table_def.split('\n')
  for line in lines:
    line = line.strip()
    if line and not line.upper().startswith(('PRIMARY', 'FOREIGN', 'UNIQUE', 'CHECK', 'CONSTRAINT')):
      # Extraer nombre de columna (primer palabra)
      match = re.match(r'(\w+)', line)
      if match:
        columns.append(match.group(1))
  return columns

def create_schema_documents(schema_path, chunk_by_table=True):
  """Crear documentos desde el esquema SQL"""
  schema_content = load_sql_schema(schema_path)
  documents = []
  
  if chunk_by_table:
    # Dividir por tabla para mejor recuperación
    tables = extract_table_definitions(schema_content)
    for table in tables:
      doc = Document(
        page_content=table["definition"],
        metadata={
          "source": str(schema_path),
          "type": "sql_schema",
          "table_name": table["name"],
          "columns": ", ".join(table["columns"]),
          "filename": schema_path.name
        }
      )
      documents.append(doc)
    logging.info(f"Split schema into {len(documents)} table definitions")
  else:
    # Documento único con todo el esquema
    doc = Document(
      page_content=schema_content,
      metadata={
        "source": str(schema_path),
        "type": "sql_schema",
        "filename": schema_path.name
      }
    )
    documents.append(doc)
  
  return documents