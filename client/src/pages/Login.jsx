import { useState } from 'react';
import { startAuthentication } from '@simplewebauthn/browser';
import api, { errMsg } from '../api';
import { useAuth } from '../context/AuthContext.jsx';

export default function Login() {
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  const passwordLogin = async (e) => {
    e.preventDefault(); setError('');
    try { login((await api.post('/auth/login', { email, password })).data); }
    catch (err) { setError(errMsg(err)); }
  };

  const biometricLogin = async () => {
    setError('');
    if (!email) return setError('Enter your email first');
    try {
      const { data: options } = await api.post('/webauthn/login/options', { email });
      const response = await startAuthentication({ optionsJSON: options });
      login((await api.post('/webauthn/login/verify', { email, response })).data);
    } catch (err) { setError(errMsg(err)); }
  };

  return (
    <div className="login">
      <form onSubmit={passwordLogin} className="panel">
        <h1>WorkEase</h1>
        <p className="muted">Sign in to mark attendance and view your pay.</p>
        <input type="email" placeholder="Work email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        <input type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} />
        {error && <p className="err">{error}</p>}
        <button type="submit">Sign in</button>
        <button type="button" className="ghost" onClick={biometricLogin}>Sign in with fingerprint or face</button>
      </form>
    </div>
  );
}
