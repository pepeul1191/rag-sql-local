# ai/retriver.py
"""Módulo para recuperar documentos relevantes"""
from ai.database import VectorDatabase

class DocumentRetriever:
  """Recuperador de documentos"""
  
  def __init__(self, vector_db, k=5):
    self.vector_db = vector_db
    self.k = k
  
  def search(self, query):
    """Buscar documentos relevantes para la query"""
    return self.vector_db.search(query, k=self.k)
  
  def __call__(self, query):
    """Permite llamar al objeto como función"""
    return self.search(query)