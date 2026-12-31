import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Beaker, Camera, Check, CircleHelp, Clock, CloudSun, Eye, Image as Picture, Leaf, ListChecks, MessageCircleQuestion, Phone,
  RotateCcw, ShieldCheck, TriangleAlert,
} from 'lucide-react';
import toast from 'react-hot-toast';
import { predictDisease, rateDiseaseScan } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { CropPicture } from '../components/Market';
import { Badge, Card, Choices, Note, Page, Tick } from '../components/ui';
import './DiseaseDetection.css';

const MAX_BYTES = 10 * 1024 * 1024;
const CROPS = [['tomato', 'Tomato'], ['potato', 'Potato'], ['corn', 'Corn'], ['pepper', 'Bell pepper']];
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

/** Numbered steps, signs to look for or ticks. */
function List({ items, sign: Sign }) {
  return (
    <ul className="ticks">
      {items.map((item, index) => <li key={item}>{Sign ? <Sign size={20} aria-hidden="true" /> : <b>{index + 1}</b>}<span>{item}</span></li>)}
    </ul>
  );
}

function Call({ line, note }) {
  return (
    <div className="dd-call">
      <a className="btn btn-call" href={`tel:${line.number.replace(/\D/g, '')}`}><Phone size={20} aria-hidden="true" /> {line.name}: {line.number}</a>
      <p className="muted">{line.hours}. {note}</p>
    </div>
  );
}

const PhotoHints = ({ problems }) => problems.length > 0 && <p className="muted">{problems.map((problem) => PROBLEMS[problem]).join(' ')}</p>;

function Expert({ line, sick, index }) {
  return (
    <Card icon={Phone} title="Ask a person" index={index}>
      <Call line={line} note={sick
        ? 'Tell them the crop, its age, what you see, how many plants are affected and what you have sprayed.'
        : 'Call if the plant looks ill.'} />
      <p>You can also take a fresh leaf to your Krishi Vigyan Kendra or agriculture officer.</p>
    </Card>
  );
}

function Feedback({ scanId, index }) {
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
    <Card icon={MessageCircleQuestion} title="Was this right?" index={index}>
      {sent ? <p role="status">Thank you. Your answer was saved.</p> : (
        <div className="actions dd-answers">
          {[['yes', 'Yes'], ['no', 'No'], ['unknown', "I don't know"]].map(([answer, label]) => (
            <button type="button" key={answer} className="btn" onClick={() => send(answer)}>{label}</button>
          ))}
        </div>
      )}
    </Card>
  );
}

function Treatment({ result, index }) {
  return (
    <Card icon={Beaker} title="Treatment" index={index}>
      <p>{result.treatment}</p>
      {result.products.length > 0 && (
        <>
          <ul className="dd-products">
            {result.products.map((product) => (
              <li key={product.name}><strong>{product.name}</strong> <a href={product.url} target="_blank" rel="noreferrer">list, page {product.page}</a></li>
            ))}
          </ul>
          <p className="muted">
            From the list of {result.list_date}. Approvals can change. The label on the pack decides, also for the amount and
            the waiting time before harvest.
          </p>
          <h3 className="dd-subtitle"><TriangleAlert size={20} aria-hidden="true" /> Before you use any chemical</h3>
          <List items={result.safety} />
          <Call line={result.poison_line} note="For poisoning. Go to a hospital first." />
        </>
      )}
    </Card>
  );
}

function Diagnosis({ result }) {
  const sick = result.outcome === 'disease';
  const likely = result.certainty === 'likely';
  const name = result.disease.split(' - ')[1];
  const { tested } = result;
  let headline = 'No disease seen in this photo';
  if (sick) headline = likely ? `Likely: ${name}` : `This may be ${name}`;

  return (
    <>
      <section className={sick ? 'card rise dd-result dd-sick' : 'card rise dd-result'} aria-live="polite">
        <Badge>{cropLabel(result.crop.toLowerCase())}</Badge>
        <div className="dd-headline">{!sick && <Tick />}<h2>{headline}</h2></div>
        {sick && result.urgency_text && (
          <p className={result.urgency === 'today' ? 'dd-urgency dd-today' : 'dd-urgency'}><Clock size={20} aria-hidden="true" /> {result.urgency_text}</p>
        )}
        {!sick && !likely && <p>The computer is not very sure about this photo.</p>}
        {result.note && <p>{result.note}</p>}
        <PhotoHints problems={result.photo_problems} />
        {result.explanation && <p>{result.explanation} <span className="muted">(Written by Gemini)</span></p>}
      </section>

      <Note tone="warn" title="A photo cannot prove a disease">
        <p>
          {result.disclaimer}
          {result.field_tested && tested && ` In our test with field photos, ${tested.right} of ${tested.photos} answers like this were right, when the right crop was chosen.`}
          {!result.field_tested && ' This result was not tested on field photos.'}
        </p>
      </Note>

      {sick && (
        <Card icon={Eye} title="Check these signs" index={1}>
          <List items={result.signs} sign={CircleHelp} />
          {result.alternatives.map((other) => (
            <div key={other.disease}>
              <h3 className="dd-subtitle">{other.signs.length ? `It could also be ${other.disease.split(' - ')[1]}` : 'The leaf could also be healthy'}</h3>
              <List items={other.signs} sign={CircleHelp} />
            </div>
          ))}
          {result.late_blight_possible && <p className="dd-urgency dd-today"><TriangleAlert size={20} aria-hidden="true" /> Late blight spreads fast. If these signs fit, ask an expert today.</p>}
        </Card>
      )}

      <Card icon={ListChecks} title={sick ? 'What to do now' : 'What to do next'} index={2}><List items={result.actions} /></Card>
      {sick && <Treatment result={result} index={3} />}
      <Card icon={ShieldCheck} title="How to prevent it" index={4}><List items={result.prevention} sign={Check} /></Card>
      <Expert line={result.helpline} sick={sick} index={5} />
      {sick && (
        <Card icon={CloudSun} title="The weather for this disease" index={6}>
          <p>This result is now on your weather page, together with the next dry hours.</p>
          <div className="actions"><Link className="btn" to="/weather">Open the weather page</Link></div>
        </Card>
      )}
      <Feedback scanId={result.scan_id} index={7} />
    </>
  );
}

function NoAnswer({ result }) {
  return (
    <>
      <section className="card rise dd-result" aria-live="polite">
        <Badge>No answer</Badge>
        <div className="dd-headline"><h2>{result.message}</h2></div>
        <PhotoHints problems={result.photo_problems} />
      </section>
      {result.outcome === 'unclear' && <Card icon={Camera} title="For a better photo" index={1}><List items={TIPS} sign={Check} /></Card>}
      <Expert line={result.helpline} index={2} />
    </>
  );
}

function Failure({ message }) {
  return (
    <>
      <Note tone="bad" title="The check did not work" role="alert"><p>{message}</p></Note>
      <Expert line={HELPLINE} index={1} />
    </>
  );
}

export default function DiseaseDetection() {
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

  if (result || failure) {
    return (
      <Page title="Check a leaf">
        <div className="dd-columns">
          <aside className="card dd-side">
            {preview && <img src={preview} alt="The leaf you checked" />}
            <div>
              {result?.weather && <p className="muted">{result.weather.location}: {Math.round(result.weather.temperature)}°, humidity {result.weather.humidity}%</p>}
              <button type="button" className="btn btn-main btn-wide" onClick={() => back(keep)}>
                <RotateCcw size={20} aria-hidden="true" /> {keep ? 'Try again' : 'Check another leaf'}
              </button>
            </div>
          </aside>
          <div className="stack">
            {failure && <Failure message={failure} />}
            {result && (result.message ? <NoAnswer result={result} /> : <Diagnosis result={result} />)}
          </div>
        </div>
      </Page>
    );
  }

  return (
    <Page title="Check a leaf" intro="Take a photo of a sick leaf. ALIP tells you what it may be and what to do." narrow>
      <div className="stack">
        <Card title="1. Which crop is it?">
          <Choices
            label="Crop" className="dd-crops" value={crop} onChange={setCrop} disabled={loading}
            items={CROPS.map(([id, label]) => ({ id, label, picture: <CropPicture crop={id} /> }))}
          />
        </Card>

        <Card title="2. Take a photo of one leaf" index={1}>
          <div className={loading ? 'dd-photo dd-scanning' : 'dd-photo'}>
            {preview
              ? <img src={preview} alt="The leaf you chose" />
              : <Leaf size={72} strokeWidth={1.25} aria-hidden="true" />}
          </div>
          {loading ? <p className="dd-status" role="status">Checking the leaf…</p> : (
            <div className="actions dd-photo-buttons">
              <label className={image ? 'btn btn-file' : 'btn btn-main btn-file'}>
                <Camera size={20} aria-hidden="true" /> {image ? 'New photo' : 'Take a photo'}
                <input type="file" accept="image/*" capture="environment" onChange={choose} />
              </label>
              <label className="btn btn-file">
                <Picture size={20} aria-hidden="true" /> Choose from phone
                <input type="file" accept="image/*" onChange={choose} />
              </label>
            </div>
          )}
          {!image && <div className="dd-tips"><List items={TIPS} sign={Check} /></div>}
        </Card>

        <div>
          <button type="button" className="btn btn-main btn-big btn-wide" onClick={analyze} disabled={!image || !crop || loading}>
            {loading ? 'Checking…' : 'Check this leaf'}
          </button>
          <p className="muted small dd-privacy">
            {!crop ? 'First choose the crop. ' : !image ? 'Now add a photo. ' : ''}Your photo is used for this check and is not stored.
          </p>
        </div>
      </div>
    </Page>
  );
}
