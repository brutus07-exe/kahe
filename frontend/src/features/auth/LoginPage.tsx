import { Eye, EyeOff, LockKeyhole, Mail, ShieldCheck } from 'lucide-react';
import { FormEvent, useState } from 'react';
import { BrandMark } from '../../components/BrandMark';

export function LoginPage({ onAuthenticated }: { onAuthenticated: () => void }) {
  const [showPassword, setShowPassword] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent) {
    event.preventDefault(); setError('');
    if (!email.trim().toLowerCase().endsWith('@kahedu.edu.in')) { setError('Use your KAHE institutional email ending in @kahedu.edu.in.'); return; }
    setBusy(true);
    try {
      const response = await fetch('/api/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password }) });
      if (!response.ok) { const body = await response.json().catch(() => ({})); setError(body.detail || 'Sign-in is not ready until accounts are provisioned.'); return; }
      onAuthenticated();
    } catch { setError('The sign-in service could not be reached. Please try again.'); }
    finally { setBusy(false); }
  }
  return <div className="login-page"><div className="login-card"><div className="login-brand"><BrandMark/><span className="login-subtitle">SECURE INSTITUTIONAL ACCESS</span></div><form onSubmit={submit}><label htmlFor="email">Institutional email</label><div className="input-wrap"><Mail size={17}/><input id="email" type="email" autoComplete="username" placeholder="name@kahedu.edu.in" value={email} onChange={e => setEmail(e.target.value)} required/></div><label htmlFor="password">Password</label><div className="input-wrap"><LockKeyhole size={17}/><input id="password" type={showPassword ? 'text' : 'password'} autoComplete="current-password" placeholder="Enter your password" value={password} onChange={e => setPassword(e.target.value)} required/><button type="button" className="reveal-password" onClick={() => setShowPassword(!showPassword)} aria-label={showPassword ? 'Hide password' : 'Show password'}>{showPassword ? <EyeOff size={17}/> : <Eye size={17}/>}</button></div>{error && <p className="login-error" role="alert">{error}</p>}<button className="button-primary sign-in" disabled={busy}>{busy ? 'Signing in…' : 'Sign In Securely'}</button></form><div className="login-foot"><ShieldCheck size={14}/> Access is limited to authorized KAHE accounts</div></div><div className="login-legal">Hackathon Participation Management System <span>·</span> KAHE</div></div>;
}
