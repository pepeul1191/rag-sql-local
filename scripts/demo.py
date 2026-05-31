"""Sistema RAG con SQLite - Punto de entrada principal"""
import sys
import os
from pathlib import Path

# Agregar el directorio padre al path
sys.path.insert(0, str(Path(__file__).parent.parent))

import logging
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Importar módulos
from ai.config import (
  DOC_PATH, SQL_PATH, DB_PATH, MODEL_NAME, CHUNK_SIZE,
  CHUNK_OVERLAP, SEPARATORS, DEFAULT_K, SOURCE_TYPE
)
from ai.database import VectorDatabase
from ai.retriever import DocumentRetriever
from ai.chain import RAGChain
from ai.sql_loader import load_sql_file, create_sql_documents

# Para PDF (opcional)
from langchain_community.document_loaders import PyPDFLoader

# Configurar logging
logging.basicConfig(
  level=logging.INFO,
  format='%(asctime)s - %(levelname)s - %(message)s'
)

def load_from_pdf():
  """Cargar desde PDF"""
  if not DOC_PATH.exists():
    raise FileNotFoundError(f"PDF no encontrado: {DOC_PATH}")
  
  loader = PyPDFLoader(str(DOC_PATH))
  documents = loader.load()
  logging.info(f"PDF cargado: {len(documents)} páginas")
  return documents

def load_from_sql():
  """Cargar desde archivo SQL"""
  if not SQL_PATH.exists():
    raise FileNotFoundError(f"SQL no encontrado: {SQL_PATH}")
  
  # Opción 1: Cargar como un solo documento
  documents = load_sql_file(SQL_PATH)
  
  # Opción 2: Dividir por consultas individuales
  # documents = create_sql_documents(SQL_PATH, chunk_by_query=True)
  
  logging.info(f"SQL cargado: {len(documents)} documento(s)")
  return documents

def load_document():
  """Cargar documento según SOURCE_TYPE"""
  if SOURCE_TYPE == "pdf":
    return load_from_pdf()
  elif SOURCE_TYPE == "sql":
    return load_from_sql()
  else:
    raise ValueError(f"SOURCE_TYPE no válido: {SOURCE_TYPE}")

def split_document(documents):
  """Dividir documento en chunks"""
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
  print("📚 SISTEMA RAG CON SQLITE - ASISTENTE DE DOCUMENTOS")
  print("="*70)
  print(f"📁 Base de datos: {DB_PATH}")
  print(f"📄 Fuente: {SOURCE_TYPE.upper()}")
  
  if SOURCE_TYPE == "pdf":
    print(f"📄 PDF: {DOC_PATH}")
  else:
    print(f"📄 SQL: {SQL_PATH}")
  
  print(f"🤖 Modelo: {MODEL_NAME}")
  print(f"📊 Chunk size: {CHUNK_SIZE}")
  print("="*70)

def main():
  """Función principal"""
  print_banner()
  
  # Verificar origen
  if SOURCE_TYPE == "pdf" and not DOC_PATH.exists():
    print(f"\n❌ Error: No se encuentra '{DOC_PATH}'")
    return
  elif SOURCE_TYPE == "sql" and not SQL_PATH.exists():
    print(f"\n❌ Error: No se encuentra '{SQL_PATH}'")
    print("   Crea la carpeta 'queries' y coloca tu archivo consulta.sql")
    return
  
  # Inicializar base de datos
  db = VectorDatabase()
  
  # Si la base está vacía, procesar documento
  if db.count() == 0:
    print("\n🔄 Procesando documento por primera vez...")
    documents = load_document()
    print("✂️  Dividiendo en fragmentos...")
    chunks = split_document(documents)
    print("🧠 Generando embeddings...")
    db.add_chunks(chunks)
  else:
    print("\n📂 Usando base de datos existente")
  
  # Mostrar estadísticas
  info = db.get_info()
  print(f"\n📊 Estadísticas: {info['documents']} chunks, {info['size_kb']:.2f} KB")
  
  # Crear retriever y chain
  print("\n🔧 Inicializando...")
  retriever = DocumentRetriever(db, k=DEFAULT_K)
  chain = RAGChain(retriever)
  
  print("\n✅ SISTEMA LISTO")
  print("-"*70)
  
  # Bucle de preguntas
  question_count = 0
  while True:
    question = input("\n🤔 Pregunta sobre el SQL/PDF (0 para salir): ").strip()
    
    if question == '0':
      break
    
    if not question:
      continue
    
    question_count += 1
    print(f"\n🔍 Buscando... (#{question_count})")
    
    try:
      answer = chain.ask(question)
      print(f"\n💡 Respuesta:\n{answer}")
      print("-"*70)
    except Exception as e:
      logging.error(f"Error: {e}")
      print(f"\n❌ Error: {e}")
  
  # Limpiar
  db.close()
  print(f"\n👋 ¡Hasta luego! ({question_count} preguntas)")

if __name__ == "__main__":
  main()