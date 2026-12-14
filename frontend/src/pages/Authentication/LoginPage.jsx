import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Lock, LogIn } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { useSettings } from '../../hooks/useSettings';
import { authService } from '../../services/authService';
import { extractErrorMessage } from '../../utils/formatters';
import { BrandLogo } from '../../components/Logo';

export function LoginPage() {
  const { user, login } = useAuth();
  const { publicBranding } = useSettings();
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from?.pathname || '/';

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [dbWarning, setDbWarning] = useState('');

  useEffect(() => {
    if (user) {
      navigate(from, { replace: true });
    }
  }, [user, from, navigate]);

  useEffect(() => {
    let active = true;
    authService.checkHealth().catch((err) => {
      if (!active) return;
      const msg = err.response?.data?.data?.message || err.response?.data?.error?.message;
      if (msg) setDbWarning(msg);
    });
    return () => {
      active = false;
    };
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!username.trim() || !password) {
      setError('Please enter your username (or email) and password.');
      return;
    }

    setSubmitting(true);
    try {
      await login(username.trim(), password);
      navigate(from, { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div style={{ marginBottom: 24 }}>
          <BrandLogo
            appName={publicBranding?.application_name || 'Rabeeh'}
            subtitle={publicBranding?.business_name || 'Perfumes & Gifts'}
            logoSrc={publicBranding?.application_logo || ''}
            size={36}
          />
          <h2 style={{ margin: '20px 0 4px', fontSize: 20, fontWeight: 600 }}>Sign in to your account</h2>
          <p style={{ margin: 0, fontSize: 13, color: 'var(--text-muted)' }}>
            Manage products, inventory levels, and customer billing.
          </p>
        </div>

        {dbWarning && (
          <div className="alert alert-warning" style={{ marginBottom: 16 }}>
            <span>{dbWarning}</span>
          </div>
        )}

        {error && (
          <div className="alert alert-error" style={{ marginBottom: 16 }}>
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div className="form-group">
            <label className="form-label" htmlFor="login-username">
              Username or Email <span className="req">*</span>
            </label>
            <input
              id="login-username"
              type="text"
              className="form-control"
              placeholder="admin"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              autoFocus
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="login-password">
              Password <span className="req">*</span>
            </label>
            <input
              id="login-password"
              type="password"
              className="form-control"
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
            />
          </div>

          <button type="submit" className="btn btn-primary btn-lg" disabled={submitting} style={{ marginTop: 4 }}>
            <LogIn size={16} />
            {submitting ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <div
          style={{
            marginTop: 22,
            paddingTop: 14,
            borderTop: '1px solid var(--border-color)',
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            fontSize: 12,
            color: 'var(--text-muted)',
          }}
        >
          <Lock size={13} />
          <span>Protected by JWT session authentication</span>
        </div>
      </div>
    </div>
  );
}
