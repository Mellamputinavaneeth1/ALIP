import React, { useEffect, useState } from 'react';
import { Eye, EyeOff } from 'lucide-react';
import Brand from './Brand';
import DemoBar from './DemoBar';
import FieldScene from './FieldScene';
import { hourInIndia, isNightHour } from './weather';
import './ui.css';
import './AuthShell.css';

export default function AuthShell({ title, intro, children }) {
  useEffect(() => { document.title = `${title} · ALIP`; }, [title]);
  const night = isNightHour(hourInIndia());
  return (
    <div className="auth-page">
      <DemoBar />
      <div className="auth">
        <div className={night ? 'auth-scene auth-night' : 'auth-scene'}>
          <FieldScene night={night} growing />
          <div className="auth-welcome">
            <Brand size={44} />
            <p>From the field to the market</p>
          </div>
        </div>
        <main className="auth-main">
          <h1>{title}</h1>
          <p>{intro}</p>
          {children}
        </main>
      </div>
    </div>
  );
}

export function PasswordField({ hint, ...input }) {
  const [shown, setShown] = useState(false);
  return (
    <div className="field">
      <label htmlFor="password">Password</label>
      <div className="auth-password">
        <input id="password" className="input" type={shown ? 'text' : 'password'} required {...input} />
        <button type="button" onClick={() => setShown(!shown)} aria-label={shown ? 'Hide the password' : 'Show the password'}>
          {shown ? <EyeOff size={22} /> : <Eye size={22} />}
        </button>
      </div>
      {hint && <small>{hint}</small>}
    </div>
  );
}
