# main/views.py
from flask import render_template
from .application import APP

@APP.route("/")
def home():
  return render_template("index.html")