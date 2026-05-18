import { app, BrowserWindow } from 'electron';
import path from 'path';
import { fileURLToPath } from 'url';
import { spawn } from 'child_process';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

let mainWindow;
let pythonProcess;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1080,
    height: 680,
    minWidth: 860,
    minHeight: 540,
    titleBarStyle: 'hidden',
    titleBarOverlay: {
      color: '#0A0A0A',
      symbolColor: '#FFFFFF',
      height: 32
    },
    autoHideMenuBar: true,
    backgroundColor: '#0A0A0A',
    show: false,
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
    },
  });
  
  mainWindow.setMenuBarVisibility(false);
  
  // Smoothly show the window when React is done rendering
  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
  });

  // Check if we are running in production or development
  const isDev = !app.isPackaged;

  if (isDev) {
    // In dev, wait for vite server
    mainWindow.loadURL('http://localhost:5173');
    mainWindow.webContents.openDevTools();
  } else {
    mainWindow.loadFile(path.join(__dirname, 'dist', 'index.html'));
  }

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

function startPythonBackend() {
  const isDev = !app.isPackaged;
  
  if (isDev) {
    // Run the local server.py in dev mode using the virtual environment
    const serverPath = path.join(__dirname, '..', 'server.py');
    const pythonExe = path.join(__dirname, '..', 'venv', 'Scripts', 'python.exe');
    pythonProcess = spawn(pythonExe, [serverPath], { stdio: 'inherit' });
  } else {
    // In production, we'll run the original python files using the bundled venv
    // This bypasses Windows Smart App Control blocking PyInstaller .exe files
    const backendDir = path.join(process.resourcesPath, 'backend');
    const serverPath = path.join(backendDir, 'server.py');
    const pythonExe = path.join(backendDir, 'venv', 'Scripts', 'python.exe');
    
    try {
      pythonProcess = spawn(pythonExe, [serverPath], { 
        stdio: 'pipe',
        cwd: backendDir,
        windowsHide: true
      });
      
      pythonProcess.stdout.on('data', (data) => {
        console.log(`Python: ${data}`);
      });
      
      pythonProcess.stderr.on('data', (data) => {
        console.error(`Python Error: ${data}`);
      });
      
      pythonProcess.on('error', (err) => {
        console.error("Failed to start python backend:", err);
      });
    } catch (err) {
      console.error("Spawn exception:", err);
    }
  }
}

app.whenReady().then(() => {
  startPythonBackend();
  createWindow();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (pythonProcess) {
    pythonProcess.kill();
  }
  if (process.platform !== 'darwin') app.quit();
});
