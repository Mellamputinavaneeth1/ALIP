import React, { useState } from 'react';
import toast from 'react-hot-toast';
import { LogOut, Sparkles, Type, UserRound, Warehouse } from 'lucide-react';
import { getErrorMessage, getMyProfile, updateMyProfile } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { usePreferences } from '../context/PreferencesContext';
import { Card, Field, Loaded, Page, SkeletonCards } from '../components/ui';
import useLoad from '../components/useLoad';
import './Profile.css';

const STORAGE = [
  { id: 'cold_storage_kg', label: 'Cold storage in kg', hint: 'For tomato, banana and other crops that spoil fast' },
  { id: 'dry_storage_kg', label: 'Dry storage in kg', hint: 'For grain, cotton and groundnut' },
  { id: 'open_yard_kg', label: 'Open yard in kg', hint: 'For crops that can stand outside for a while' },
];

const formFrom = (profile) => ({
  full_name: profile.full_name || '', phone: profile.phone || '', location: profile.location || '',
  ...Object.fromEntries(STORAGE.map(({ id }) => [id, String(profile.storage_capacity?.[id] ?? '')])),
});

function Details({ profile, onSaved }) {
  const isBroker = profile.role === 'broker';
  const [form, setForm] = useState(() => formFrom(profile));
  const [saving, setSaving] = useState(false);
  const field = (name) => ({ value: form[name], onChange: (event) => setForm({ ...form, [name]: event.target.value }) });
  const changed = JSON.stringify(form) !== JSON.stringify(formFrom(profile));

  const save = async (event) => {
    event.preventDefault();
    const changes = { full_name: form.full_name, phone: form.phone, location: form.location };
    // Leave storage out if nothing was entered, so it stays "not stated"
    if (isBroker && STORAGE.some(({ id }) => form[id] !== '')) {
      changes.storage_capacity = Object.fromEntries(STORAGE.map(({ id }) => [id, Number(form[id]) || 0]));
    }
    setSaving(true);
    try {
      const { data } = await updateMyProfile(changes);
      setForm(formFrom(data));
      onSaved(data);
      toast.success('Your profile is saved');
    } catch (error) {
      toast.error(getErrorMessage(error, 'Your profile could not be saved'));
    }
    setSaving(false);
  };

  return (
    <form className="stack" onSubmit={save}>
      <Card title="Your details" icon={UserRound}>
        <div className="form">
          <Field label="Full name"><input required maxLength={100} autoComplete="name" {...field('full_name')} /></Field>
          <div className="fields">
            <Field label="Phone number" hint="Only people you have a deal with can see it."><input type="tel" autoComplete="tel" {...field('phone')} /></Field>
            <Field label="City or district" hint={isBroker ? 'For crops and alerts near you.' : 'For the weather and prices at your farm.'}><input maxLength={100} autoComplete="address-level2" {...field('location')} /></Field>
          </div>
          <dl className="facts">
            <div><dt>Email</dt><dd>{profile.email}</dd></div>
            <div><dt>Account</dt><dd>{isBroker ? 'Broker' : 'Farmer'}</dd></div>
          </dl>
        </div>
      </Card>
      {isBroker && (
        <Card title="Your storage" icon={Warehouse} index={1}>
          <p className="muted profile-hint">ALIP uses it when it ranks the brokers in a market. A crop that spoils fast needs cold storage.</p>
          <div className="fields">
            {STORAGE.map(({ id, label, hint }) => (
              <Field key={id} label={label} hint={hint}><input type="number" inputMode="numeric" min="0" max="1000000000" step="any" {...field(id)} /></Field>
            ))}
          </div>
        </Card>
      )}
      {changed && <button className="btn btn-main btn-big" disabled={saving}>{saving ? 'Saving…' : 'Save the changes'}</button>}
    </form>
  );
}

function Switch({ icon: Icon, label, hint, checked, onChange }) {
  return (
    <label className="switch">
      <span className="row-icon"><Icon size={22} aria-hidden="true" /></span>
      <span className="switch-text"><strong>{label}</strong><span className="muted">{hint}</span></span>
      <input type="checkbox" role="switch" checked={checked} onChange={(event) => onChange(event.target.checked)} />
      <span className="switch-track" aria-hidden="true" />
    </label>
  );
}

export default function UserProfile() {
  const { logout, updateUser } = useAuth();
  const { largeText, setLargeText, motion, setMotion } = usePreferences();
  const from = useLoad(getMyProfile);
  const [saved, setSaved] = useState(null);

  const keep = (profile) => {
    setSaved(profile);
    updateUser({ full_name: profile.full_name, location: profile.location || '' });
  };

  return (
    <Page title="Your profile" narrow>
      <div className="stack">
        <Loaded from={from} what="Your profile" waiting={<SkeletonCards count={1} lines={7} className="stack" />}>
          {(data) => <Details profile={saved || data} onSaved={keep} />}
        </Loaded>
        <Card title="On this device" index={2}>
          <Switch icon={Type} label="Large text" hint="Makes all letters and buttons bigger" checked={largeText} onChange={setLargeText} />
          <Switch icon={Sparkles} label="Animations" hint="Turn them off for a calmer screen or an older phone" checked={motion} onChange={setMotion} />
        </Card>
        <button type="button" className="btn btn-danger" onClick={logout}><LogOut size={20} aria-hidden="true" /> Log out</button>
      </div>
    </Page>
  );
}
