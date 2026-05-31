"""Sistema RAG con SQLite - Punto de entrada principal"""
import sys
import os
from pathlib import Path

# Agregar el directorio padre al path para poder importar ai
sys.path.insert(0, str(Path(__file__).parent.parent))

import logging
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Ahora importa desde ai
from ai.config import (
  DOC_PATH, DB_PATH, MODEL_NAME, CHUNK_SIZE, 
  CHUNK_OVERLAP, SEPARATORS, DEFAULT_K
)
from ai.database import VectorDatabase
from ai.retriever import DocumentRetriever
from ai.chain import RAGChain

# Configurar logging
logging.basicConfig(
  level=logging.INFO,
  format='%(asctime)s - %(levelname)s - %(message)s'
)

def load_document():
  """Cargar y dividir el documento PDF"""
  if not DOC_PATH.exists():
    raise FileNotFoundError(f"PDF no encontrado: {DOC_PATH}")
  
  loader = PyPDFLoader(str(DOC_PATH))
  documents = loader.load()
  logging.info(f"Cargado: {len(documents)} páginas")
  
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
  print(f"📄 Documento: {DOC_PATH}")
  print(f"🤖 Modelo: {MODEL_NAME}")
  print(f"📊 Chunk size: {CHUNK_SIZE}")
  print("="*70)

def main():
  """Función principal"""
  print_banner()
  
  # Verificar documento
  if not DOC_PATH.exists():
    print(f"\n❌ Error: No se encuentra '{DOC_PATH}'")
    return
  
  # Inicializar base de datos
  db = VectorDatabase()
  
  # Si la base está vacía, procesar documento
  if db.count() == 0:
    print("\n🔄 Procesando documento por primera vez...")
    chunks = load_document()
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
    question = input("\n🤔 Pregunta (0 para salir): ").strip()
    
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