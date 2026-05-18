import { motion } from 'framer-motion';
import { UploadCloud, Settings, HardDrive, LayoutDashboard, Info, CheckCircle, XCircle, Trash2, Zap } from 'lucide-react';
import { useState, useEffect } from 'react';

export default function App() {
  const [activeTab, setActiveTab] = useState('home');
  const [state, setState] = useState<any>(null);
  const [modelsStatus, setModelsStatus] = useState<any>(null);
  const [downloadProgress, setDownloadProgress] = useState<any>({});
  const [isDetecting, setIsDetecting] = useState(false);
  const [detectSuccess, setDetectSuccess] = useState<string | null>(null);

  // Poll the python backend every 500ms
  useEffect(() => {
    const fetchState = async () => {
      try {
        const res = await fetch('http://127.0.0.1:8080/api/state');
        const data = await res.json();
        setState(data);
        
        // Also fetch models status if models tab is active
        if (activeTab === 'models' || activeTab === 'home') {
          const modRes = await fetch('http://127.0.0.1:8080/api/models_status');
          const modData = await modRes.json();
          setModelsStatus(modData.status);
          
          const progRes = await fetch('http://127.0.0.1:8080/api/download_status');
          const progData = await progRes.json();
          setDownloadProgress(progData.progress);
        }
      } catch (err) {
        // Silently fail if server isn't running yet
      }
    };
    
    fetchState();
    const interval = setInterval(fetchState, 1000);
    return () => clearInterval(interval);
  }, [activeTab]);

  const startProcessing = async () => {
    await fetch('http://127.0.0.1:8080/api/start', { method: 'POST' });
  };

  const navItems = [
    { id: 'home', icon: LayoutDashboard, label: 'Home' },
    { id: 'models', icon: HardDrive, label: 'AI Models' },
    { id: 'settings', icon: Settings, label: 'Settings' },
    { id: 'about', icon: Info, label: 'About' },
  ];

  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    const files = Array.from(e.dataTransfer.files).map(f => (f as any).path || f.name);
    // filter to video files
    const videos = files.filter(f => f.match(/\.(mp4|mkv|avi|mov|wmv)$/i));
    if (videos.length > 0) {
      await fetch('http://127.0.0.1:8080/api/add_videos', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ files: videos })
      });
    }
  };

  const handleDragOver = (e: React.DragEvent) => e.preventDefault();

  return (
    <motion.div 
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.4, ease: [0.25, 0.1, 0.25, 1] }}
      className="flex h-screen w-full flex-col overflow-hidden bg-bg text-text selection:bg-primary-dim selection:text-primary"
    >
      {/* Invisible Draggable Title Bar */}
      <div className="h-8 w-full shrink-0 flex items-center justify-center pointer-events-none" style={{ WebkitAppRegion: 'drag' } as any}>
        <span className="text-[11px] font-medium text-text-muted opacity-50 tracking-wide">Easy AI Sub</span>
      </div>
      
      <div className="flex flex-1 overflow-hidden">
        {/* Sidebar */}
        <aside className="w-64 flex-shrink-0 border-r border-border bg-surface flex flex-col">
          <div className="px-6 pb-2 pt-2">
            <h1 className="text-xl font-bold tracking-tight">Easy AI Sub</h1>
            <p className="text-xs text-text-muted mt-1">Professional Transcription</p>
          </div>
        
        <nav className="flex-1 px-3 py-4 space-y-1">
          {navItems.map((item) => {
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive 
                    ? 'bg-primary-dim text-primary' 
                    : 'text-text-secondary hover:bg-card-hover hover:text-text'
                }`}
              >
                <item.icon size={18} />
                {item.label}
              </button>
            );
          })}
        </nav>
        
        {/* System Stats from Python */}
        {state?.sys_info && (
          <div className="p-4 border-t border-border mt-auto">
            <h4 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-2">System</h4>
            <div className="text-xs text-text-secondary space-y-1">
              <div className="flex justify-between">
                <span>RAM</span>
                <span>{state.sys_info.ram_percent}%</span>
              </div>
              <div className="flex justify-between">
                <span>GPU</span>
                <span className={state.sys_info.has_gpu ? 'text-primary' : 'text-warning'}>
                  {state.sys_info.has_gpu ? 'CUDA Active' : 'CPU Mode'}
                </span>
              </div>
            </div>
          </div>
        )}
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-y-auto p-8 relative">
        {activeTab === 'home' && (
          <motion.div 
            key="home"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="max-w-4xl mx-auto space-y-8"
          >
            <header className="flex justify-between items-end">
              <div>
                <h2 className="text-3xl font-bold tracking-tight">Generate Subtitles</h2>
                <p className="text-text-muted mt-2">Drag and drop video files to begin processing locally on your hardware.</p>
              </div>
              <div className="flex gap-3 items-center">
                <div className="flex flex-col items-end mr-2">
                  <span className="text-[10px] uppercase font-bold text-text-muted tracking-wider mb-1">Active Model</span>
                  <select 
                    value={state?.model_var || 'large-v3'}
                    onChange={(e) => {
                      fetch('http://127.0.0.1:8080/api/set_model', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ model: e.target.value })
                      });
                    }}
                    className="bg-surface border border-border rounded-lg px-3 py-1.5 text-sm font-medium focus:outline-none focus:border-primary transition-colors cursor-pointer"
                  >
                    <option value="tiny">Tiny (1GB)</option>
                    <option value="base">Base (1GB)</option>
                    <option value="small">Small (2GB)</option>
                    <option value="medium">Medium (5GB)</option>
                    <option value="large-v1">Large V1 (10GB)</option>
                    <option value="large-v2">Large V2 (10GB)</option>
                    <option value="large-v3">Large V3 (10GB)</option>
                  </select>
                  <div className="h-4 mt-1 w-full flex justify-end items-start">
                    {modelsStatus && state?.model_var && !modelsStatus[state.model_var]?.downloaded && (
                      <span className="text-[10px] text-warning font-medium">Not Downloaded</span>
                    )}
                    {modelsStatus && state?.model_var && modelsStatus[state.model_var]?.downloaded && (
                      <span className="text-[10px] text-primary font-medium">Ready</span>
                    )}
                  </div>
                </div>
                
                <button 
                  onClick={startProcessing}
                  disabled={state?.is_processing || !state?.queue_items?.some((i:any) => i.status === 'queued') || (modelsStatus && state?.model_var && !modelsStatus[state.model_var]?.downloaded)}
                  className="bg-primary hover:bg-primary-hover text-surface px-6 h-10 rounded-lg font-bold text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed whitespace-nowrap flex-shrink-0"
                >
                  Process Queue
                </button>
              </div>
            </header>

            {/* Dropzone */}
            <motion.div 
              onClick={() => document.getElementById('file-upload')?.click()}
              onDrop={handleDrop}
              onDragOver={handleDragOver}
              whileHover={{ scale: 1.01, borderColor: 'var(--color-primary)' }}
              whileTap={{ scale: 0.99 }}
              className="w-full h-48 rounded-xl border-2 border-dashed border-border bg-card flex flex-col items-center justify-center cursor-pointer transition-colors hover:bg-card-hover"
            >
              <input 
                id="file-upload" 
                type="file" 
                multiple 
                accept=".mp4,.mkv,.avi,.mov,.wmv" 
                className="hidden" 
                onChange={(e) => {
                  if (e.target.files && e.target.files.length > 0) {
                    const files = Array.from(e.target.files).map(f => (f as any).path || f.name);
                    fetch('http://127.0.0.1:8080/api/add_videos', {
                      method: 'POST',
                      headers: { 'Content-Type': 'application/json' },
                      body: JSON.stringify({ files })
                    }).then(r => r.json()).then(data => {
                      if (data.added === 0) {
                        alert("Error: Video could not be added. Make sure it is a valid video file.");
                        console.error("Failed paths:", files);
                      }
                    });
                    e.target.value = '';
                  }
                }} 
              />
              <div className="p-4 rounded-full bg-surface mb-3 pointer-events-none">
                <UploadCloud size={32} className="text-primary" />
              </div>
              <h3 className="text-lg font-medium text-text-secondary pointer-events-none">Click or drag videos here</h3>
              <p className="text-sm text-text-muted mt-1 pointer-events-none">MP4 · MKV · AVI · MOV</p>
            </motion.div>

            {/* Active Queue List */}
            <div className="space-y-4 pt-4 border-t border-border-subtle">
              <h3 className="text-lg font-medium">Recent Activity</h3>
              
              {!state || state.queue_items?.length === 0 ? (
                <div className="text-center py-12 text-text-muted">
                  Your queue is empty. Drag a video above to start.
                </div>
              ) : (
                state.queue_items.map((item: any) => {
                  const isProc = item.status === 'processing';
                  const isDone = item.status === 'completed';
                  const isFail = item.status === 'failed';
                  
                  return (
                    <motion.div 
                      key={item.path}
                      layout
                      initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }}
                      className={`bg-card border rounded-xl p-4 flex items-center justify-between ${
                        isProc ? 'border-primary-dim' : isFail ? 'border-error-dim' : 'border-border-subtle'
                      }`}
                    >
                      <div className="flex items-center gap-4">
                        {isProc ? (
                          <div className="w-1 h-12 bg-primary rounded-full animate-pulse" />
                        ) : isDone ? (
                          <CheckCircle className="text-success" size={24} />
                        ) : isFail ? (
                          <XCircle className="text-error" size={24} />
                        ) : (
                          <div className="w-4 h-4 rounded-full border-2 border-border" />
                        )}
                        <div>
                          <div className="flex items-center gap-2">
                            <h4 className="font-semibold">{item.path.split(/[\\/]/).pop()}</h4>
                          </div>
                          <div className="flex items-center gap-2 mt-2">
                            <span className="px-2 py-0.5 rounded text-[10px] bg-surface text-text-muted">
                              {state.model_var}
                            </span>
                            <span className={`text-[11px] ${isFail ? 'text-error' : isProc ? 'text-primary' : 'text-text-muted'}`}>
                              {item.progress}
                            </span>
                          </div>
                        </div>
                      </div>
                      
                      {isProc && (
                        <div className="flex items-center gap-4">
                          <div className="flex flex-col items-end gap-1">
                            <div className="w-48 h-1.5 bg-surface rounded-full overflow-hidden">
                              <motion.div 
                                className="h-full bg-primary" 
                                initial={{ width: 0 }}
                                animate={{ width: `${item.percent}%` }}
                                transition={{ ease: "linear" }}
                              />
                            </div>
                            <div className="flex justify-between w-full text-[10px] text-text-muted">
                              <span>{item.percent}%</span>
                              <span>{item.remaining > 0 ? `~${Math.round(item.remaining)}s remaining` : ''}</span>
                            </div>
                          </div>
                        </div>
                      )}
                      
                      {isDone && (
                        <button className="bg-primary hover:bg-primary-hover text-surface px-4 py-1.5 rounded-md font-semibold text-xs">
                          Edit Subtitles
                        </button>
                      )}
                    </motion.div>
                  );
                })
              )}
            </div>
          </motion.div>
        )}
        
        {/* AI Models Tab */}
        {activeTab === 'models' && (
          <motion.div 
            key="models"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="max-w-4xl mx-auto space-y-8"
          >
            <header>
              <h2 className="text-3xl font-bold tracking-tight">AI Models</h2>
              <p className="text-text-muted mt-2">Select the Whisper model for transcription. Larger models are more accurate but require more VRAM and processing time.</p>
            </header>

            <div className="grid grid-cols-2 gap-4">
              {[
                { id: 'tiny', name: 'Tiny', desc: 'Blazing fast performance for quick, everyday transcriptions. Requires 1GB VRAM.' },
                { id: 'base', name: 'Base', desc: 'The perfect balance of speed and essential accuracy. Requires 1GB VRAM.' },
                { id: 'small', name: 'Small', desc: 'Remarkably precise for English audio. Built for everyday efficiency. Requires 2GB VRAM.' },
                { id: 'medium', name: 'Medium', desc: 'High-fidelity, multi-lingual transcription with uncompromising detail. Requires 5GB VRAM.' },
                { id: 'large-v1', name: 'Large V1', desc: 'Pro-level accuracy. The original architecture for demanding workflows. Requires 10GB VRAM.' },
                { id: 'large-v2', name: 'Large V2', desc: 'Enhanced pro-level accuracy. Refined for even fewer errors. Requires 10GB VRAM.' },
                { id: 'large-v3', name: 'Large V3', desc: 'State-of-the-art precision. Our most advanced model for flawless transcription. Requires 10GB VRAM.' },
              ].map((m) => {
                const isActive = state?.model_var === m.id;
                const status = modelsStatus?.[m.id];
                const isDownloaded = status?.downloaded;
                const sizeMB = status ? (status.size / (1024 * 1024)).toFixed(0) : 0;
                const activeProgress = downloadProgress?.[m.id];
                const isDownloading = activeProgress && activeProgress !== "Done" && !activeProgress.startsWith("Error");
                
                return (
                  <motion.div
                    key={m.id}
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    className={`relative p-5 rounded-xl border-2 cursor-pointer transition-colors ${
                      isActive ? 'border-primary bg-primary-dim' : 'border-border bg-card hover:border-border-subtle hover:bg-card-hover'
                    }`}
                  >
                    {/* Background click handler */}
                    <div 
                      className="absolute inset-0" 
                      onClick={() => {
                        fetch('http://127.0.0.1:8080/api/set_model', {
                          method: 'POST',
                          headers: { 'Content-Type': 'application/json' },
                          body: JSON.stringify({ model: m.id })
                        });
                      }}
                    />
                    
                    <div className="relative flex justify-between items-start pointer-events-none">
                      <div>
                        <h3 className={`text-lg font-bold ${isActive ? 'text-primary' : 'text-text'}`}>{m.name}</h3>
                        {isDownloaded && (
                          <span className="inline-block mt-1 px-2 py-0.5 rounded text-[10px] bg-primary/20 text-primary border border-primary/30">
                            Downloaded ({sizeMB} MB)
                          </span>
                        )}
                        {!isDownloaded && activeProgress && activeProgress === "Done" && (
                          <span className="inline-block mt-1 px-2 py-0.5 rounded text-[10px] bg-primary/20 text-primary border border-primary/30">
                            Download Complete
                          </span>
                        )}
                        {isDownloading && (() => {
                          const pctMatch = activeProgress.match(/(\d+)%/);
                          const pct = pctMatch ? parseInt(pctMatch[1]) : 0;
                          const etaMatch = activeProgress.match(/\[(.*?)\]/);
                          const etaText = etaMatch ? etaMatch[1] : '';
                          
                          return (
                            <div className="mt-2 w-56 max-w-full">
                              <div className="flex justify-between items-end mb-1">
                                <span className="text-[10px] text-text-muted">Downloading...</span>
                                <span className="text-[10px] font-medium text-primary">{pct}%</span>
                              </div>
                              <div className="h-1.5 w-full bg-surface rounded-full overflow-hidden mb-1">
                                <motion.div 
                                  className="h-full bg-primary" 
                                  initial={{ width: 0 }}
                                  animate={{ width: `${pct}%` }}
                                  transition={{ ease: "linear" }}
                                />
                              </div>
                              {etaText && (
                                <div className="text-[9px] text-text-muted text-right tracking-wider">
                                  {etaText}
                                </div>
                              )}
                            </div>
                          );
                        })()}
                        {activeProgress === "Cancelled" && (
                          <span className="inline-block mt-1 px-2 py-0.5 rounded text-[10px] bg-error/20 text-error border border-error/30">
                            Cancelled
                          </span>
                        )}
                      </div>
                      
                      <div className="flex flex-col items-end gap-2 pointer-events-auto z-10">
                        {isActive && <CheckCircle size={20} className="text-primary pointer-events-none" />}
                        {isDownloaded && (
                          <button 
                            onClick={(e) => {
                              e.stopPropagation();
                              if (confirm(`Are you sure you want to delete the ${m.name} model from disk?`)) {
                                fetch('http://127.0.0.1:8080/api/delete_model', {
                                  method: 'POST',
                                  headers: { 'Content-Type': 'application/json' },
                                  body: JSON.stringify({ model: m.id })
                                });
                                setModelsStatus((prev: any) => ({ ...prev, [m.id]: { downloaded: false, size: 0 } }));
                              }
                            }}
                            className="p-1.5 rounded-md text-text-muted hover:text-error hover:bg-error-dim transition-colors"
                            title="Delete model from disk"
                          >
                            <Trash2 size={16} />
                          </button>
                        )}
                        {!isDownloaded && !isDownloading && (
                          <button 
                            onClick={(e) => {
                              e.stopPropagation();
                              fetch('http://127.0.0.1:8080/api/download_model', {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ model: m.id })
                              });
                            }}
                            className="text-[11px] font-bold uppercase tracking-wider text-primary border border-primary/50 hover:bg-primary hover:text-bg px-3 py-1 rounded transition-colors"
                          >
                            Download
                          </button>
                        )}
                        {isDownloading && (
                          <button 
                            onClick={(e) => {
                              e.stopPropagation();
                              fetch('http://127.0.0.1:8080/api/cancel_download', {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ model: m.id })
                              });
                            }}
                            className="p-1.5 rounded-md text-text-muted hover:text-error hover:bg-error-dim transition-colors mt-2"
                            title="Cancel Download"
                          >
                            <XCircle size={16} />
                          </button>
                        )}
                      </div>
                    </div>
                    <p className="text-sm text-text-muted mt-2 relative pointer-events-none">{m.desc}</p>
                  </motion.div>
                );
              })}
            </div>
          </motion.div>
        )}

        {/* Settings Tab */}
        {activeTab === 'settings' && (
          <motion.div 
            key="settings"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="max-w-3xl mx-auto space-y-8 pb-12"
          >
            <header className="flex justify-between items-end">
              <div>
                <h2 className="text-3xl font-bold tracking-tight">Settings</h2>
                <p className="text-text-muted mt-2">Configure output directories and performance modes.</p>
              </div>
              <button 
                onClick={() => {
                   setIsDetecting(true);
                   setDetectSuccess(null);
                   fetch('http://127.0.0.1:8080/api/recommend_settings', { method: 'POST' })
                     .then(res => res.json())
                     .then(data => {
                        // Artificial delay to make the scan feel "deep" and professional
                        setTimeout(() => {
                          setIsDetecting(false);
                          if(data.success) {
                             setDetectSuccess(`Optimized: ${data.model.toUpperCase()} on ${data.perf}`);
                             setTimeout(() => setDetectSuccess(null), 3000);
                          }
                        }, 1200);
                     })
                     .catch(() => {
                        setIsDetecting(false);
                        alert("Error connecting to the local backend. Please make sure the app is fully running.");
                     });
                }}
                disabled={isDetecting || detectSuccess !== null}
                className={`px-4 py-2 rounded-lg font-bold text-sm transition-all flex items-center gap-2 border shadow-sm duration-300 ${
                   detectSuccess 
                     ? 'bg-primary/10 border-primary/30 text-primary shadow-[0_0_15px_rgba(34,197,94,0.15)]'
                     : isDetecting
                     ? 'bg-surface border-border text-text-muted cursor-wait'
                     : 'bg-primary/10 hover:bg-primary/20 text-primary border-primary/30 shadow-[0_0_15px_rgba(34,197,94,0.15)]'
                }`}
              >
                {detectSuccess ? (
                  <motion.div initial={{ scale: 0.5, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className="flex items-center gap-2">
                    <CheckCircle size={16} className="text-primary" />
                    {detectSuccess}
                  </motion.div>
                ) : isDetecting ? (
                  <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex items-center gap-2">
                    <div className="w-4 h-4 border-2 border-text-muted border-t-transparent rounded-full animate-spin" />
                    Analyzing Neural Engine...
                  </motion.div>
                ) : (
                  <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex items-center gap-2">
                    <Zap size={16} className="fill-primary text-primary" />
                    Auto-Detect Best Settings
                  </motion.div>
                )}
              </button>
            </header>

            <div className="space-y-6">
              {/* Output Folder */}
              <div className="p-6 rounded-xl border border-border bg-card space-y-4">
                <div>
                  <h3 className="text-lg font-medium">Output Directory</h3>
                  <p className="text-sm text-text-muted">Where your generated subtitles will be saved.</p>
                </div>
                <div className="flex gap-3">
                  <input 
                    type="text" 
                    readOnly 
                    value={state?.output_folder || 'Same as source video'} 
                    className="flex-1 bg-surface border border-border rounded-lg px-4 py-2 text-sm text-text-secondary focus:outline-none"
                  />
                  <button 
                    onClick={() => document.getElementById('dir-upload')?.click()}
                    className="bg-surface hover:bg-border border border-border text-text px-4 py-2 rounded-lg font-medium text-sm transition-colors"
                  >
                    Browse
                  </button>
                  <input 
                    id="dir-upload"
                    type="file" 
                    {...{ webkitdirectory: "" }}
                    className="hidden" 
                    onChange={(e) => {
                      if (e.target.files && e.target.files.length > 0) {
                        const path = (e.target.files[0] as any).path;
                        if (path) {
                           // Extract directory from the file path
                           const dir = path.substring(0, path.lastIndexOf('\\'));
                           fetch('http://127.0.0.1:8080/api/set_output', {
                             method: 'POST',
                             headers: { 'Content-Type': 'application/json' },
                             body: JSON.stringify({ folder: dir })
                           });
                        }
                      }
                    }} 
                  />
                </div>
              </div>

              {/* Performance Mode */}
              <div className="p-6 rounded-xl border border-border bg-card space-y-4">
                <div>
                  <h3 className="text-lg font-medium">Performance Profile</h3>
                  <p className="text-sm text-text-muted">Adjust how the AI utilizes your system resources.</p>
                </div>
                <div className="flex bg-surface p-1 rounded-lg">
                  {['Fast', 'Balanced', 'High Quality'].map((mode) => {
                    const isActive = state?.perf_var === mode;
                    return (
                      <button
                        key={mode}
                        onClick={() => {
                          fetch('http://127.0.0.1:8080/api/set_perf', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ perf: mode })
                          });
                        }}
                        className={`flex-1 py-2 text-sm font-medium rounded-md transition-all ${
                          isActive ? 'bg-primary text-surface shadow-md' : 'text-text-muted hover:text-text'
                        }`}
                      >
                        {mode}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Compute Device */}
              <div className="p-6 rounded-xl border border-border bg-card space-y-4">
                <div>
                  <h3 className="text-lg font-medium">Compute Device</h3>
                  <p className="text-sm text-text-muted">Force the AI to run on a specific hardware processor.</p>
                </div>
                <div className="flex bg-surface p-1 rounded-lg">
                  {['Auto Detect', 'CPU', 'CUDA GPU'].map((device) => {
                    const isActive = state?.device_var === device;
                    return (
                      <button
                        key={device}
                        onClick={() => {
                          fetch('http://127.0.0.1:8080/api/set_device', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ device: device })
                          });
                        }}
                        className={`flex-1 py-2 text-sm font-medium rounded-md transition-all ${
                          isActive ? 'bg-primary text-surface shadow-md' : 'text-text-muted hover:text-text'
                        }`}
                      >
                        {device}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          </motion.div>
        )}

        {/* About Tab */}
        {activeTab === 'about' && (
          <motion.div 
            key="about"
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="flex flex-col items-center justify-center h-full text-center max-w-lg mx-auto space-y-6"
          >
            <div className="w-24 h-24 bg-primary-dim rounded-3xl flex items-center justify-center border-2 border-primary/20">
              <UploadCloud size={48} className="text-primary" />
            </div>
            <div>
              <h2 className="text-3xl font-bold tracking-tight">Easy AI Sub</h2>
              <p className="text-text-muted mt-2">Version 0.0.0-beta</p>
            </div>
            <p className="text-text-secondary leading-relaxed">
              A premium, hardware-accelerated transcription tool built for professionals. 
              Powered by local AI models to ensure 100% privacy and maximum performance.
            </p>
            <div className="pt-4 flex gap-4">
              <button className="px-6 py-2 bg-surface border border-border rounded-lg text-sm font-medium hover:bg-card transition-colors">
                GitHub Repository
              </button>
              <button className="px-6 py-2 bg-surface border border-border rounded-lg text-sm font-medium hover:bg-card transition-colors">
                Report Issue
              </button>
            </div>
          </motion.div>
        )}
      </main>
      </div>
    </motion.div>
  );
}
