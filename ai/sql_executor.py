# ai/sql_executor.py
"""Módulo para ejecutar consultas SQL en la base de datos"""
import logging
from sqlalchemy import text
from main.database import engine, session_db

class SQLExecutor:
  """Ejecutor de consultas SQL"""
  
  def __init__(self):
    self.engine = engine
  
  def execute_query(self, sql_query):
    """Ejecutar una consulta SQL y retornar resultados"""
    try:
      with engine.connect() as conn:
        # Ejecutar consulta raw
        result = conn.execute(text(sql_query))
        
        # Obtener resultados
        rows = result.fetchall()
        columns = result.keys()
        
        # Convertir a lista de diccionarios
        results = []
        for row in rows:
          results.append(dict(zip(columns, row)))
        
        conn.commit()
        
        logging.info(f"Query ejecutada: {len(results)} filas afectadas/retornadas")
        return {
          "success": True,
          "columns": list(columns),
          "rows": results,
          "row_count": len(results),
          "sql": sql_query
        }
        
    except Exception as e:
      logging.error(f"Error ejecutando SQL: {e}")
      return {
        "success": False,
        "error": str(e),
        "sql": sql_query
      }
  
  def execute_with_session(self, sql_query):
    """Ejecutar consulta usando session (alternativa)"""
    try:
      session = session_db()
      result = session.execute(text(sql_query))
      
      rows = result.fetchall()
      columns = result.keys()
      
      results = []
      for row in rows:
        results.append(dict(zip(columns, row)))
      
      session.commit()
      session.close()
      
      return {
        "success": True,
        "columns": list(columns),
        "rows": results,
        "row_count": len(results),
        "sql": sql_query
      }
      
    except Exception as e:
      logging.error(f"Error ejecutando SQL: {e}")
      return {
        "success": False,
        "error": str(e),
        "sql": sql_query
      }
  
  def validate_query(self, sql_query):
    """Validar que la consulta sea segura (solo SELECT)"""
    sql_upper = sql_query.strip().upper()
    
    # Permitir solo SELECT queries
    if not sql_upper.startswith('SELECT'):
      return False, "Solo se permiten consultas SELECT por seguridad"
    
    # Bloquear comandos peligrosos
    dangerous_keywords = ['DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'TRUNCATE', 'CREATE']
    for keyword in dangerous_keywords:
      if keyword in sql_upper:
        return False, f"No se permite la palabra clave: {keyword}"
    
    return True, "Consulta válida"