import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Activity, AlertTriangle, Beaker, Camera, Clock, Eye, Leaf, MapPin, Phone, Shield, Upload } from 'lucide-react';
import toast from 'react-hot-toast';
import { predictDisease, rateDiseaseScan } from '../services/api';
import { useAuth } from '../context/AuthContext';
import AnimatedBackground from '../components/AnimatedBackground';
import './DiseaseDetection.css';

const MAX_BYTES = 10 * 1024 * 1024;
const CROPS = [['tomato', '🍅 Tomato'], ['potato', '🥔 Potato'], ['corn', '🌽 Corn'], ['pepper', '🫑 Bell pepper']];
const TIPS = [
  'One leaf that fills most of the picture',
  'Daylight, without strong glare',
  'Move closer instead of zooming, and tap to focus',
  'Show the sick part. Look under the leaf too',
];
const PROBLEMS = {
  small: 'The photo is small, so details may be missing.', dark: 'The photo looks dark.', bright: 'The photo looks too bright.', blurred: 'The photo may be blurred.',
};
const HELPLINE = { name: 'Kisan Call Centre', number: '1800-180-1551', hours: '6 am to 10 pm, every day' };

const cropLabel = (crop) => CROPS.find(([id]) => id === crop)?.[1] || crop;

function List({ items, mark }) {
  return (
    <ul className="dd-checklist">
      {items.map((item, index) => (
        <li className="dd-check-item" key={item}>
          <div className="dd-check-icon dd-check-green">{mark || index + 1}</div>
          {item}
        </li>
      ))}
    </ul>
  );
}

function Card({ icon: Icon, title, children }) {
  return (
    <section className="dd-card dd-fade-up">
      <h2 className="dd-card-title"><Icon size={14} /> {title}</h2>
      {children}
    </section>
  );
}

function Call({ line, note }) {
  return (
    <div>
      <a className="dd-call" href={`tel:${line.number.replace(/\D/g, '')}`}><Phone size={16} /> {line.name}: {line.number}</a>
      <p className="dd-plain">{line.hours}. {note}</p>
    </div>
  );
}

function PhotoHints({ problems }) {
  return problems.length > 0 && <p className="dd-plain">{problems.map((problem) => PROBLEMS[problem]).join(' ')}</p>;
}

function Expert({ line, sick }) {
  return (
    <Card icon={Phone} title="Ask a person">
      <Call line={line} note={sick
        ? 'Tell them the crop, its age, what you see, how many plants are affected and what you have sprayed.'
        : 'Call if the plant looks ill.'} />
      <p className="dd-plain">You can also take a fresh leaf to your Krishi Vigyan Kendra or agriculture officer.</p>
    </Card>
  );
}

function Feedback({ scanId }) {
  const [sent, setSent] = useState(false);
  const send = async (answer) => {
    try {
      await rateDiseaseScan(scanId, answer);
      setSent(true);
    } catch {
      toast.error('Your answer could not be saved. Please try again.');
    }
  };
  return (
    <Card icon={Activity} title="Was this right?">
      {sent ? <p className="dd-plain" role="status">Thank you. Your answer was saved.</p> : (
        <div className="dd-row">
          {[['yes', 'Yes'], ['no', 'No'], ['unknown', "I don't know"]].map(([answer, label]) => (
            <button type="button" key={answer} className="dd-photo-button" onClick={() => send(answer)}>{label}</button>
          ))}
        </div>
      )}
    </Card>
  );
}

function Treatment({ result }) {
  return (
    <Card icon={Beaker} title="Treatment">
      <p className="dd-plain">{result.treatment}</p>
      {result.products.length > 0 && (
        <>
          <ul className="dd-products">
            {result.products.map((product) => (
              <li key={product.name}>
                <strong>{product.name}</strong> <a href={product.url} target="_blank" rel="noreferrer">list, page {product.page}</a>
              </li>
            ))}
          </ul>
          <p className="dd-plain">
            From the list of {result.list_date}. Approvals can change. The label on the pack decides, also for the amount and
            the waiting time before harvest.
          </p>
          <h3 className="dd-subtitle"><AlertTriangle size={16} /> Before you use any chemical</h3>
          <List items={result.safety} />
          <Call line={result.poison_line} note="For poisoning. Go to a hospital first." />
        </>
      )}
    </Card>
  );
}

function Diagnosis({ result, onWeather }) {
  const sick = result.outcome === 'disease';
  const likely = result.certainty === 'likely';
  const name = result.disease.split(' - ')[1];
  const { tested } = result;
  let headline = 'No disease seen in this photo';
  if (sick) headline = likely ? `Likely: ${name}` : `This may be ${name}`;

  return (
    <>
      <Card icon={Activity} title={cropLabel(result.crop.toLowerCase())}>
        <div className="dd-headline">{headline}</div>
        {sick && result.urgency_text && <p className={`dd-urgency ${result.urgency === 'today' ? 'dd-urgent' : ''}`}><Clock size={16} /> {result.urgency_text}</p>}
        {!sick && !likely && <p className="dd-plain">The computer is not very sure about this photo.</p>}
        {result.note && <p className="dd-plain">{result.note}</p>}
        <PhotoHints problems={result.photo_problems} />
        {result.explanation && <p className="dd-plain">{result.explanation} <em>(Written by Gemini)</em></p>}
      </Card>

      <div className="dd-notice" role="note">
        <AlertTriangle size={18} />
        <span>
          {result.disclaimer}
          {result.field_tested && tested && ` In our test with field photos, ${tested.right} of ${tested.photos} answers like this were right.`}
          {!result.field_tested && ' This result was not tested on field photos.'}
        </span>
      </div>

      {sick && (
        <Card icon={Eye} title="Check these signs">
          <List items={result.signs} mark="?" />
          {result.alternatives.map((other) => (
            <div key={other.disease}>
              <h3 className="dd-subtitle">{other.signs.length ? `It could also be ${other.disease.split(' - ')[1]}` : 'The leaf could also be healthy'}</h3>
              <List items={other.signs} mark="?" />
            </div>
          ))}
          {result.late_blight_possible && <p className="dd-urgency dd-urgent">Late blight spreads fast. If these signs fit, ask an expert today.</p>}
        </Card>
      )}

      <Card icon={Clock} title={sick ? 'What to do now' : 'What to do next'}><List items={result.actions} /></Card>
      {sick && <Treatment result={result} />}
      <Card icon={Shield} title="How to prevent it"><List items={result.prevention} mark="✓" /></Card>
      <Expert line={result.helpline} sick={sick} />
      {sick && (
        <Card icon={MapPin} title="Weather">
          <p className="dd-plain">This result is now on your weather page, together with the next dry hours.</p>
          <button type="button" className="dd-weather-banner-btn" onClick={onWeather}>Open weather page →</button>
        </Card>
      )}
      <Feedback scanId={result.scan_id} />
    </>
  );
}

function NoAnswer({ result }) {
  return (
    <>
      <Card icon={AlertTriangle} title="No answer">
        <div className="dd-headline">{result.message}</div>
        <PhotoHints problems={result.photo_problems} />
      </Card>
      {result.outcome === 'unclear' && <Card icon={Camera} title="For a better photo"><List items={TIPS} mark="✓" /></Card>}
      <Expert line={result.helpline} />
    </>
  );
}

function Failure({ message }) {
  return (
    <>
      <Card icon={AlertTriangle} title="Something went wrong">
        <div className="dd-headline">The check did not work</div>
        <p className="dd-plain">{message}</p>
      </Card>
      <Expert line={HELPLINE} />
    </>
  );
}

export default function DiseaseDetection() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const place = (user?.location || '').trim();
  const [crop, setCrop] = useState('');
  const [image, setImage] = useState(null);
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [failure, setFailure] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!image) { setPreview(null); return undefined; }
    const address = URL.createObjectURL(image);
    setPreview(address);
    return () => URL.revokeObjectURL(address);
  }, [image]);

  useEffect(() => { window.scrollTo(0, 0); }, [result, failure]);

  const choose = (event) => {
    const file = event.target.files[0];
    event.target.value = '';  // so the same photo can be chosen again
    if (!file) return;
    if (file.size > MAX_BYTES) { toast.error('The photo is too large. The limit is 10 MB.'); return; }
    setImage(file);
  };

  const analyze = async () => {
    setLoading(true);
    try {
      const form = new FormData();
      form.append('file', image);
      form.append('crop', crop);
      if (place) form.append('location', place);
      setResult((await predictDisease(form)).data);
    } catch (error) {
      const status = error?.response?.status;
      const detail = error?.response?.data?.detail;
      const message = typeof detail === 'string' ? detail : 'Please check your connection and try again.';
      if (status >= 400 && status < 500) toast.error(message, { duration: 8000 });  // the photo can be changed
      else setFailure(message);
    }
    setLoading(false);
  };

  const back = (keepPhoto) => { setResult(null); setFailure(''); if (!keepPhoto) setImage(null); };
  const keep = Boolean(failure) || result?.outcome === 'wrong_crop';

  return (
    <div className="dd-page">
      <AnimatedBackground diseaseDetected={result?.outcome === 'disease'} />
      <header className="dd-header">
        <button type="button" className="dd-header-back" onClick={() => navigate('/farmer')}>← Back</button>
        <h1 className="dd-header-title">Disease Detection</h1>
      </header>

      {result || failure ? (
        <div className="dd-dashboard">
          <aside className="dd-sidebar">
            {preview && <img src={preview} alt="The leaf you checked" className="dd-sidebar-img" />}
            {result?.weather && (
              <div>
                <p className="dd-sidebar-label">Weather in {result.weather.location}</p>
                <span className="dd-weather-chip">🌡️ {result.weather.temperature}°C</span>{' '}
                <span className="dd-weather-chip">💧 {result.weather.humidity}%</span>
              </div>
            )}
            <button type="button" className="dd-analyze-btn" onClick={() => back(keep)}>{keep ? 'Try again' : 'Check another leaf'}</button>
          </aside>
          <main className="dd-content">
            {failure && <Failure message={failure} />}
            {result && (result.message ? <NoAnswer result={result} /> : <Diagnosis result={result} onWeather={() => navigate('/weather')} />)}
          </main>
        </div>
      ) : (
        <div className="dd-upload-wrap">
          <div className="dd-upload-card">
            <h2 className="dd-upload-title">Check a leaf</h2>
            <p className="dd-upload-sub">1. Which crop is it?</p>
            <div className="dd-row" role="group" aria-label="Crop">
              {CROPS.map(([id, label]) => (
                <button type="button" key={id} aria-pressed={crop === id} onClick={() => setCrop(id)}
                  className={`dd-photo-button ${crop === id ? 'dd-chosen' : ''}`}>{label}</button>
              ))}
            </div>
            <p className="dd-upload-sub dd-step">2. Take a photo of one leaf</p>
            <div className="dd-upload-box">
              {preview
                ? <img src={preview} alt="Chosen leaf" className="dd-upload-preview" />
                : <div className="dd-upload-icon"><Leaf size={36} strokeWidth={1.5} /></div>}
              <div className="dd-row">
                <label className="dd-photo-button">
                  <Camera size={16} /> Take a photo
                  <input type="file" accept="image/*" capture="environment" onChange={choose} />
                </label>
                <label className="dd-photo-button">
                  <Upload size={16} /> Choose a photo
                  <input type="file" accept="image/*" onChange={choose} />
                </label>
              </div>
            </div>
            <ul className="dd-tips">{TIPS.map((tip) => <li key={tip}>{tip}</li>)}</ul>
            <button type="button" className="dd-analyze-btn" onClick={analyze} disabled={!image || !crop || loading}>
              {loading ? 'Checking…' : 'Check this leaf'}
            </button>
            <p className="dd-upload-hint">Your photo is used for this check and is not stored.</p>
          </div>
        </div>
      )}
    </div>
  );
}
