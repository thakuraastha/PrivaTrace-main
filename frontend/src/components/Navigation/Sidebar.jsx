import React from 'react';
import { Shield, MessageCircle, Settings, Lock } from 'lucide-react';

const Sidebar = ({ activeTab, setActiveTab }) => {
  const menuItems = [
    { id: 'vault', label: 'Local Vault', icon: <Shield size={20} /> },
    { id: 'chat', label: 'Secure Chat', icon: <MessageCircle size={20} /> },
    { id: 'settings', label: 'Settings', icon: <Settings size={20} /> },
  ];

  return (
    <aside className="sidebar">
      <div className="logo-container" style={{ display: 'flex', alignItems: 'center', gap: '0.8rem', marginBottom: '3rem', paddingLeft: '1rem' }}>
        <Lock className="text-primary" size={24} style={{ color: 'var(--primary)' }} />
        <span style={{ fontSize: '1.4rem', fontWeight: 800, letterSpacing: '-0.5px' }}>PrivaTrace</span>
      </div>

      <nav>
        {menuItems.map((item) => (
          <div
            key={item.id}
            className={`nav-item ${activeTab === item.id ? 'active' : ''}`}
            onClick={() => setActiveTab(item.id)}
          >
            {item.icon}
            <span style={{ fontWeight: 500 }}>{item.label}</span>
          </div>
        ))}
      </nav>

      <div style={{ marginTop: 'auto', padding: '1rem', borderTop: '1px solid var(--border)', display: 'flex', alignItems: 'center', gap: '1rem', color: 'var(--text-muted)' }}>
        <div style={{ width: 8, height: 8, background: '#10b981', borderRadius: '50%' }}></div>
        <span style={{ fontSize: '0.85rem' }}>Core Engine: Active</span>
      </div>
    </aside>
  );
};

export default Sidebar;
