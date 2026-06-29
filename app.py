import logging
import os
from flask import Flask, request, jsonify, send_from_directory
from backend.config import UPLOAD_FOLDER, ALLOWED_EXTENSIONS, TABLE_NAME
from backend.database import get_db_connection
from backend.data_service import (
    process_dataframe, load_file_content, get_df_columns, 
    generate_chart_data, suggest_charts, get_correlation_matrix, apply_transformation, get_raw_data,
    export_dataset
)
from backend.ai_service import get_gemini_summary, query_dataset, transcribe_audio_service

app = Flask(__name__, static_folder='static')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("debug.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Ensure upload directory exists
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

# --- CORS & Headers ---
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "running"})

@app.route('/upload', methods=['POST'])
def upload_file():
    logger.info("Upload request received")
    if 'file' not in request.files: 
        return jsonify({"error": "No file part"}), 400
    file = request.files['file']
    if file.filename == '': 
        return jsonify({"error": "No selected file"}), 400
    if file and allowed_file(file.filename):
        try:
            filename = file.filename
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            df = load_file_content(filepath)
            process_dataframe(df)
            
            return jsonify({"success": "File uploaded and processed successfully!"})
        except Exception as e: 
            logger.exception("Error processing file")
            return jsonify({"error": f"Error processing file: {e}"}), 500
    return jsonify({"error": "Invalid file"}), 400

@app.route('/api/history', methods=['GET'])
def get_history():
    try:
        files = []
        if os.path.exists(UPLOAD_FOLDER):
            files = sorted(
                [f for f in os.listdir(UPLOAD_FOLDER) if allowed_file(f)],
                key=lambda x: os.path.getmtime(os.path.join(UPLOAD_FOLDER, x)),
                reverse=True
            )
        return jsonify(files)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/load_history', methods=['POST'])
def load_history():
    data = request.get_json()
    filename = data.get('filename')
    if not filename: return jsonify({"error": "Filename required"}), 400
    
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    if not os.path.exists(filepath): 
        return jsonify({"error": "File not found"}), 404
    
    try:
        df = load_file_content(filepath)
        process_dataframe(df)
        return jsonify({"success": "File loaded successfully!"})
    except Exception as e: 
        return jsonify({"error": f"Error loading file: {e}"}), 500

@app.route('/api/data', methods=['GET', 'POST'])
def get_data():
    filters = None
    if request.method == 'POST':
        filters = request.get_json().get('filters')
    return jsonify(get_raw_data(filters))

@app.route('/api/columns')
def get_columns_route():
    return jsonify(get_df_columns() or {})

@app.route('/api/models')
def get_models():
    return jsonify({
        "default": "gemini-2.5-flash",
        "online": [
            {"name": "Gemini 2.5 Flash", "value": "gemini-2.5-flash"},
            {"name": "Gemini 2.5 Flash Lite", "value": "gemini-2.5-flash-lite"},
            {"name": "Gemini 2.5 Pro", "value": "gemini-2.5-pro"}
        ],
        "local": [{"name": "Llama 3", "value": "llama3"}]
    })

@app.route('/api/data_profile')
def get_data_profile_route():
    columns = get_df_columns()
    if not columns: return jsonify({"kpi_cards": []})
    
    conn = get_db_connection()
    try:
        total_records = conn.execute(f"SELECT COUNT(*) FROM {TABLE_NAME}").fetchone()[0]
        kpi_cards = [{"title": "Total Records", "value": int(total_records), "icon": "table_rows"}]
        
        kpi_cards.append({"title": "Total Columns", "value": len(columns.get("all", [])), "icon": "view_column"})
        kpi_cards.append({"title": "Numerical Fields", "value": len(columns.get("numerical", [])), "icon": "numbers"})
        kpi_cards.append({"title": "Categorical Fields", "value": len(columns.get("categorical", [])), "icon": "category"})
        return jsonify({"kpi_cards": kpi_cards})
    except Exception as e:
        return jsonify({"kpi_cards": []})
    finally:
        conn.close()

@app.route('/api/suggested_charts', methods=['GET', 'POST'])
def get_suggested_charts_route():
    filters = None
    if request.method == 'POST':
        filters = request.get_json().get('filters')
    return jsonify(suggest_charts(filters))

@app.route('/api/customize_chart', methods=['POST'])
def customize_chart_route():
    try:
        data = request.get_json()
        # Support both wrapped format {config: {}, filters: {}} and flat config
        config = data.get('config', data)
        filters = data.get('filters')
        
        # If 'chart_type' is at root, it's a flat config
        if 'chart_type' in data:
            config = data
            
        chart_data = generate_chart_data(config, filters)
        if chart_data: return jsonify(chart_data)
        else: return jsonify({"error": "Could not generate chart."}), 400
    except Exception as e: return jsonify({"error": f"An error occurred: {e}"}), 500

@app.route('/api/correlation')
def get_correlation_route():
    try:
        return jsonify(get_correlation_matrix())
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/api/update_data', methods=['POST'])
def update_data_route():
    req = request.get_json()
    action = req.get('action')
    column = req.get('column')
    
    try:
        apply_transformation(action, column, **req)
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/export', methods=['GET'])
def export_data_route():
    try:
        format = request.args.get('format', 'csv')
        csv_data = export_dataset(format)
        
        from flask import Response
        return Response(
            csv_data,
            mimetype="text/csv",
            headers={"Content-disposition": "attachment; filename=cleaned_data.csv"}
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/summary', methods=['POST'])
def get_summary_route():
    data = request.get_json()
    api_key = data.get('api_key') or os.environ.get("GEMINI_API_KEY")
    model = data.get('model', 'gemini-2.5-flash')
    return jsonify(get_gemini_summary(api_key, model))

@app.route('/api/transcribe', methods=['POST'])
def transcribe_audio_route():
    data = request.get_json()
    audio_data = data.get('audio') 
    
    if not audio_data: return jsonify({"error": "Missing audio data"}), 400
    
    try:
        text = transcribe_audio_service(audio_data)
        return jsonify({"transcription": text})
    except ImportError:
         return jsonify({"error": "Library 'faster-whisper' not found. Please install it using 'pip install faster-whisper'."}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/query', methods=['POST'])
def handle_query_route():
    data = request.get_json()
    user_query = data.get('query')
    api_key = data.get('api_key') or os.environ.get("GEMINI_API_KEY")
    model = data.get('model', 'gemini-2.5-flash')
    
    return jsonify(query_dataset(user_query, api_key, model))

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)
