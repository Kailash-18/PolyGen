import React, { useState } from 'react';
import { Sun, Moon, Code2, Lock, User, Mail, Box, Layers, Download } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { Login3DScene } from '../canvas/Login3DScene';

const HIGHLIGHTS = [
  {
    icon: Box,
    title: 'Manifold 3D Synthesis',
    desc: 'Generates watertight, game-ready geometry directly from natural language.'
  },
  {
    icon: Layers,
    title: '1024px PBR Texturing',
    desc: 'Automated UV unwrapping with Albedo, Normal, and Roughness maps.'
  },
  {
    icon: Download,
    title: 'Instant GLB & OBJ Export',
    desc: 'QEM-optimized topology ready for Unreal Engine, Unity, and Blender.'
  }
];

export function LoginDashboard() {
  const { login, register, authError, setAuthError } = useAuth();
  const { theme, toggleTheme } = useTheme();

  const [isRegister, setIsRegister] = useState(false);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [email, setEmail] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!username.trim() || !password.trim()) {
      setAuthError('Please enter your username and password.');
      return;
    }

    setIsLoading(true);
    try {
      if (isRegister) {
        await register(username.trim(), password.trim(), email.trim());
      } else {
        await login(username.trim(), password.trim());
      }
    } catch {
      // Error state is handled by AuthContext
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="ios-login-root">
      {/* Subtle Ambient Aurora Orbs */}
      <div className="aurora-orb aurora-orb-1" aria-hidden="true" />
      <div className="aurora-orb aurora-orb-2" aria-hidden="true" />

      {/* Clean Architectural 3D Backdrop */}
      <Login3DScene />

      {/* Minimal Top Bar */}
      <header className="ios-login-header">
        <div className="ios-login-brand">
          <svg className="w-6 h-6 logo-float" viewBox="0 0 32 32" aria-hidden="true">
            <path d="M16 20.5 27 25.5 16 30.5 5 25.5Z" fill="#6c6d77" fillOpacity=".75" />
            <path d="M16 11.5 27 16.5 16 21.5 5 16.5Z" fill="#a3a4ad" fillOpacity=".85" />
            <path d="M16 2.5 27 7.5 16 12.5 5 7.5Z" fill="#8fa2ff" />
          </svg>
          <span>PolyGen</span>
        </div>

        <div className="ios-login-top-actions">
          <button
            onClick={toggleTheme}
            className="ios-pill-icon-btn"
            title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`}
            type="button"
          >
            {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>

          <a
            href="https://github.com/Kailash-18/PolyGen"
            target="_blank"
            rel="noreferrer"
            className="ios-pill-icon-btn"
            title="GitHub Repository"
          >
            <Code2 className="w-4 h-4" />
          </a>
        </div>
      </header>

      {/* Main Split Showcase & Sign-In Stage */}
      <main className="ios-login-stage">
        <div className="ios-login-split">
          {/* Left: About PolyGen */}
          <section className="ios-login-about stagger-item" style={{ '--stagger': 0 } as React.CSSProperties}>
            <span className="eyebrow">PolyGen 3D Engine</span>
            <h1 className="ios-about-title">
              Production-grade 3D assets from natural language.
            </h1>
            <p className="ios-about-copy">
              PolyGen turns concise text descriptions into watertight manifold meshes, complete with baked PBR textures and clean topology for modern 3D workflows.
            </p>

            <div className="ios-about-list">
              {HIGHLIGHTS.map((item, idx) => {
                const Icon = item.icon;
                return (
                  <div
                    key={item.title}
                    className="ios-about-item stagger-item"
                    style={{ '--stagger': idx + 1 } as React.CSSProperties}
                  >
                    <div className="ios-about-icon">
                      <Icon className="w-4 h-4" />
                    </div>
                    <div>
                      <h3>{item.title}</h3>
                      <p>{item.desc}</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </section>

          {/* Right: Frosted iOS Sign-In Card */}
          <section className="ios-login-card stagger-item" style={{ '--stagger': 2 } as React.CSSProperties}>
            <div className="ios-login-card-top">
              <h2>{isRegister ? 'Create account' : 'Sign in to Studio'}</h2>
              <p>{isRegister ? 'Register to start generating 3D models.' : 'Enter your credentials to continue.'}</p>
            </div>

            <div className="ios-segmented">
              <button
                type="button"
                onClick={() => {
                  setIsRegister(false);
                  setAuthError(null);
                }}
                className={`ios-segmented-btn ${!isRegister ? 'active' : ''}`}
              >
                Sign In
              </button>
              <button
                type="button"
                onClick={() => {
                  setIsRegister(true);
                  setAuthError(null);
                }}
                className={`ios-segmented-btn ${isRegister ? 'active' : ''}`}
              >
                Register
              </button>
            </div>

            {authError && (
              <div className="ios-login-error">
                <span>{authError}</span>
              </div>
            )}

            <form onSubmit={handleAuthSubmit} className="ios-login-form">
              <div className="ios-field">
                <label htmlFor="login-username">Username</label>
                <div className="ios-input-box">
                  <User className="w-4 h-4 ios-input-ico" />
                  <input
                    id="login-username"
                    type="text"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="Username"
                    autoComplete="username"
                    required
                  />
                </div>
              </div>

              {isRegister && (
                <div className="ios-field">
                  <label htmlFor="login-email">Email</label>
                  <div className="ios-input-box">
                    <Mail className="w-4 h-4 ios-input-ico" />
                    <input
                      id="login-email"
                      type="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="you@example.com"
                      autoComplete="email"
                      required
                    />
                  </div>
                </div>
              )}

              <div className="ios-field">
                <label htmlFor="login-password">Password</label>
                <div className="ios-input-box">
                  <Lock className="w-4 h-4 ios-input-ico" />
                  <input
                    id="login-password"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Password"
                    autoComplete={isRegister ? 'new-password' : 'current-password'}
                    required
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={isLoading}
                className="ios-login-submit glossy-btn"
              >
                {isLoading ? 'Signing in...' : (isRegister ? 'Create Account' : 'Sign In')}
              </button>
            </form>
          </section>
        </div>
      </main>
    </div>
  );
}

export default LoginDashboard;
