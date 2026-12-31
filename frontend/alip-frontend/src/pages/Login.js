import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import AuthShell, { PasswordField } from '../components/AuthShell';
import { Field, Note } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import { getErrorMessage, loginUser } from '../services/api';

export default function Login() {
  const { login } = useAuth();
  const [form, setForm] = useState({ email: '', password: '' });
  const [problem, setProblem] = useState('');
  const [sending, setSending] = useState(false);
  const change = (name) => (event) => setForm({ ...form, [name]: event.target.value });

  const submit = async (event) => {
    event.preventDefault();
    setSending(true);
    setProblem('');
    try {
      const { data } = await loginUser(form);
      login({  // the wanted page opens by itself once somebody is logged in
        user_id: data.user_id, email: data.email, full_name: data.full_name, role: data.role, location: data.location || '',
      }, data.access_token);
    } catch (error) {
      setProblem(getErrorMessage(error, 'ALIP cannot be reached. Please check your connection.'));
      setSending(false);
    }
  };

  return (
    <AuthShell title="Log in" intro="Welcome back.">
      <form className="form" onSubmit={submit}>
        {problem && <Note tone="bad" title="You are not logged in" role="alert"><p>{problem}</p></Note>}
        <Field label="Email">
          <input type="email" autoComplete="username" required value={form.email} onChange={change('email')} />
        </Field>
        <PasswordField autoComplete="current-password" value={form.password} onChange={change('password')} />
        <button className="btn btn-main btn-big" disabled={sending}>{sending ? 'Logging in…' : 'Log in'}</button>
        <p className="auth-switch">New here? <Link to="/register">Create an account</Link></p>
      </form>
    </AuthShell>
  );
}
