# main/application.py
from flask import Flask
from flask_session import Session

APP = Flask(
  __name__,
  static_folder='../static',
  static_url_path='/',
  template_folder='../templates',
)

APP.config['SECRET_KEY'] = 'your_secret_key'
APP.config['SESSION_TYPE'] = 'filesystem'
APP.config['SESSION_PERMANENT'] = False
APP.config['SESSION_USE_SIGNER'] = True
APP.config['SESSION_KEY_PREFIX'] = 'session:'

Session(APP)

from . import views
