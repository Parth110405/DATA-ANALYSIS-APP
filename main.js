const { app, BrowserWindow } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const http = require('http');
const fs = require('fs');
const util = require('util');

// --- Logging Setup ---
const logPath = path.join(__dirname, 'debug.log');
// Clear previous log
fs.writeFileSync(logPath, `--- Log Started at ${new Date().toISOString()} ---\n`);

function logToFile(type, message) {
    const timestamp = new Date().toISOString();
    const line = `[${timestamp}] [${type}] ${message}\n`;
    try {
        fs.appendFileSync(logPath, line);
    } catch (e) {
        // Fallback to stdout if file write fails
        process.stdout.write(`[LOG_FAIL] ${message}\n`);
    }
}

// Override console methods to log to file
const originalLog = console.log;
const originalError = console.error;

console.log = (...args) => {
    const msg = util.format(...args);
    logToFile('INFO', msg);
    originalLog(msg);
};

console.error = (...args) => {
    const msg = util.format(...args);
    logToFile('ERROR', msg);
    originalError(msg);
};
// ---------------------

let mainWindow;
let flaskProcess;

function createWindow() {
    console.log('Creating main window...');
    mainWindow = new BrowserWindow({
        width: 1400,
        height: 900,
        backgroundColor: '#0f172a',
        webPreferences: {
            nodeIntegration: false,
            contextIsolation: true,
            preload: path.join(__dirname, 'preload.js')
        },
        autoHideMenuBar: true
    });

    const targetUrl = 'http://127.0.0.1:5000';
    console.log(`Loading URL: ${targetUrl}`);
    mainWindow.loadURL(targetUrl);
    
    // Grant permissions for microphone
    mainWindow.webContents.session.setPermissionCheckHandler((webContents, permission, requestingOrigin, details) => {
        if (permission === 'media') {
            return true;
        }
        return false;
    });
    mainWindow.webContents.session.setPermissionRequestHandler((webContents, permission, callback) => {
        if (permission === 'media') {
            callback(true);
        } else {
            callback(false);
        }
    });
    
    mainWindow.webContents.openDevTools();

    // --- Renderer Logging ---
    mainWindow.webContents.on('did-start-loading', () => console.log('Renderer: Started loading...'));
    mainWindow.webContents.on('did-finish-load', () => console.log('Renderer: Finished loading successfully.'));
    mainWindow.webContents.on('did-fail-load', (e, code, desc) => console.error(`Renderer: Failed to load. Code: ${code}, Description: ${desc}`));
    mainWindow.webContents.on('console-message', (e, level, msg, line, source) => {
        logToFile('RENDERER', `${msg} (${source}:${line})`);
    });
    mainWindow.webContents.on('crashed', () => console.error('Renderer: Process crashed!'));
    // ------------------------

    mainWindow.on('closed', () => {
        console.log('Main window closed.');
        mainWindow = null;
    });
}

function startFlask() {
    let executable;
    let args = [];
    let cwd;

    if (app.isPackaged) {
        // Production: Executable is in resources/backend_dist/
        executable = path.join(process.resourcesPath, 'backend_dist', 'data_analyst_backend.exe');
        cwd = path.join(process.resourcesPath, 'backend_dist');
        console.log(`[Production] Starting Flask from: ${executable}`);
    } else {
        // Development: Use local Python
        executable = path.join(__dirname, 'freshair', 'Scripts', 'python.exe');
        args = ['app.py'];
        cwd = __dirname;
        console.log(`[Development] Starting Flask using: ${executable}`);
    }

    if (!fs.existsSync(executable)) {
        console.error(`Backend executable not found at: ${executable}`);
        return;
    }

    flaskProcess = spawn(executable, args, { cwd: cwd });

    console.log(`Flask process spawned with PID: ${flaskProcess.pid}`);

    flaskProcess.stdout.on('data', (data) => {
        const str = data.toString().trim();
        if (str) logToFile('FLASK_STDOUT', str);
    });

    flaskProcess.stderr.on('data', (data) => {
        const str = data.toString().trim();
        if (str) logToFile('FLASK_STDERR', str);
    });

    flaskProcess.on('error', (err) => {
        console.error(`Flask process failed to start: ${err.message}`);
    });

    flaskProcess.on('close', (code) => {
        console.log(`Flask process exited with code ${code}`);
    });
}

function waitForServer(retries = 40) { // Increased retries to 20 seconds
    const url = 'http://127.0.0.1:5000/health';
    console.log(`Checking Server Health: ${url} (Retries left: ${retries})`);
    
    http.get(url, (res) => {
        console.log(`Server responded with status: ${res.statusCode}`);
        if (res.statusCode === 200) {
            console.log('Flask server is ready and healthy!');
            createWindow();
        } else {
            if (retries > 0) setTimeout(() => waitForServer(retries - 1), 500);
            else {
                console.error('Server responded but was not 200 OK. Quitting.');
                app.quit();
            }
        }
    }).on('error', (err) => {
        // Don't log full error object for connection refused to keep log clean
        if (err.code === 'ECONNREFUSED') {
             console.log('Server not ready yet (ECONNREFUSED)...');
        } else {
             console.error(`Server check error: ${err.message}`);
        }

        if (retries > 0) {
            setTimeout(() => waitForServer(retries - 1), 500);
        } else {
            console.error('Server timed out. It failed to start. Quitting.');
            app.quit();
        }
    });
}

app.on('ready', () => {
    console.log('Electron App Ready event fired.');
    startFlask();
    waitForServer();
});

app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') {
        console.log('All windows closed. Quitting app.');
        app.quit();
    }
});

app.on('will-quit', () => {
    console.log('App will quit. Cleaning up...');
    if (flaskProcess) {
        console.log('Killing Flask process...');
        flaskProcess.kill();
    }
});