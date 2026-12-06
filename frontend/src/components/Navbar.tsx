import {
  Sun,
  Moon,
  FolderOpen,
  Activity,
  Code2,
  Box,
  Compass,
  LogOut
} from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import { useAuth } from '../context/AuthContext';
import type { ActiveTab } from '../types';

interface NavbarProps {
  activeTab: ActiveTab;
  setActiveTab: (tab: ActiveTab) => void;
  gpuInfo?: {
    cuda_available: boolean;
    device_name: string;
  };
}

export function Navbar({ activeTab, setActiveTab }: NavbarProps) {
  const { theme, toggleTheme } = useTheme();
  const { user, logout } = useAuth();

  return (
    <aside className="side">
      <div className="brand cursor-pointer" onClick={() => setActiveTab('studio')}>
        <svg viewBox="0 0 32 32" aria-hidden="true">
          <path d="M16 20.5 27 25.5 16 30.5 5 25.5Z" fill="#6c6d77" fillOpacity=".75" />
          <path d="M16 11.5 27 16.5 16 21.5 5 16.5Z" fill="#a3a4ad" fillOpacity=".85" />
          <path d="M16 2.5 27 7.5 16 12.5 5 7.5Z" fill="#8fa2ff" />
        </svg>
        <div>
          <b>PolyGen</b>
          <span>3D Studio</span>
        </div>
      </div>

      <nav className="nav" aria-label="Workspace Navigation">
        <div className="nav__k">Workspace</div>

        <button
          type="button"
          onClick={() => setActiveTab('studio')}
          className={`side-nav-link ${activeTab === 'studio' ? 'is-on' : ''}`}
        >
          <Box className="ico" />
          <span>Studio</span>
        </button>

        <button
          type="button"
          onClick={() => setActiveTab('explore')}
          className={`side-nav-link ${activeTab === 'explore' ? 'is-on' : ''}`}
        >
          <Compass className="ico" />
          <span>Samples</span>
        </button>

        <button
          type="button"
          onClick={() => setActiveTab('library')}
          className={`side-nav-link ${activeTab === 'library' ? 'is-on' : ''}`}
        >
          <FolderOpen className="ico" />
          <span>Library</span>
        </button>

        <button
          type="button"
          onClick={() => setActiveTab('audit')}
          className={`side-nav-link ${activeTab === 'audit' ? 'is-on' : ''}`}
        >
          <Activity className="ico" />
          <span>Telemetry</span>
        </button>
      </nav>

      <div className="side__foot">
        <div className="side-user-card">
          <div className="side-user-avatar">
            {(user?.name || user?.displayName) ? (user.name || user.displayName)![0] : 'U'}
          </div>
          <div className="side-user-meta">
            <b>{user?.name || user?.displayName || 'User'}</b>
            <small>{user?.email || 'Studio Account'}</small>
          </div>
        </div>

        <div className="side-foot-actions">
          <button
            type="button"
            onClick={toggleTheme}
            className="side-icon-btn"
            title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`}
          >
            {theme === 'dark' ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
          </button>

          <a
            href="https://github.com/Kailash-18/PolyGen"
            target="_blank"
            rel="noreferrer"
            className="side-icon-btn"
            title="GitHub Repository"
          >
            <Code2 className="w-3.5 h-3.5" />
          </a>

          <button
            type="button"
            onClick={logout}
            className="side-signout-btn"
            title="Sign Out"
          >
            <LogOut className="w-3.5 h-3.5" />
            <span>Sign out</span>
          </button>
        </div>
      </div>
    </aside>
  );
}

export default Navbar;
