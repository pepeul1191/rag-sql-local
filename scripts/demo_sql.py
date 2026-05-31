# scripts/demo_sql.py
"""Sistema RAG para generar SQL queries desde lenguaje natural"""
import sys
import os
from pathlib import Path

# Agregar el directorio padre al path
sys.path.insert(0, str(Path(__file__).parent.parent))

import logging
from langchain_text_splitters import RecursiveCharacterTextSplitter

from ai.config import (
  SQL_SCHEMA_PATH, DB_PATH, MODEL_NAME, CHUNK_SIZE,
  CHUNK_OVERLAP, SEPARATORS, DEFAULT_K
)
from ai.database import VectorDatabase
from ai.retriever import DocumentRetriever
from ai.chain import RAGChain
from ai.sql_loader import create_schema_documents

# Configurar logging
logging.basicConfig(
  level=logging.INFO,
  format='%(asctime)s - %(levelname)s - %(message)s'
)

def load_schema():
  """Cargar el esquema SQL"""
  if not SQL_SCHEMA_PATH.exists():
    raise FileNotFoundError(f"Schema no encontrado: {SQL_SCHEMA_PATH}")
  
  # Crear documentos desde el esquema
  documents = create_schema_documents(SQL_SCHEMA_PATH, chunk_by_table=True)
  logging.info(f"Esquema cargado: {len(documents)} tablas")
  
  return documents

def split_schema(documents):
  """Dividir esquema en chunks (opcional, ya está dividido por tabla)"""
  splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=SEPARATORS
  )
  
  chunks = splitter.split_documents(documents)
  logging.info(f"Dividido en {len(chunks)} chunks")
  return chunks

def print_banner():
  """Mostrar banner informativo"""
  print("\n" + "="*70)
  print("🔍 SISTEMA RAG - TRADUCTOR DE LENGUAJE NATURAL A SQL")
  print("="*70)
  print(f"📁 Base de datos vectorial: {DB_PATH}")
  print(f"📄 Esquema SQL: {SQL_SCHEMA_PATH}")
  print(f"🤖 Modelo: {MODEL_NAME}")
  print("="*70)

def print_examples():
  """Mostrar ejemplos de preguntas"""
  print("\n📝 Ejemplos de preguntas:")
  print("   • Muestra todos los usuarios")
  print("   • Cuántos pedidos hay por cliente")
  print("   • Productos más vendidos del último mes")
  print("   • Usuarios que no han hecho ningún pedido")
  print("   • Ventas totales por categoría")
  print("-"*70)

def main():
  """Función principal"""
  print_banner()
  
  # Verificar esquema
  if not SQL_SCHEMA_PATH.exists():
    print(f"\n❌ Error: No se encuentra el archivo de esquema")
    print(f"   Crea la carpeta 'schemas' y coloca tu archivo 'schema.sql'")
    print(f"   Ruta esperada: {SQL_SCHEMA_PATH}")
    return
  
  # Inicializar base de datos
  db = VectorDatabase()
  
  # Si la base está vacía, procesar esquema
  if db.count() == 0:
    print("\n🔄 Procesando esquema SQL por primera vez...")
    documents = load_schema()
    print("✂️  Dividiendo en fragmentos...")
    chunks = split_schema(documents)
    print("🧠 Generando embeddings...")
    db.add_chunks(chunks)
    
    # Mostrar tablas encontradas
    print("\n📊 Tablas encontradas en el esquema:")
    for doc in documents:
      if "table_name" in doc.metadata:
        print(f"   • {doc.metadata['table_name']}")
  else:
    print("\n📂 Usando base de datos existente")
  
  # Mostrar estadísticas
  info = db.get_info()
  print(f"\n📊 Estadísticas: {info['documents']} chunks, {info['size_kb']:.2f} KB")
  
  # Crear retriever y chain
  print("\n🔧 Inicializando generador de SQL...")
  retriever = DocumentRetriever(db, k=DEFAULT_K)
  chain = RAGChain(retriever)
  
  print("\n✅ SISTEMA LISTO")
  print_examples()
  
  # Bucle de preguntas
  question_count = 0
  while True:
    question = input("\n🤔 Describe lo que quieres consultar (0 para salir): ").strip()
    
    if question == '0':
      break
    
    if not question:
      continue
    
    question_count += 1
    print(f"\n🔍 Generando SQL... (#{question_count})")
    print("-"*50)
    
    try:
      sql_query = chain.ask(question)
      print(f"\n📝 SQL Generado:\n{sql_query}")
      print("-"*50)
    except Exception as e:
      logging.error(f"Error: {e}")
      print(f"\n❌ Error: {e}")
  
  # Limpiar
  db.close()
  print(f"\n👋 ¡Hasta luego! ({question_count} consultas generadas)")

if __name__ == "__main__":
  main()