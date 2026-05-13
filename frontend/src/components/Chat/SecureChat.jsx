import React, { useState } from 'react';
import axios from 'axios';
import { Send, Eye, EyeOff, Activity, Info, Bot, User, Loader2 } from 'lucide-react';

// SMART-ROUTING: Auto-detect if we are in local development or production cloud (Caddy)
const API_BASE_URL = window.location.origin.includes('localhost:3000') ? "http://localhost:8001/api" : "/api";

const SecureChat = () => {
  const [prompt, setPrompt] = useState("");
  const [messages, setMessages] = useState(() => {
    const saved = localStorage.getItem('privatrace_chat');
    return saved ? JSON.parse(saved) : [
      { id: 1, text: "Hello! How can I help you regarding the documents we've analyzed?", sender: 'ai' }
    ];
  });
  const [trace, setTrace] = useState(() => {
    const saved = localStorage.getItem('privatrace_trace');
    return saved ? JSON.parse(saved) : null;
  });

  const [isLoading, setIsLoading] = useState(false);

  // Persistence Sync
  React.useEffect(() => {
    localStorage.setItem('privatrace_chat', JSON.stringify(messages));
  }, [messages]);

  React.useEffect(() => {
    if (trace) localStorage.setItem('privatrace_trace', JSON.stringify(trace));
  }, [trace]);

  const clearChat = () => {
    const defaultMsg = [{ id: 1, text: "Hello! How can I help you Regarding the documents we've analyzed?", sender: 'ai' }];
    setMessages(defaultMsg);
    setTrace(null);
    localStorage.removeItem('privatrace_chat');
    localStorage.removeItem('privatrace_trace');
  };

  const handleSend = async () => {
    if (!prompt.trim() || isLoading) return;

    const userMsg = { id: Date.now(), text: prompt, sender: 'user' };
    setMessages(prev => [...prev, userMsg]);
    setIsLoading(true);
    setPrompt("");
    
    // Call the real backend Chat API
    try {
      const response = await axios.post(`${API_BASE_URL}/chat`, {
        prompt: prompt,
        model: "smollm2"
      });
      
      // Update the Trace view
      setTrace({
        original: response.data.original_prompt,
        redacted: response.data.redacted_prompt,
        rawResponse: response.data.ollama_raw_response,
        final: response.data.final_response
      });

      // Add AI response to chat
      setMessages(prev => [...prev, { 
        id: Date.now() + 1, 
        text: response.data.final_response, 
        sender: 'ai' 
      }]);
    } catch (error) {
      console.error("Chat Failed", error);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="chat-interface" style={{ display: 'grid', gridTemplateColumns: '1fr 400px', gap: '1.5rem', height: 'calc(100vh - 200px)' }}>
      {/* Main Chat Area */}
      <section className="glass-card" style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <div style={{ padding: '0.8rem 1.5rem', borderBottom: '1px solid var(--border)', display:'flex', justifyContent:'space-between', alignItems:'center' }}>
            <span style={{ fontSize:'0.9rem', fontWeight:600, opacity:0.7 }}>Secure History</span>
            <button onClick={clearChat} style={{ background:'none', border:'none', color:'var(--text-muted)', cursor:'pointer', fontSize:'0.75rem', display:'flex', alignItems:'center', gap:'4px' }}>
                <EyeOff size={14}/> Clear Session
            </button>
        </div>
        <div className="chat-messages" style={{ flex: 1, padding: '2rem', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          {messages.map(msg => (
            <div key={msg.id} style={{ alignSelf: msg.sender === 'user' ? 'flex-end' : 'flex-start', maxWidth: '80%' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.8rem', marginBottom: '0.4rem', justifyContent: msg.sender === 'user' ? 'flex-end' : 'flex-start' }}>
                {msg.sender === 'ai' && <Bot size={18} style={{ color: 'var(--primary)' }} />}
                <span style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-muted)' }}>{msg.sender.toUpperCase()}</span>
                {msg.sender === 'user' && <User size={18} style={{ color: 'var(--secondary)' }} />}
              </div>
              <div style={{ background: msg.sender === 'user' ? 'var(--primary)' : 'rgba(255,255,255,0.05)', padding: '1rem', borderRadius: '16px', border: msg.sender === 'ai' ? '1px solid var(--border)' : 'none' }}>
                {msg.text}
              </div>
            </div>
          ))}
        </div>
        
        <div className="chat-input" style={{ padding: '1.5rem', borderTop: '1px solid var(--border)', display: 'flex', gap: '1rem' }}>
          <input 
            type="text" 
            placeholder="Ask anything about the redacted contents..." 
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
            style={{ flex: 1, background: 'var(--glass)', border: '1px solid var(--border)', borderRadius: '12px', padding: '1rem', color: 'white', outline: 'none' }}
          />
          <button className="btn-primary" style={{ padding: '1rem' }} onClick={handleSend}>
            <Send size={20} />
          </button>
        </div>
      </section>

      {/* Trace Sidebar */}
      <aside className="glass-card" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
        <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '1.1rem' }}>
          <Activity size={20} style={{ color: 'var(--primary)' }} />
          Redaction Trace
        </h3>
        
        {!trace ? (
          <div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', textAlign: 'center', border: '1px dashed var(--border)', borderRadius: '12px' }}>
            Send a message to see the <br/> redaction pipeline in action
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', flex: 1 }}>
            <div className="trace-step">
              <p style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '0.5rem' }}>1. Client-Side Input</p>
              <div style={{ background: 'rgba(0,0,0,0.2)', padding: '0.8rem', borderRadius: '8px', border: '1px solid #3b82f633', fontSize: '0.9rem' }}>{trace.original}</div>
            </div>

            <div style={{ alignSelf: 'center', color: 'var(--primary)' }}>↓</div>

            <div className="trace-step">
              <p style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '0.5rem' }}>2. Redacted for Server</p>
              <div style={{ background: 'rgba(139, 92, 246, 0.1)', padding: '0.8rem', borderRadius: '8px', border: '1px solid #8b5cf666', color: 'var(--primary)', fontStyle: 'italic', fontSize: '0.9rem' }}>
                {trace.redacted}
              </div>
              <p style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: '0.4rem' }}><Info size={10} /> This is the ONLY text Ollama sees.</p>
            </div>

            <div style={{ alignSelf: 'center', color: 'var(--primary)' }}>↓</div>

            <div className="trace-step">
              <p style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '0.5rem' }}>3. Ollama Raw Response</p>
              <div style={{ background: 'rgba(0,0,0,0.2)', padding: '0.8rem', borderRadius: '8px', border: '1px solid var(--border)', fontSize: '0.9rem' }}>{trace.rawResponse}</div>
            </div>

            <div style={{ alignSelf: 'center', color: 'var(--primary)' }}>↓</div>

            <div className="trace-step">
              <p style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '0.5rem' }}>4. Re-Identified Result</p>
              <div style={{ background: 'rgba(16, 185, 129, 0.1)', padding: '0.8rem', borderRadius: '8px', border: '1px solid #10b98166', color: '#10b981', fontWeight: 600, fontSize: '0.9rem' }}>{trace.final}</div>
            </div>
          </div>
        )}
      </aside>
    </div>
  );
};

export default SecureChat;
