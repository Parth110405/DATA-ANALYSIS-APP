import os
import sys

# Determine if running in a frozen state (PyInstaller)
if getattr(sys, 'frozen', False):
    # If frozen, use the user's AppData directory for mutable data
    BASE_DIR = os.path.join(os.environ.get('APPDATA', '.'), 'DataAnalystPro')
else:
    # If dev, use the current project directory
    BASE_DIR = os.getcwd()

if not os.path.exists(BASE_DIR):
    os.makedirs(BASE_DIR)

UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'json'}
DB_FILE = os.path.join(BASE_DIR, "analytics.db")
TABLE_NAME = "userdata"
OLLAMA_API_URL = "http://localhost:11434"

# Ensure upload folder exists
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
