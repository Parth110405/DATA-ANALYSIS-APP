<p align="center">
  <h1 align="center">📊 Data Analyst Pro</h1>
  <p align="center">
    <strong>An AI-powered desktop data analysis application built with Electron & Flask</strong>
  </p>
  <p align="center">
    <a href="#features">Features</a> •
    <a href="#tech-stack">Tech Stack</a> •
    <a href="#getting-started">Getting Started</a> •
    <a href="#usage">Usage</a> •
    <a href="#project-structure">Project Structure</a> •
    <a href="#license">License</a>
  </p>
</p>

---

## ✨ Features

### 📁 Data Import & Management
- Upload **CSV**, **Excel (.xlsx)**, and **JSON** files
- Automatic data type detection (numerical, categorical, date)
- File upload history with quick reload
- Export cleaned datasets back to CSV

### 📈 Smart Visualizations
- **Auto-suggested charts** based on your dataset's structure
- Supports **Bar**, **Line**, **Pie**, and **Scatter** charts (powered by ECharts)
- **Custom chart builder** — pick axes, aggregation (Sum / Mean / Count), and chart type
- **Correlation heatmap** for numerical columns
- Interactive filtering and drill-down

### 🤖 AI-Powered Analysis (Google Gemini)
- **One-click AI Summary** — generates a comprehensive overview of your dataset
- **Natural Language Querying** — ask questions about your data in plain English
- Model selection: Gemini 2.5 Flash, Flash Lite, or Pro
- Graceful offline fallback when no API key is configured

### 🎤 Voice Input
- Built-in **speech-to-text** via Faster Whisper (runs locally on CPU)
- Speak your data queries instead of typing

### 🛠️ Data Cleaning & Transformation
- **Drop columns** you don't need
- **Rename columns** for clarity
- **Impute missing values** — Mean, Median, Mode, Zero, "Unknown", or drop rows
- **Outlier removal** — Z-Score or IQR method with configurable thresholds

### 📊 Data Profiling Dashboard
- At-a-glance KPI cards: Total Records, Columns, Numerical Fields, Categorical Fields
- Raw data table view with filtering

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| **Desktop Shell** | Electron 29 |
| **Frontend** | HTML, JavaScript, TailwindCSS 4 |
| **Backend** | Python (Flask) |
| **Database** | SQLite (in-memory analytics) |
| **AI** | Google Gemini API |
| **Speech** | Faster Whisper (local) |
| **Charts** | Apache ECharts |
| **Data Processing** | Pandas, NumPy |

---

## 🚀 Getting Started

### Prerequisites

- **Node.js** (v18+) & **npm**
- **Python** (3.9+)
- **Git**

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/Parth110405/DATA-ANALYSIS-APP.git
   cd DATA-ANALYSIS-APP
   ```

2. **Install Node dependencies**
   ```bash
   npm install
   ```

3. **Set up Python environment**
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS/Linux
   source venv/bin/activate

   pip install -r requirements.txt
   ```

4. **Run the app**
   ```bash
   npm start
   ```
   This launches Electron, which automatically starts the Flask backend and opens the app window.

### Optional: Gemini API Key

To enable AI features (summary & natural language queries), get a free API key from [Google AI Studio](https://aistudio.google.com/apikey) and enter it in the app's **Settings** panel.

---

## 📖 Usage

1. **Upload a dataset** — Click the upload button and select a CSV, Excel, or JSON file
2. **Explore the dashboard** — View auto-generated KPI cards and suggested charts
3. **Customize charts** — Use the chart builder to create custom visualizations
4. **Ask AI** — Type or speak a question about your data (requires Gemini API key)
5. **Clean your data** — Use the transformation tools to drop columns, impute missing values, or remove outliers
6. **Export** — Download the cleaned dataset as CSV

---

## 📂 Project Structure

```
DATA-ANALYSIS-APP/
├── main.js                 # Electron main process
├── preload.js              # Electron preload script (context bridge)
├── index.html              # Main Electron HTML shell
├── app.py                  # Flask backend entry point & API routes
├── backend/
│   ├── config.py           # App configuration (paths, constants)
│   ├── database.py         # SQLite connection helper
│   ├── data_service.py     # Data processing, charts, transformations
│   └── ai_service.py       # Gemini AI & Whisper speech services
├── templates/
│   └── index.html          # Flask-served HTML template
├── static/
│   └── css/
│       ├── input.css       # TailwindCSS source
│       └── output.css      # Compiled CSS
├── package.json            # Node dependencies & scripts
├── requirements.txt        # Python dependencies
├── tailwind.config.js      # TailwindCSS configuration
├── postcss.config.js       # PostCSS configuration
└── .gitignore
```

---

## 🛠️ Development

### Build CSS (if modifying styles)
```bash
npm run build:css
```

### Package as standalone executable
```bash
# First, bundle the Python backend
python build_backend.py

# Then build the Electron installer
npm run dist
```

---

## 📜 License

This project is licensed under the **ISC License**.

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/Parth110405">Parth</a>
</p>
