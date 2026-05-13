import React, { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import { Upload, FileText, ShieldCheck, Database, Cloud, Download, Type, Scissors, X, Check, Copy, ClipboardCheck, User, Building, MapPin, Fingerprint, HelpCircle, Save, FileLock, RefreshCcw, CloudLightning } from 'lucide-react';

// SMART-ROUTING: Auto-detect if we are in local development or production cloud (Caddy)
const API_BASE_URL = window.location.origin.includes('localhost:3000') ? "http://localhost:8001/api" : "/api";

const Dashboard = () => {
  const [activeMode, setActiveMode] = useState('file'); // 'file', 'text'
  const [fileId, setFileId] = useState(null);
  const [file, setFile] = useState(null);
  const [directText, setDirectText] = useState("");
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [piiMap, setPiiMap] = useState([]);
  const [extractedText, setExtractedText] = useState("");
  const [coords, setCoords] = useState([]);
  const [useS3, setUseS3] = useState(false);
  const [downloadUrl, setDownloadUrl] = useState(null);
  const [isDocResult, setIsDocResult] = useState(false);
  const [activeFileName, setActiveFileName] = useState("");
  const [finalRedactedText, setFinalRedactedText] = useState("");
  const [isFinalizing, setIsFinalizing] = useState(false);
  const [copied, setCopied] = useState(false);
  const [pickerState, setPickerState] = useState(null); 
  const [cloudQueue, setCloudQueue] = useState([]);

  // RESET SESSION
  const resetSession = (newMode) => {
    setActiveMode(newMode);
    setFile(null);
    setFileId(null);
    setDirectText("");
    setIsAnalyzing(false);
    setPiiMap([]);
    setExtractedText("");
    setCoords([]);
    setDownloadUrl(null);
    setIsDocResult(false);
    setActiveFileName("");
    setFinalRedactedText("");
    setIsFinalizing(false);
    setPickerState(null);
    setCopied(false);
  };


  // ANALYZE (Manual)
  const performAnalysis = async (inputData, isText = false) => {
    setIsAnalyzing(true);
    setDownloadUrl(null);
    setFinalRedactedText("");
    setFileId(null);
    setPiiMap([]);
    
    const formData = new FormData();
    if (isText) {
        formData.append("file", new Blob([inputData], { type: 'text/plain' }), "direct_input.txt");
        setExtractedText(inputData);
        setActiveFileName("direct_redacted.txt");
    } else {
        formData.append("file", inputData);
        setFile(inputData);
        setActiveFileName(inputData.name);
    }

    try {
      const response = await axios.post(`${API_BASE_URL}/analyze`, formData);
      if (!isText) setExtractedText(response.data.text);
      setFileId(response.data.file_id);
      setCoords(response.data.coords || []);
      setPiiMap(response.data.pii_map || []);
    } catch (error) { console.error("Analysis Failed", error); }
    finally { setIsAnalyzing(false); }
  };

  const handleManualRedact = (word, entityType, customAliasInput = null, start = null, end = null) => {
    if (!word) return;
    const newPii = { id: `manual-${Date.now()}`, entity_type: entityType, text: word.trim(), active: true, custom_alias: customAliasInput, start: start, end: end };
    setPiiMap(prev => [...prev, newPii]);
    setPickerState(null);
    if (window.getSelection) window.getSelection().removeAllRanges();
  };

  const handleTextSelection = (e) => {
    if (e.target.closest('.alias-forge-popup')) return;
    const selection = window.getSelection();
    const selectedText = selection.toString().trim();
    if (selectedText) {
      const rect = selection.getRangeAt(0).getBoundingClientRect();
      const startIdx = extractedText.indexOf(selectedText); 
      setPickerState({ x: rect.left, y: rect.top, word: selectedText, customAlias: "", start: startIdx !== -1 ? startIdx : null, end: startIdx !== -1 ? startIdx + selectedText.length : null });
    }
  };

  const copyToClipboard = () => {
    if (!finalRedactedText) return;
    navigator.clipboard.writeText(finalRedactedText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleFinalize = async () => {
    if (!extractedText) return;
    setIsFinalizing(true);
    try {
      const response = await axios.post(`${API_BASE_URL}/redact`, {
        file_id: fileId,
        filename: activeFileName || "direct_redacted.txt",
        text: extractedText,
        pii_map: piiMap,
        coords: coords,
        save_to_s3: false
      });
      // Handle potential backend direct download prefix
      const url = response.data.download_url.startsWith('/') ? response.data.download_url : `/${response.data.download_url}`;
      setDownloadUrl(`${API_BASE_URL.replace('/api','')}${url}`);
      setIsDocResult(response.data.is_document);
      setFinalRedactedText(response.data.redacted_text);
      if (response.data.cloud_synced) {
         console.log("Sovereign Sync: File secured in S3 vault. 🎇🛡️⚓");
      }
    } catch (error) { console.error("Finalization Failed", error); }
    finally { setIsFinalizing(false); }
  };

  const togglePii = (id) => {
    setPiiMap(prev => prev.map(p => p.id === id ? { ...p, active: !p.active } : p));
  };


  const renderInteractivePane = () => {
    if (!extractedText) return <div style={{opacity:0.5, textAlign:'center', paddingTop:'5rem'}}><RefreshCcw className="spinning-loader"/></div>;
    
    // ONE-PASS SECURE RENDER: Prevents the "Redaction Loop" browser crash
    let segments = [{ text: extractedText, isPii: false }];
    
    const activePii = [...piiMap].filter(p => p.text && p.text.length > 0);
    activePii.sort((a,b) => b.text.length - a.text.length);

    activePii.forEach(pii => {
        let newSegments = [];
        segments.forEach(seg => {
            if (seg.isPii) {
                newSegments.push(seg);
            } else {
                const parts = seg.text.split(new RegExp(`(${pii.text.replace(/[-\/\\^$*+?.()|[\]{}]/g, '\\$&')})`, 'gi'));
                parts.forEach(part => {
                    if (part.toLowerCase() === pii.text.toLowerCase()) {
                        newSegments.push({ text: part, isPii: true, piiId: pii.id, active: pii.active });
                    } else if (part) {
                        newSegments.push({ text: part, isPii: false });
                    }
                });
            }
        });
        segments = newSegments;
    });

    return (
        <div 
          onMouseUp={handleTextSelection}
          style={{ background: '#05050a', padding: '1.5rem', borderRadius: '12px', lineHeight: '2.5', whiteSpace: 'pre-wrap', height: '100%', overflowY: 'auto', border: '1px solid var(--border)', fontFamily: 'monospace' }} 
        >
            {segments.map((seg, i) => (
                seg.isPii ? (
                    <span 
                        key={i}
                        onClick={() => togglePii(seg.piiId)}
                        className={`pii-tag ${seg.active ? 'pii-active' : 'pii-inactive'}`}
                        style={{
                            background: seg.active ? 'rgba(124, 58, 237, 0.3)' : 'rgba(255,255,255,0.05)',
                            border: `1px solid ${seg.active ? 'var(--primary)' : 'var(--border)'}`,
                            color: seg.active ? 'white' : 'var(--text-muted)',
                            padding: '2px 6px', borderRadius: '4px', fontWeight: 'bold', cursor: 'pointer',
                            textDecoration: seg.active ? 'none' : 'line-through',
                            margin: '0 2px'
                        }}
                    >
                        {seg.text}
                    </span>
                ) : <span key={i}>{seg.text}</span>
            ))}
        </div>
    );
  };

  const renderPreviewPane = () => {
    if (!extractedText) return <div style={{ color: 'var(--text-muted)', textAlign: 'center', padding: '4rem' }}>Result feed...</div>;
    if (finalRedactedText) {
        return <div style={{ background: '#05050a', padding: '1.5rem', borderRadius: '12px', lineHeight: '2.5', whiteSpace: 'pre-wrap', height: '100%', overflowY: 'auto', border: '1px solid #10b981', fontFamily: 'monospace', color: '#10b981' }}>{finalRedactedText}</div>;
    }

    let segments = [{ text: extractedText, isPii: false }];
    const activePii = [...piiMap].filter(p => p.active && p.text);
    activePii.sort((a,b) => b.text.length - a.text.length);

    activePii.forEach(pii => {
        let newSegments = [];
        segments.forEach(seg => {
            if (seg.isPii) {
                newSegments.push(seg);
            } else {
                const parts = seg.text.split(new RegExp(`(${pii.text.replace(/[-\/\\^$*+?.()|[\]{}]/g, '\\$&')})`, 'gi'));
                parts.forEach(part => {
                    if (part.toLowerCase() === pii.text.toLowerCase()) {
                        const replacement = `[${pii.custom_alias || pii.entity_type}]`;
                        newSegments.push({ text: replacement, isPii: true });
                    } else if (part) {
                        newSegments.push({ text: part, isPii: false });
                    }
                });
            }
        });
        segments = newSegments;
    });

    return (
        <div style={{ background: '#05050a', padding: '1.5rem', borderRadius: '12px', lineHeight: '2.5', whiteSpace: 'pre-wrap', height: '100%', overflowY: 'auto', border: '1px solid var(--border)', fontFamily: 'monospace' }}>
            {segments.map((seg, i) => (
                seg.isPii ? (
                    <span key={i} style={{ background: 'black', color: 'white', padding: '0 6px', margin: '0 2px', borderRadius: '4px', border: '1px solid #333' }}>
                        {seg.text}
                    </span>
                ) : <span key={i}>{seg.text}</span>
            ))}
        </div>
    );
  };

  return (
    <div className="vault-dashboard" style={{ height: 'calc(100vh - 100px)', display: 'flex', flexDirection: 'column' }}>
      {pickerState && (
        <div className="alias-forge-popup" style={{ position: 'fixed', top: pickerState.y - 160, left: pickerState.x, zIndex: 1000, background: '#05050a', border: '2px solid var(--primary)', padding: '1.5rem', borderRadius: '16px', display: 'flex', flexDirection: 'column', gap: '16px', boxShadow: '0 0 80px rgba(0,0,0,0.95)', minWidth: '320px' }}>
            <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center' }}>
                <span style={{ fontSize: '0.8rem', fontWeight: 'bold', color: 'var(--primary)', letterSpacing: '2px' }}>PRO-GATE v4.24</span>
                <X size={18} style={{ cursor:'pointer', color: 'var(--text-muted)' }} onClick={() => setPickerState(null)}/>
            </div>
            <p style={{ fontSize: '0.9rem', color: 'white', margin: 0 }}>Target: <b>"{pickerState.word.substring(0, 40)}"</b></p>
            <div style={{ display:'flex', gap: '8px', flexWrap: 'wrap' }}>
                <button className="picker-btn" onClick={() => handleManualRedact(pickerState.word, 'PERSON', null, pickerState.start, pickerState.end)}>Person</button>
                <button className="picker-btn" onClick={() => handleManualRedact(pickerState.word, 'ORGANIZATION', null, pickerState.start, pickerState.end)}>Org</button>
                <button className="picker-btn" onClick={() => handleManualRedact(pickerState.word, 'ID', null, pickerState.start, pickerState.end)}>ID</button>
            </div>
            <div style={{ display: 'flex', gap: '8px', borderTop: '1px solid var(--border)', paddingTop: '12px' }}>
                <input type="text" placeholder="Alias Name..." value={pickerState.customAlias} autoFocus onChange={(e) => setPickerState({...pickerState, customAlias: e.target.value})} style={{ background: 'rgba(255,255,255,0.08)', border: '1px solid var(--border)', borderRadius: '8px', padding: '10px 14px', color: 'white', fontSize: '0.95rem', flex: 1 }} />
                <button className="btn-primary" style={{ padding: '10px 16px' }} onClick={() => handleManualRedact(pickerState.word, 'MANUAL', pickerState.customAlias, pickerState.start, pickerState.end)}><Save size={20}/></button>
            </div>
        </div>
      )}

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', flexShrink: 0 }}>
        <div><h2 style={{margin:0}}>PrivaTrace Core v4.25</h2><p style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>Local Sovereign Mode Active | {window.location.hostname}</p></div>
        <div className="tab-switcher" style={{ display: 'flex', gap: '4px', background: 'var(--glass)', padding: '4px', borderRadius: '8px' }}>
            <button className={`btn-subtle ${activeMode === 'file' ? 'active' : ''}`} onClick={() => resetSession('file')}>Local Vault</button>
            <button className={`btn-subtle ${activeMode === 'text' ? 'active' : ''}`} onClick={() => resetSession('text')}>Text Protocol</button>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 340px', gap: '1.5rem', flex: 1, overflow: 'hidden' }}>
        <section style={{ display: 'flex', flexDirection: 'column', gap: '1rem', overflow: 'hidden' }}>
          {(!extractedText && !isAnalyzing) ? (
            <div className="glass-card" style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', border: '2px dashed var(--primary)' }}>
                {activeMode === 'file' ? (
                    <>
                        <Upload size={54} color="var(--primary)" style={{ marginBottom: '1.5rem' }} />
                        <input type="file" id="fileInput" style={{ display: 'none' }} onChange={(e) => performAnalysis(e.target.files[0])} />
                        <button className="btn-primary" onClick={() => document.getElementById('fileInput').click()}>Injest Document</button>
                    </>
                ) : (
                    <div style={{ width: '100%', maxWidth: '560px', textAlign: 'center' }}>
                        <textarea value={directText} onChange={(e) => setDirectText(e.target.value)} placeholder="Paste sensitive data..." style={{ width: '100%', height: '180px', background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border)', borderRadius: '16px', padding: '1.5rem', color: 'white', marginBottom: '1rem', fontSize: '1.1rem' }} />
                        <button className="btn-primary" onClick={() => performAnalysis(directText, true)} disabled={!directText.trim()}>Secure Analyze</button>
                    </div>
                )}
            </div>
          ) : isAnalyzing ? (
            <div className="glass-card" style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <RefreshCcw size={44} className="spinning-loader" style={{ color: 'var(--primary)' }}/>
                <span style={{ marginLeft: '1rem', fontSize: '1.2rem', fontWeight: 'bold' }}>Proxying Request...</span>
            </div>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.2rem', flex: 1, overflow: 'hidden' }}>
                <div style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden' }}><label style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '0.6rem' }}>Interactive Workspace</label>{renderInteractivePane()}</div>
                <div style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden' }}><label style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '0.6rem' }}>Encrypted Preview</label>{renderPreviewPane()}</div>
            </div>
          )}
        </section>

        <aside style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', overflowY: 'auto' }}>
            <div className="glass-card" style={{ padding: '1.5rem' }}>
                <h4 style={{ margin: '0 0 1rem 0' }}>Security Finalization</h4>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                    <button className="btn-primary" style={{ width: '100%', fontSize: '1rem' }} onClick={handleFinalize} disabled={!extractedText || isFinalizing}>
                        {isFinalizing ? 'Locking Keys...' : 'Finalize Redaction'}
                    </button>
                    {finalRedactedText && (
                        <>
                            <button className="btn-secondary" style={{ width: '100%', background: copied ? '#10b981' : 'var(--primary)', color: 'white', border: 'none' }} onClick={copyToClipboard}>
                                {copied ? 'Copied' : 'Copy'}
                            </button>
                            {downloadUrl && (
                                <a href={downloadUrl} download className="btn-secondary" style={{ width: '100%', background: '#10b981', color: 'black', textAlign: 'center', textDecoration: 'none', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.5rem', fontWeight: 'bold' }}>
                                    <Download size={18} /> DOWNLOAD RESULT
                                </a>
                            )}
                        </>
                    )}
                </div>
            </div>
            <div className="glass-card" style={{ padding: '1.5rem' }}>
                <h4 style={{ margin: '0 0 1rem 0' }}>Identity Inventory</h4>
                <div style={{ fontSize: '0.85rem' }}>
                    {piiMap.filter(p => p.active).length === 0 ? (<p style={{ color: 'var(--text-muted)' }}>No identities mapped.</p>) : (
                        piiMap.filter(p => p.active).map(item => (<div key={item.id} style={{ display: 'flex', justifyContent: 'space-between', padding: '0.7rem 0', borderBottom: '1px solid var(--border)' }}><span style={{ color: 'white' }}>{item.text}</span><span style={{ fontWeight: 'bold', color: 'var(--primary)' }}>{item.custom_alias || item.entity_type}</span></div>))
                    )}
                </div>
            </div>
        </aside>
      </div>
      <style>{`
        .picker-btn { background: rgba(255,255,255,0.06); border: 1px solid var(--border); color: white; padding: 10px 16px; border-radius: 10px; font-size: 0.85rem; cursor: pointer; transition: all 0.2s; font-weight: 500; }
        .picker-btn:hover { background: var(--primary); border-color: var(--primary); transform: translateY(-1px); box-shadow: 0 4px 20px rgba(124, 58, 237, 0.4); }
        .spinning-loader { animation: spin 4s linear infinite; }
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
      `}</style>
    </div>
  );
};

export default Dashboard;
