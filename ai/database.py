"""Módulo para manejar la base de datos vectorial"""
import sqlite3
import sqlite_vec
import json
import logging
import os
import threading
from pathlib import Path
from langchain_ollama import OllamaEmbeddings
from langchain_core.documents import Document
from .config import DB_PATH, TABLE_NAME, EMBEDDING_MODEL

class VectorDatabase:
  """Base de datos vectorial thread-safe usando SQLite"""

  def __init__(self):
    self.db_path = DB_PATH
    self.table_name = TABLE_NAME
    self.embeddings_model = OllamaEmbeddings(model=EMBEDDING_MODEL)
    self._local = threading.local()
    self._initialize_db()

  def _get_connection(self):
    """Obtener conexión del hilo actual"""
    if not hasattr(self._local, 'conn'):
      self._local.conn = self._create_connection()
    return self._local.conn

  def _create_connection(self):
    """Crear nueva conexión SQLite"""
    os.makedirs(self.db_path.parent, exist_ok=True)
    conn = sqlite3.connect(str(self.db_path))
    conn.enable_load_extension(True)
    sqlite_vec.load(conn)
    return conn

  def _initialize_db(self):
    """Inicializar tablas si no existen"""
    conn = self._get_connection()
    
    conn.execute(f"""
      CREATE VIRTUAL TABLE IF NOT EXISTS {self.table_name}
      USING vec0(embedding float[768])
    """)
    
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
    logging.info(f"Database initialized: {self.db_path}")

  def add_chunks(self, chunks):
    """Añadir chunks a la base de datos"""
    conn = self._get_connection()
    logging.info(f"Adding {len(chunks)} chunks...")

    for idx, chunk in enumerate(chunks):
      try:
        embedding = self.embeddings_model.embed_query(chunk.page_content)
        
        cursor = conn.execute(f"""
          INSERT INTO {self.table_name} (embedding) VALUES (?)
        """, (json.dumps(embedding),))
        
        rowid = cursor.lastrowid
        conn.execute(f"""
          INSERT INTO {self.table_name}_meta (rowid, chunk_id, content, metadata)
          VALUES (?, ?, ?, ?)
        """, (rowid, idx, chunk.page_content, json.dumps(chunk.metadata)))
        
        if (idx + 1) % 10 == 0:
          logging.info(f"Processed {idx + 1}/{len(chunks)}")

      except Exception as e:
        logging.error(f"Error adding chunk {idx}: {e}")

    conn.commit()
    logging.info(f"Added {len(chunks)} chunks")

  def search(self, query, k=None):
    """Buscar chunks similares a la query"""
    from .config import DEFAULT_K
    
    if k is None:
      k = DEFAULT_K
      
    conn = self._get_connection()
    query_embedding = self.embeddings_model.embed_query(query)
    
    results = conn.execute(f"""
      SELECT m.content, m.metadata, v.distance
      FROM {self.table_name} v
      JOIN {self.table_name}_meta m ON v.rowid = m.rowid
      WHERE v.embedding MATCH ? AND k = ?
      ORDER BY v.distance
    """, (json.dumps(query_embedding), k)).fetchall()
    
    documents = []
    for content, metadata, distance in results:
      doc = Document(
        page_content=content,
        metadata=json.loads(metadata) if metadata else {}
      )
      documents.append(doc)
    
    logging.info(f"Found {len(documents)} documents")
    return documents

  def count(self):
    """Contar documentos en la base"""
    conn = self._get_connection()
    result = conn.execute(f"SELECT COUNT(*) FROM {self.table_name}_meta").fetchone()
    return result[0] if result else 0

  def get_info(self):
    """Obtener información de la base de datos"""
    return {
      "path": str(self.db_path),
      "size_kb": os.path.getsize(self.db_path) / 1024,
      "documents": self.count(),
      "table": self.table_name
    }

  def close(self):
    """Cerrar todas las conexiones"""
    if hasattr(self._local, 'conn'):
      self._local.conn.close()