"""Módulo para crear la cadena de procesamiento - Generador y ejecutor de SQL"""
from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import ChatOllama
from langchain_core.runnables import RunnablePassthrough
from ai.config import MODEL_NAME, SYSTEM_PROMPT
from ai.sql_executor import SQLExecutor

class RAGChain:
  """Cadena RAG para generar y ejecutar SQL queries"""
  
  def __init__(self, retriever, auto_execute=True):
    self.retriever = retriever
    self.llm = ChatOllama(model=MODEL_NAME)
    self.sql_executor = SQLExecutor()
    self.auto_execute = auto_execute
    self.chain = self._build_chain()
  
  def _build_chain(self):
    """Construir la cadena de procesamiento para generar SQL"""
    
    template = """{system_prompt}

## Esquema de la base de datos (CREATE TABLE statements):
{context}

## Pregunta del usuario en lenguaje natural:
{question}

## Instrucciones adicionales:
- Genera SOLO la consulta SQL, sin texto adicional
- Usa SELECT como comando principal
- Asegúrate que la sintaxis SQL sea compatible con SQLite
- No incluyas comandos peligrosos (DROP, DELETE, UPDATE, INSERT)
- Los paises no tiene tildes, todos los nombres de los paises están en ingles

## Tu respuesta (solo el SQL):"""

    prompt = ChatPromptTemplate.from_template(template)
    
    def format_context(docs):
      if not docs:
        return "No se encontraron definiciones de tablas en el esquema."
      
      formatted = []
      for doc in docs:
        table_info = doc.page_content
        if "table_name" in doc.metadata:
          table_info = f"-- Tabla: {doc.metadata['table_name']}\n{doc.page_content}"
        formatted.append(table_info)
      
      return "\n\n".join(formatted)
    
    return (
      {
        "system_prompt": lambda _: SYSTEM_PROMPT,
        "context": lambda q: format_context(self.retriever.search(q)),
        "question": RunnablePassthrough()
      }
      | prompt
      | self.llm
      | StrOutputParser()
    )
  
  def ask(self, question):
    """Generar SQL query a partir de pregunta en lenguaje natural"""
    response = self.chain.invoke(question)
    sql_query = self._extract_sql(response)
    
    result = {
      "natural_language": question,
      "generated_sql": sql_query,
      "valid": False,
      "executed": False
    }
    
    # Validar SQL
    is_valid, message = self.sql_executor.validate_query(sql_query)
    result["valid"] = is_valid
    result["validation_message"] = message
    
    # Ejecutar si es válido y auto_execute está activado
    if is_valid and self.auto_execute:
      print('1 +++++++++++++++++++++++++++++++++')
      execution_result = self.sql_executor.execute_query(sql_query)
      result["executed"] = True
      result["execution"] = execution_result
    
    return result
  
  def ask_only_sql(self, question):
    """Solo generar SQL sin ejecutar"""
    response = self.chain.invoke(question)
    sql_query = self._extract_sql(response)
    return sql_query
  
  def execute_sql(self, sql_query):
    """Ejecutar una consulta SQL directamente"""
    return self.sql_executor.execute_query(sql_query)
  
  def _extract_sql(self, response):
    """Extraer la consulta SQL de la respuesta"""
    import re
    
    # Buscar SQL dentro de bloques de código
    sql_match = re.search(r'```sql\n(.*?)\n```', response, re.DOTALL | re.IGNORECASE)
    if sql_match:
      return sql_match.group(1).strip()
    
    # Buscar SQL sin bloques de código
    sql_match = re.search(r'(SELECT)\s+.*?(;|$)', 
                          response, re.DOTALL | re.IGNORECASE)
    if sql_match:
      return sql_match.group(0).strip()
    
    # Si no encuentra SQL, devolver la respuesta original
    return response.strip()