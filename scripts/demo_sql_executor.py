"""Sistema RAG para generar y ejecutar SQL queries"""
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
  
  documents = create_schema_documents(SQL_SCHEMA_PATH, chunk_by_table=True)
  logging.info(f"Esquema cargado: {len(documents)} tablas")
  return documents

def split_schema(documents):
  """Dividir esquema en chunks"""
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
  print("🔍 SISTEMA RAG - LENGUAJE NATURAL A SQL")
  print("="*70)
  print(f"📁 Base de datos: {DB_PATH}")
  print(f"📄 Esquema: {SQL_SCHEMA_PATH}")
  print(f"🤖 Modelo: {MODEL_NAME}")
  print("="*70)

def print_results(result):
  """Mostrar resultados de la consulta"""
  print("\n" + "="*70)
  print("📝 RESULTADOS")
  print("="*70)
  
  print(f"\n📖 Pregunta original:")
  print(f"   {result['natural_language']}")
  
  print(f"\n💻 SQL Generado:")
  print(f"   {result['generated_sql']}")
  
  print(f"\n✅ Validación: {result['validation_message']}")
  
  if result['executed'] and result['execution']['success']:
    exec_result = result['execution']
    print(f"\n📊 Ejecución exitosa: {exec_result['row_count']} filas")
    
    if exec_result['row_count'] > 0:
      print(f"\n📋 Columnas: {', '.join(exec_result['columns'])}")
      for i, row in enumerate(exec_result['rows']):
        print(f"   {i+1}. {row}")
      '''
      print(f"\n📋 Primeras 5 filas:")
      for i, row in enumerate(exec_result['rows'][:5]):
        print(f"   {i+1}. {row}")
      
      if exec_result['row_count'] > 5:
        print(f"   ... y {exec_result['row_count'] - 5} filas más")
      '''
  elif result['executed'] and not result['execution']['success']:
    print(f"\n❌ Error de ejecución: {result['execution']['error']}")

def main():
  """Función principal"""
  print_banner()
  
  if not SQL_SCHEMA_PATH.exists():
    print(f"\n❌ Error: No se encuentra el archivo de esquema")
    print(f"   Ruta esperada: {SQL_SCHEMA_PATH}")
    return
  
  # Inicializar base de datos vectorial
  db = VectorDatabase()
  
  if db.count() == 0:
    print("\n🔄 Procesando esquema SQL...")
    documents = load_schema()
    chunks = split_schema(documents)
    print("🧠 Generando embeddings...")
    db.add_chunks(chunks)
    
    print("\n📊 Tablas encontradas:")
    for doc in documents:
      if "table_name" in doc.metadata:
        print(f"   • {doc.metadata['table_name']}")
  else:
    print("\n📂 Usando base de datos existente")
  
  info = db.get_info()
  print(f"\n📊 Estadísticas: {info['documents']} chunks, {info['size_kb']:.2f} KB")
  
  # Crear chain
  print("\n🔧 Inicializando...")
  retriever = DocumentRetriever(db, k=DEFAULT_K)
  chain = RAGChain(retriever, auto_execute=True)
  
  print("\n✅ SISTEMA LISTO")
  print("-"*70)
  print("Ejemplos de preguntas:")
  print("  • Muestra los primeros 10 usuarios")
  print("  • Cuántos registros hay en la tabla productos")
  print("  • Lista los nombres de los jugadores del Real Madrid")
  print("  • Promedio de goles por equipo")
  print("-"*70)
  
  question_count = 0
  while True:
    question = input("\n🤔 Describe lo que quieres consultar (0 para salir): ").strip()
    
    if question == '0':
      break
    
    if not question:
      continue
    
    question_count += 1
    print(f"\n🔍 Procesando consulta #{question_count}...")
    
    try:
      # Generar y ejecutar SQL
      result = chain.ask(question)

      #print(result)
      
      # Mostrar resultados
      print_results(result)
      
    except Exception as e:
      logging.error(f"Error: {e}")
      print(f"\n❌ Error: {e}")
  
  db.close()
  print(f"\n👋 ¡Hasta luego! ({question_count} consultas)")

if __name__ == "__main__":
  main()