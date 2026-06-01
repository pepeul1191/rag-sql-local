# main/views.py
import logging
from flask import render_template, request, jsonify

from ai.chain import RAGChain
from ai.database import VectorDatabase
from ai.retriever import DocumentRetriever
from scripts.demo_sql_executor import print_results
from .application import APP
from ai.config import (
  SQL_SCHEMA_PATH, DB_PATH, MODEL_NAME, CHUNK_SIZE,
  CHUNK_OVERLAP, SEPARATORS, DEFAULT_K
)

@APP.route("/")
def home():
  return render_template("index.html")

@APP.route("/to-sql", methods=["POST"])
def to_sql():
  try:
    question = request.form.get("question", "").strip()

    if not question:
      return jsonify({
        "status": "error",
        "message": "question es requerido"
      }), 400
    
    # Inicializar base de datos vectorial
    db = VectorDatabase()
    info = db.get_info()
    print(f"\n📊 Estadísticas: {info['documents']} chunks, {info['size_kb']:.2f} KB")

    # Crear chain
    print("\n🔧 Inicializando...")
    retriever = DocumentRetriever(db, k=DEFAULT_K)
    chain = RAGChain(retriever, auto_execute=True)
    
    # Generar y ejecutar SQL
    result = chain.ask(question)
          
    db.close()

    if result['executed'] and result['execution']['success']:
      exec_result = result['execution']
      
      print(f"\n📊 Ejecución exitosa: {exec_result['row_count']} filas")

    elif result['executed'] and not result['execution']['success']:
      print(f"\n❌ Error de ejecución: {result['execution']['error']}")

      return jsonify({
        "status": "error",
        "data": result,
        "message": result['execution']['error'],
        "error": result['execution']['error']
      }), 400

    else:
      return jsonify({
        "status": "error",
        "data": result,
        "message": "No fue posible ejecutar la consulta",
        "error": "execution_failed"
      }), 400

    response = {
      "status": "success",
      "data": result,
      "message": "ok",
      "error": None
    }

    return jsonify(response)

  except Exception as e:
    logging.error(f"Error: {e}")
    print(f"\n❌ Error: {e}")

    return jsonify({
      "status": "error",
      "message": str(e)
    }), 500