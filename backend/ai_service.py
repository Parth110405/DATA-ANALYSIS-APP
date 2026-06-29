import os
import requests
import json
import re
import base64
import tempfile
import logging
from .config import TABLE_NAME
from .database import get_db_connection
from .data_service import get_df_columns
import pandas as pd

logger = logging.getLogger(__name__)

# Try importing faster_whisper
try:
    from faster_whisper import WhisperModel
    HAS_WHISPER = True
except ImportError:
    HAS_WHISPER = False

whisper_model = None

def get_gemini_summary(api_key, model='gemini-2.5-flash'):
    columns = get_df_columns()
    if not columns: return {"error": "No data available."}
    
    if not api_key:
        return {"summary": "Please provide a Gemini API Key in Settings to generate an AI summary of your dataset."}

    try:
        conn = get_db_connection()
        # Get a sample of data (first 5 rows) and info
        df = pd.read_sql(f"SELECT * FROM {TABLE_NAME} LIMIT 5", conn)
        conn.close()
        
        data_sample = df.to_markdown(index=False)
        
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        headers = {'Content-Type': 'application/json'}
        
        prompt = f"""
        Role: Expert Data Analyst.
        Task: Analyze the following dataset sample and schema to provide a comprehensive summary.
        
        Dataset Schema: {json.dumps(columns)}
        Data Sample:
        {data_sample}
        
        Output Requirements:
        1. **Dataset Overview**: A concise paragraph describing what this dataset represents.
        2. **Key Points**: A bulleted list of 3-5 interesting observations, potential data quality issues, or structural details (e.g., "Contains time-series data", "High cardinality in column X").
        
        Format the output using HTML tags (<h3> for titles, <p> for text, <ul>/<li> for lists) so it can be directly rendered. Do not use Markdown backticks.
        """
        
        payload = { "contents": [{"parts": [{"text": prompt}]}] }
        
        response = requests.post(url, headers=headers, json=payload)
        
        # Fallback Logic
        if response.status_code in [404, 400]:
             fallback_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
             response = requests.post(fallback_url, headers=headers, json=payload)
             
        if response.status_code == 200:
            result = response.json()
            if 'candidates' in result and result['candidates']:
                text_resp = result['candidates'][0]['content']['parts'][0]['text']
                # Clean up markdown code blocks if present
                text_resp = text_resp.replace('```html', '').replace('```', '')
                return {"summary": text_resp}
            else:
                return {"summary": "AI returned no content."}
        else:
            return {"summary": f"Error generating summary: {response.text}"}

    except Exception as e:
        return {"summary": f"An error occurred: {str(e)}"}

def query_dataset(user_query, api_key, model='gemini-2.5-flash'):
    columns = get_df_columns()
    if not columns: return {"error": "No data available."}
    
    if not user_query: return {"error": "Query cannot be empty."}

    if api_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            headers = {'Content-Type': 'application/json'}
            
            context = f"""
            Role: Expert Data Analyst.
            Dataset Schema: {json.dumps(columns)}
            Task: Answer the user's question about the dataset.
            User Query: {user_query}
            Response Format: JSON with keys 'answer' (string) and 'chart_spec' (optional JSON for ECharts).
            """
            
            payload = { "contents": [{"parts": [{"text": context}]}] }
            
            response = requests.post(url, headers=headers, json=payload)
            
            # Fallback Logic
            if response.status_code in [404, 400]:
                fallback_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
                response = requests.post(fallback_url, headers=headers, json=payload)

            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result and result['candidates']:
                    text_resp = result['candidates'][0]['content']['parts'][0]['text']
                    try:
                        json_match = re.search(r'\{.*\}', text_resp, re.DOTALL)
                        if json_match:
                            parsed = json.loads(json_match.group(0))
                            return parsed
                    except:
                        pass
                    return {"answer": text_resp, "chart_spec": None}
                else:
                    return {"answer": "AI returned no content.", "chart_spec": None}
            else:
                return {"answer": f"API Error: {response.text}", "chart_spec": None}
        except Exception as e:
            return {"answer": f"Internal Server Error: {str(e)}", "chart_spec": None}

    return {
        "answer": f"Offline Mode: I see your dataset has {len(columns.get('all', []))} columns. Please provide a Gemini API Key in the settings to enable full AI analysis.",
        "chart_spec": None
    }

def transcribe_audio_service(audio_data):
    global whisper_model
    
    if not HAS_WHISPER:
        raise ImportError("Library 'faster-whisper' not found.")

    # Lazy load model
    if whisper_model is None:
        logger.info("Loading Faster Whisper model...")
        whisper_model = WhisperModel("tiny", device="cpu", compute_type="int8")

    # Clean up base64 string
    if "base64," in audio_data:
        audio_data = audio_data.split("base64,")[1]
        
    # Save to temporary file
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as temp_audio:
            temp_audio.write(base64.b64decode(audio_data))
            temp_path = temp_audio.name
        
        segments, info = whisper_model.transcribe(temp_path, beam_size=5)
        text = " ".join([segment.text for segment in segments])
        return text.strip()
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
