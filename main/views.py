import logging
from flask import render_template, request, jsonify
import json
from datetime import datetime

from ai.chain import RAGChain
from ai.database import VectorDatabase
from ai.retriever import DocumentRetriever
from scripts.demo_sql_executor import print_results
from .application import APP
from ai.config import DEFAULT_K


@APP.route("/")
def home():
  return render_template("index.html")


def write_log(entry: dict):
  """Escribe logs en formato JSONL de forma segura"""
  try:
    with open("logs_sql.jsonl", "a", encoding="utf-8") as f:
      f.write(json.dumps(entry, ensure_ascii=False) + "\n")
  except Exception as log_error:
    logging.error(f"Error escribiendo log: {log_error}")


@APP.route("/to-sql", methods=["POST"])
def to_sql():
  result = None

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

    # Validación de ejecución
    if result.get("executed") and result.get("execution", {}).get("success"):
      exec_result = result["execution"]
      print(f"\n📊 Ejecución exitosa: {exec_result.get('row_count', 0)} filas")

    elif result.get("executed") and not result.get("execution", {}).get("success"):
      error_msg = result["execution"].get("error", "Error desconocido")

      print(f"\n❌ Error de ejecución: {error_msg}")

      write_log({
        "status": "failed",
        "timestamp": datetime.utcnow().isoformat(),
        "natural_language": result.get("natural_language"),
        "generated_sql": result.get("generated_sql"),
        "error": error_msg
      })

      return jsonify({
        "status": "error",
        "data": result,
        "message": error_msg,
        "error": error_msg
      }), 400

    else:
      write_log({
        "status": "failed",
        "timestamp": datetime.utcnow().isoformat(),
        "natural_language": result.get("natural_language") if result else None,
        "generated_sql": result.get("generated_sql") if result else None,
        "error": "execution_failed"
      })

      return jsonify({
        "status": "error",
        "data": result,
        "message": "No fue posible ejecutar la consulta",
        "error": "execution_failed"
      }), 400

    # LOG éxito
    write_log({
      "status": "success",
      "timestamp": datetime.utcnow().isoformat(),
      "natural_language": result.get("natural_language"),
      "generated_sql": result.get("generated_sql"),
      "row_count": result.get("execution", {}).get("row_count")
    })

    return jsonify({
      "status": "success",
      "data": result,
      "message": "ok",
      "error": None
    })

  except Exception as e:
    logging.error(f"Error: {e}")
    print(f"\n❌ Error: {e}")

    write_log({
      "status": "error",
      "timestamp": datetime.utcnow().isoformat(),
      "natural_language": result.get("natural_language") if result else None,
      "generated_sql": result.get("generated_sql") if result else None,
      "error": str(e)
    })

    return jsonify({
      "status": "error",
      "message": str(e)
    }), 500