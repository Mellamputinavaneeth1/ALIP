import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Sprout, Truck } from 'lucide-react';
import AuthShell, { PasswordField } from '../components/AuthShell';
import { Choices, Field, Note } from '../components/ui';
import { getErrorMessage, registerUser } from '../services/api';

const ROLES = [
  { id: 'farmer', label: 'Farmer', hint: 'I grow and sell crops', icon: Sprout },
  { id: 'broker', label: 'Broker', hint: 'I buy and move crops', icon: Truck },
];

export default function Register() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ role: 'farmer', full_name: '', email: '', password: '', phone: '', location: '' });
  const [problem, setProblem] = useState('');
  const [sending, setSending] = useState(false);
  const isFarmer = form.role === 'farmer';
  const field = (name) => ({ value: form[name], onChange: (event) => setForm({ ...form, [name]: event.target.value }) });

  const submit = async (event) => {
    event.preventDefault();
    setSending(true);
    setProblem('');
    try {
      await registerUser({
        ...form, email: form.email.trim(), full_name: form.full_name.trim(), phone: form.phone.trim(), location: form.location.trim(),
      });
      toast.success(isFarmer ? 'Your account is ready. Please log in.' : 'Your account is ready. Log in and add your storage in your profile.');
      navigate('/login');
    } catch (error) {
      setProblem(getErrorMessage(error, 'ALIP cannot be reached. Please check your connection.'));
      setSending(false);
    }
  };

  return (
    <AuthShell title="Create an account" intro="It takes about a minute.">
      <form className="form" onSubmit={submit}>
        <Choices label="I am a" value={form.role} onChange={(role) => setForm({ ...form, role })} items={ROLES} />
        <Field label="Full name"><input autoComplete="name" required {...field('full_name')} /></Field>
        <Field label="Email"><input type="email" autoComplete="email" required {...field('email')} /></Field>
        <PasswordField autoComplete="new-password" minLength={8} hint="At least 8 characters" {...field('password')} />
        <Field label="Phone number (optional)" hint="Only people you have a deal with can see it.">
          <input type="tel" autoComplete="tel" {...field('phone')} />
        </Field>
        <Field label="City or district (optional)" hint={isFarmer ? 'For the weather and prices at your farm.' : 'For crops and alerts near you.'}>
          <input autoComplete="address-level2" {...field('location')} />
        </Field>
        {problem && <Note tone="bad" title="The account was not created" role="alert"><p>{problem}</p></Note>}
        <button className="btn btn-main btn-big" disabled={sending}>{sending ? 'Creating…' : 'Create account'}</button>
        <p className="auth-switch">Already registered? <Link to="/login">Log in</Link></p>
      </form>
    </AuthShell>
  );
}
