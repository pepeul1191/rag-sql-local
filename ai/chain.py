# ai/chain.py
"""Módulo para crear la cadena de procesamiento"""
from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import ChatOllama
from langchain_core.runnables import RunnablePassthrough
from ai.config import (
  MODEL_NAME
)

class RAGChain:
  """Cadena RAG completa"""
  
  def __init__(self, retriever):
    self.retriever = retriever
    self.llm = ChatOllama(model=MODEL_NAME)
    self.chain = self._build_chain()
  
  def _build_chain(self):
    """Construir la cadena de procesamiento"""
    template = """Eres un asistente experto en el documento.
Responde la pregunta basándote SÓLO en el siguiente contexto:

{context}

Pregunta: {question}

Reglas:
1. Si no hay información relevante, di: "No encontré información sobre eso"
2. Sé conciso (3-4 oraciones máximo)
3. Responde en español
4. No inventes información

Respuesta:"""

    prompt = ChatPromptTemplate.from_template(template)
    
    def format_context(docs):
      if not docs:
        return "No se encontró información relevante."
      return "\n\n---\n\n".join([doc.page_content for doc in docs])
    
    return (
      {
        "context": lambda q: format_context(self.retriever.search(q)),
        "question": RunnablePassthrough()
      }
      | prompt
      | self.llm
      | StrOutputParser()
    )
  
  def ask(self, question):
    """Hacer una pregunta al sistema"""
    return self.chain.invoke(question)