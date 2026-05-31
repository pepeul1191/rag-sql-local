"""Módulo para crear la cadena de procesamiento - Generador de SQL"""
from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import ChatOllama
from langchain_core.runnables import RunnablePassthrough
from ai.config import MODEL_NAME, SYSTEM_PROMPT

class RAGChain:
  """Cadena RAG para generar SQL queries"""
  
  def __init__(self, retriever):
    self.retriever = retriever
    self.llm = ChatOllama(model=MODEL_NAME)
    self.chain = self._build_chain()
  
  def _build_chain(self):
    """Construir la cadena de procesamiento para generar SQL"""
    
    template = """{system_prompt}

## Esquema de la base de datos (CREATE TABLE statements):
{context}

## Pregunta del usuario en lenguaje natural:
{question}

## Instrucciones adicionales:
- Genera SOLO la consulta SQL, sin texto adicional fuera del bloque de código
- Usa el formato ```sql ... ``` para la respuesta
- Si la pregunta no es clara, genera la consulta más probable
- Si se necesita JOIN, incluye las condiciones apropiadas

## Tu respuesta (solo el SQL):"""

    prompt = ChatPromptTemplate.from_template(template)
    
    def format_context(docs):
      if not docs:
        return "No se encontraron definiciones de tablas en el esquema."
      
      # Formatear las definiciones de tablas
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
    return self._extract_sql(response)
  
  def _extract_sql(self, response):
    """Extraer la consulta SQL de la respuesta"""
    import re
    
    # Buscar SQL dentro de bloques de código
    sql_match = re.search(r'```sql\n(.*?)\n```', response, re.DOTALL | re.IGNORECASE)
    if sql_match:
      return sql_match.group(1).strip()
    
    # Buscar SQL sin bloques de código
    sql_match = re.search(r'(SELECT|INSERT|UPDATE|DELETE|WITH)\s+.*?(;|$)', 
                          response, re.DOTALL | re.IGNORECASE)
    if sql_match:
      return sql_match.group(0).strip()
    
    # Si no encuentra SQL, devolver la respuesta original
    return response