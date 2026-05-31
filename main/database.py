# main/database.py
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pathlib import Path

class Serilizable:
  def to_dict(self):
    return {key: value for key, value in self.__dict__.items() if not key.startswith('_') and key != '_sa_instance_state'}

BASE_DIR = Path(__file__).parent.parent  # Va de main/ a la raíz
DB_DIR = BASE_DIR / "db"
DB_PATH = DB_DIR / "app.db"

Base = declarative_base()
engine = create_engine(f'sqlite:///{DB_PATH}')
session_db = sessionmaker()
session_db.configure(bind=engine)