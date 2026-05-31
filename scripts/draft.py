from langchain_ollama import OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import ChatOllama
from langchain_core.runnables import RunnablePassthrough
from langchain_community.document_loaders import PyPDFLoader
import sqlite3
import sqlite_vec
import json
import logging
import os
import threading
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)

# Constants
BASE_DIR = Path(__file__).parent.parent
DB_DIR = BASE_DIR / "db"
DB_PATH = DB_DIR / "vector_db.sqlite"
DOC_PATH = BASE_DIR / "articulo.pdf"
MODEL_NAME = "llama3.2" # gemma:2b
EMBEDDING_MODEL = "nomic-embed-text"
TABLE_NAME = "documents"

class SQLiteVectorDB:
  """Clase thread-safe para manejar la base de datos vectorial con SQLite"""

  def __init__(self, db_path=DB_PATH, table_name=TABLE_NAME):
    self.db_path = Path(db_path)
    self.table_name = table_name
    self.embeddings_model = OllamaEmbeddings(model=EMBEDDING_MODEL)
    self._local = threading.local()  # Almacenamiento por hilo
    self._initialize_db()

  def _get_connection(self):
    """Obtener conexión específica del hilo actual"""
    if not hasattr(self._local, 'conn'):
      self._local.conn = self._create_connection()
    return self._local.conn

  def _create_connection(self):
    """Crear una nueva conexión SQLite"""
    os.makedirs(self.db_path.parent, exist_ok=True)

    conn = sqlite3.connect(str(self.db_path))
    conn.enable_load_extension(True)

    try:
      sqlite_vec.load(conn)
      logging.debug("sqlite-vec extension loaded in thread")
    except Exception as e:
      logging.error(f"Failed to load sqlite-vec: {e}")
      raise

    return conn

  def _initialize_db(self):
    """Inicializar la base de datos (ejecutar una vez)"""
    conn = self._get_connection()

    # Crear tabla vectorial virtual
    conn.execute(f"""
      CREATE VIRTUAL TABLE IF NOT EXISTS {self.table_name}
      USING vec0(embedding float[768])
    """)

    # Crear tabla auxiliar para metadatos
    conn.execute(f"""
      CREATE TABLE IF NOT EXISTS {self.table_name}_meta (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        rowid INTEGER,
        chunk_id INTEGER,
        content TEXT,
        metadata TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
      )
    """)

    conn.commit()
    logging.info(f"SQLite database initialized at {self.db_path}")

  def add_documents(self, chunks):
    """Añadir documentos a la base de datos vectorial"""
    conn = self._get_connection()
    logging.info(f"Adding {len(chunks)} documents to SQLite...")

    for idx, chunk in enumerate(chunks):
      try:
        # Generar embedding para el chunk
        embedding = self.embeddings_model.embed_query(chunk.page_content)

        # Insertar en tabla vectorial
        cursor = conn.execute(f"""
          INSERT INTO {self.table_name} (embedding)
          VALUES (?)
        """, (json.dumps(embedding),))

        rowid = cursor.lastrowid

        # Insertar metadatos
        conn.execute(f"""
          INSERT INTO {self.table_name}_meta (rowid, chunk_id, content, metadata)
          VALUES (?, ?, ?, ?)
        """, (
          rowid,
          idx,
          chunk.page_content,
          json.dumps(chunk.metadata)
        ))

        if (idx + 1) % 10 == 0:
          logging.info(f"Processed {idx + 1}/{len(chunks)} chunks")

      except Exception as e:
        logging.error(f"Error adding chunk {idx}: {e}")
        continue

    conn.commit()
    logging.info(f"Successfully added {len(chunks)} documents")
    logging.info(f"Database size: {os.path.getsize(self.db_path) / 1024:.2f} KB")

  def similarity_search(self, query, k=5):
    """Buscar documentos similares (thread-safe)"""
    from langchain_core.documents import Document

    try:
      # Obtener conexión del hilo actual
      conn = self._get_connection()

      # Generar embedding para la consulta
      query_embedding = self.embeddings_model.embed_query(query)

      # Búsqueda con sintaxis correcta de sqlite-vec
      results = conn.execute(f"""
        SELECT
          v.rowid,
          m.content,
          m.metadata,
          v.distance
        FROM {self.table_name} v
        JOIN {self.table_name}_meta m ON v.rowid = m.rowid
        WHERE v.embedding MATCH ? AND k = ?
        ORDER BY v.distance
      """, (json.dumps(query_embedding), k)).fetchall()

      # Formatear resultados
      documents = []
      for rowid, content, metadata, distance in results:
        doc = Document(
          page_content=content,
          metadata=json.loads(metadata) if metadata else {}
        )
        documents.append(doc)
        logging.debug(f"Found match (distance: {distance:.4f})")

      logging.info(f"Found {len(documents)} relevant documents")
      return documents

    except Exception as e:
      logging.error(f"Error in similarity search: {e}")
      import traceback
      traceback.print_exc()
      return []

  def count_documents(self):
    """Contar documentos en la base de datos"""
    try:
      conn = self._get_connection()
      result = conn.execute(f"SELECT COUNT(*) FROM {self.table_name}_meta").fetchone()
      return result[0] if result else 0
    except Exception as e:
      logging.error(f"Error counting documents: {e}")
      return 0

  def get_db_info(self):
    """Obtener información sobre la base de datos"""
    count = self.count_documents()
    size = os.path.getsize(self.db_path) if self.db_path.exists() else 0
    return {
      "path": str(self.db_path),
      "size_kb": size / 1024,
      "document_count": count,
      "table": self.table_name
    }

  def close(self):
    """Cerrar todas las conexiones"""
    if hasattr(self._local, 'conn'):
      self._local.conn.close()
      logging.info("Database connection closed")

def check_existing_db():
  """Verificar si la base de datos SQLite ya existe y tiene documentos"""
  if DB_PATH.exists():
    try:
      db = SQLiteVectorDB()
      count = db.count_documents()
      db.close()
      if count > 0:
        logging.info(f"Found existing database with {count} documents")
        return True
    except Exception as e:
      logging.warning(f"Existing DB issue: {e}")
  return False

def load_pdf_with_pypdf(doc_path):
  """Cargar PDF usando PyPDFLoader"""
  doc_path = Path(doc_path)
  if not doc_path.exists():
    logging.error(f"PDF file not found: {doc_path}")
    return None

  try:
    loader = PyPDFLoader(str(doc_path))
    documents = loader.load()
    logging.info(f"PDF loaded successfully: {len(documents)} pages")
    return documents
  except Exception as e:
    logging.error(f"Error loading PDF: {e}")
    return None

def split_documents(documents):
  """Dividir documentos en chunks"""
  text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=200,
    separators=["\n\n", "\n", ". ", " ", ""]
  )
  chunks = text_splitter.split_documents(documents)
  logging.info(f"Documents split into {len(chunks)} chunks")
  return chunks

def create_vector_db(chunks):
  """Crear una base de datos vectorial desde chunks"""
  vector_db = SQLiteVectorDB()
  vector_db.add_documents(chunks)
  return vector_db

class SimpleRetriever:
  """Retriever thread-safe"""

  def __init__(self, vector_db, k=5):
    self.vector_db = vector_db
    self.k = k

  def get_relevant_documents(self, query):
    """Obtener documentos relevantes"""
    return self.vector_db.similarity_search(query, k=self.k)

  def invoke(self, query):
    """Interface para LangChain"""
    return self.get_relevant_documents(query)

def create_chain(retriever):
  """Crear la cadena de LangChain"""
  llm = ChatOllama(model=MODEL_NAME)

  template = """Eres un asistente experto en el contenido del documento proporcionado.
Responde la pregunta basándote SÓLO en el siguiente contexto:

{context}

Pregunta: {question}

Reglas:
1. Si el contexto no contiene información relevante, responde: "No encontré información sobre eso en el documento"
2. Sé conciso y directo (máximo 3-4 oraciones)
3. Responde en español
4. No inventes información fuera del contexto

Respuesta:"""

  prompt = ChatPromptTemplate.from_template(template)

  def format_context(docs):
    if not docs:
      return "No se encontró información relevante en el documento."
    return "\n\n---\n\n".join([doc.page_content for doc in docs])

  chain = (
    {
      "context": lambda q: format_context(retriever.get_relevant_documents(q)),
      "question": RunnablePassthrough()
    }
    | prompt
    | llm
    | StrOutputParser()
  )

  return chain

def main():
  print("\n" + "="*70)
  print("📚 SISTEMA RAG CON SQLITE - ASISTENTE DE DOCUMENTOS")
  print("="*70)
  print(f"📁 Base de datos: {DB_PATH}")
  print(f"📄 Documento: {DOC_PATH}")

  # Verificar si el PDF existe
  if not DOC_PATH.exists():
    logging.error(f"PDF file not found: {DOC_PATH}")
    print(f"\n❌ Error: No se encuentra el archivo '{DOC_PATH}'")
    return

  # Verificar o crear base de datos
  db_exists = check_existing_db()

  if not db_exists:
    print("\n🔄 Procesando documento por primera vez...")
    documents = load_pdf_with_pypdf(DOC_PATH)

    if documents is None:
      return

    print("✂️  Dividiendo en fragmentos...")
    chunks = split_documents(documents)

    print("🧠 Generando embeddings y guardando en SQLite...")
    vector_db = create_vector_db(chunks)
  else:
    print("\n📂 Cargando base de datos existente...")
    vector_db = SQLiteVectorDB()

  # Mostrar estadísticas
  info = vector_db.get_db_info()
  print(f"\n📊 Estadísticas:")
  print(f"   • Documentos indexados: {info['document_count']}")
  print(f"   • Tamaño: {info['size_kb']:.2f} KB")

  # Crear retriever y chain
  print("\n🔧 Inicializando motor de búsqueda...")
  retriever = SimpleRetriever(vector_db, k=5)
  chain = create_chain(retriever)

  print("\n" + "="*70)
  print("✅ SISTEMA LISTO - Puedes hacer preguntas sobre el documento")
  print("="*70)

  # Prueba rápida de búsqueda
  print("\n🔍 Probando búsqueda...")
  test_results = vector_db.similarity_search("metodología", k=2)
  if test_results:
    print(f"✅ Búsqueda funcionando: {len(test_results)} resultados encontrados")
  else:
    print("⚠️  Advertencia: La búsqueda no encontró resultados")

  # Interacción con el usuario
  question_count = 0
  while True:
    question = input("\n🤔 Pregunta (0 para salir): ").strip()

    if question == '0':
      break

    if not question:
      print("❓ Por favor, escribe una pregunta válida")
      continue

    question_count += 1
    print(f"\n🔍 Buscando respuesta (Pregunta #{question_count})...")

    try:
      response = chain.invoke(question)
      print(f"\n💡 Respuesta:\n{response}")
      print("\n" + "-"*70)
    except Exception as e:
      logging.error(f"Error processing question: {e}")
      print(f"\n❌ Error al procesar la pregunta: {e}")

  # Limpiar
  vector_db.close()
  print(f"\n👋 ¡Hasta luego!")
  print(f"💾 La base de datos se ha guardado en: {DB_PATH}")
  print(f"📊 Total de preguntas realizadas: {question_count}")

if __name__ == "__main__":
  main()