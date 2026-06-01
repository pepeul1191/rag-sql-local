# server.py
from main.application import APP
import main.views

if __name__ == '__main__':
  APP.run(
    debug=True,
    host='0.0.0.0',
    port=5000
  )