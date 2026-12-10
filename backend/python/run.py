"""
ProcureSphere - Entry point application runner.
"""
import os
from app import create_app

app = create_app(os.environ.get('FLASK_ENV', 'development'))

if __name__ == '__main__':
    print("==================================================")
    print(" Starting ProcureSphere Application Server... ")
    print(" Local URL: http://127.0.0.1:5000")
    print("==================================================")
    app.run(host='127.0.0.1', port=5000, debug=True)
