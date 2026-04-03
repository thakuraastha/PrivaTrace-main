import React, { useState } from 'react';
import { Save, Server, Globe, Key, Cloud, Info } from 'lucide-react';

const ConfigPanel = () => {
  const [activeTab, setActiveTab] = useState('cloud');

  return (
    <div className="glass-card" style={{ display: 'grid', gridTemplateColumns: '250px 1fr', minHeight: '500px', overflow: 'hidden' }}>
      {/* Settings Navigation */}
      <nav style={{ background: 'rgba(0,0,0,0.1)', borderRight: '1px solid var(--border)', padding: '1.5rem 0' }}>
        <div 
          onClick={() => setActiveTab('cloud')}
          className={`nav-item ${activeTab === 'cloud' ? 'active' : ''}`}
          style={{ cursor: 'pointer', margin: '0 1rem 0.5rem', borderRadius: '8px' }}
        >
          <Cloud size={18} /> Cloud Storage
        </div>
        <div 
           onClick={() => setActiveTab('llm')}
           className={`nav-item ${activeTab === 'llm' ? 'active' : ''}`}
           style={{ cursor: 'pointer', margin: '0 1rem 0.5rem', borderRadius: '8px' }}
        >
          <Server size={18} /> AI Engine
        </div>
        <div 
          onClick={() => setActiveTab('general')}
          className={`nav-item ${activeTab === 'general' ? 'active' : ''}`}
          style={{ cursor: 'pointer', margin: '0 1rem 0.5rem', borderRadius: '8px' }}
        >
          <Globe size={18} /> Preferences
        </div>
      </nav>

      {/* Settings Content */}
      <div style={{ padding: '2rem' }}>
        {activeTab === 'cloud' && (
          <section>
            <h3 style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.8rem' }}>
              <Cloud style={{ color: 'var(--secondary)' }} /> AWS S3 Configuration
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.2rem' }}>
              <div className="form-group">
                <label style={{ display: 'block', fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>Access Key ID</label>
                <input type="password" placeholder="AKIA..." style={{ width: '100%', background: 'var(--glass)', border: '1px solid var(--border)', padding: '0.8rem', borderRadius: '8px', color: 'white' }} />
              </div>
              <div className="form-group">
                <label style={{ display: 'block', fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>Secret Access Key</label>
                <input type="password" placeholder="••••••••••••••••" style={{ width: '100%', background: 'var(--glass)', border: '1px solid var(--border)', padding: '0.8rem', borderRadius: '8px', color: 'white' }} />
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                <div className="form-group">
                  <label style={{ display: 'block', fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>Bucket Name</label>
                  <input type="text" placeholder="privatrace-bucket" style={{ width: '100%', background: 'var(--glass)', border: '1px solid var(--border)', padding: '0.8rem', borderRadius: '8px', color: 'white' }} />
                </div>
                <div className="form-group">
                  <label style={{ display: 'block', fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>Region</label>
                  <input type="text" placeholder="us-east-1" style={{ width: '100%', background: 'var(--glass)', border: '1px solid var(--border)', padding: '0.8rem', borderRadius: '8px', color: 'white' }} />
                </div>
              </div>
            </div>
          </section>
        )}

        {activeTab === 'llm' && (
          <section>
            <h3 style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.8rem' }}>
              <Server style={{ color: 'var(--primary)' }} /> Ollama AI Settings
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.2rem' }}>
              <div className="form-group">
                <label style={{ display: 'block', fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>API Endpoint</label>
                <input type="text" defaultValue="http://localhost:11434" style={{ width: '100%', background: 'var(--glass)', border: '1px solid var(--border)', padding: '0.8rem', borderRadius: '8px', color: 'white' }} />
              </div>
              <div className="form-group">
                <label style={{ display: 'block', fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>Active Model</label>
                <select style={{ width: '100%', background: 'var(--glass)', border: '1px solid var(--border)', padding: '0.8rem', borderRadius: '8px', color: 'white', appearance: 'none' }}>
                  <option>smollm2</option>
                  <option>llama3</option>
                  <option>mistral</option>
                </select>
              </div>
            </div>
          </section>
        )}

        {activeTab === 'general' && (
          <section>
            <h3 style={{ marginBottom: '1.5rem' }}>Processing Preferences</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.2rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'var(--glass)', padding: '1rem', borderRadius: '12px' }}>
                <div>
                  <h4 style={{ fontSize: '0.95rem' }}>Hindi Support</h4>
                  <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Enable detection for Hindi PII</p>
                </div>
                <div style={{ width: 44, height: 24, background: 'var(--primary)', borderRadius: 12, position: 'relative' }}>
                  <div style={{ width: 18, height: 18, background: 'white', borderRadius: '50%', position: 'absolute', right: 3, top: 3 }}></div>
                </div>
              </div>
              <div style={{ background: 'rgba(59, 130, 246, 0.1)', padding: '1rem', borderRadius: '12px', display: 'flex', gap: '1rem', border: '1px solid #3b82f633' }}>
                <Info size={20} style={{ color: 'var(--secondary)', flexShrink: 0 }} />
                <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>All redactions are mapped in your local SQLite database for maximum privacy.</p>
              </div>
            </div>
          </section>
        )}

        <div style={{ marginTop: '3rem', borderTop: '1px solid var(--border)', paddingTop: '1.5rem', display: 'flex', justifyContent: 'flex-end' }}>
          <button className="btn-primary" style={{ display: 'flex', alignItems: 'center', gap: '0.8rem' }}>
            <Save size={18} /> Update Configurations
          </button>
        </div>
      </div>
    </div>
  );
};

export default ConfigPanel;
