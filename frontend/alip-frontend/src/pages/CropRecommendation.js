import React, { useState } from 'react';
import {
  ArrowDown, ArrowUp, CalendarDays, CloudRain, Coins, Droplets, FlaskConical, History, MapPin, Package, Scissors, Snowflake, Sprout, Sun, TriangleAlert,
} from 'lucide-react';
import { getCropRecommendation, getCropRecommendationManual, getCropRecommendationRegional, getErrorMessage } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { CropPicture, rupees } from '../components/Market';
import { AnswerArea, Badge, Bar, Card, Choices, Empty, Field, More, Note, Page, SkeletonCards, Tabs } from '../components/ui';
import './CropRecommendation.css';

const TABS = [
  { id: 'place', label: 'By place', icon: MapPin },
  { id: 'soil', label: 'Soil test', icon: FlaskConical },
  { id: 'history', label: 'History', icon: History },
];

const SEASONS = [
  { id: 'kharif', label: 'Kharif', hint: 'Jun to Nov', icon: CloudRain },
  { id: 'rabi', label: 'Rabi', hint: 'Nov to Apr', icon: Snowflake },
  { id: 'zaid', label: 'Zaid', hint: 'Apr to Jun', icon: Sun },
];
const seasonName = (id) => SEASONS.find((season) => season.id === id).label;

// The same months as on the server
function seasonNow() {
  const month = new Date().getMonth() + 1;
  if (month >= 6 && month <= 10) return 'kharif';
  return month === 4 || month === 5 ? 'zaid' : 'rabi';
}

// Limits of the server. A value that the model does not know well gives a notice with the result.
const SOIL = [
  { id: 'nitrogen', label: 'Nitrogen (N)', max: 1000, example: 50 },
  { id: 'phosphorous', label: 'Phosphorus (P)', max: 1000, example: 25 },
  { id: 'potassium', label: 'Potassium (K)', max: 1000, example: 30 },
  { id: 'ph', label: 'Soil pH', max: 14, example: 6.8 },
  { id: 'temperature', label: 'Temperature in °C', min: -10, max: 60, example: 28 },
  { id: 'humidity', label: 'Humidity in %', max: 100, example: 65 },
  { id: 'rainfall', label: 'Rainfall in mm', max: 12000, example: 100 },
];
const NO_VALUES = Object.fromEntries(SOIL.map(({ id }) => [id, '']));
const EXAMPLE = Object.fromEntries(SOIL.map(({ id, example }) => [id, String(example)]));

const NAMES = {
  rice: 'Paddy (rice)', chickpea: 'Chickpea (chana)', pigeonpeas: 'Pigeon pea (tur, arhar)', mungbean: 'Green gram (moong)',
  blackgram: 'Black gram (urad)', lentil: 'Lentil (masoor)', kidneybeans: 'Kidney beans (rajma)', mothbeans: 'Moth bean (matki)',
  jowar: 'Jowar (sorghum)', bajra: 'Bajra (pearl millet)', ragi: 'Ragi (finger millet)',
};
const nameOf = (crop) => NAMES[crop] || crop.charAt(0).toUpperCase() + crop.slice(1);

const UNITS = { temperature: ' °C', humidity: '%', rainfall: ' mm' };
const STRENGTH = { 'Very High': 'very strongly', High: 'strongly', Medium: 'somewhat', Low: 'a little' };
const SOIL_SOURCE = { manual: 'your values', exact: 'an estimate for this place', state: 'an estimate for the state', default: 'a general estimate' };

// How often a crop was a main crop in the district records
const BANDS = {
  high: { label: 'Usual here', tone: 'good' }, medium: { label: 'Sometimes grown here', tone: 'warn' }, low: { label: 'Rarely grown here' },
};

/* ── Result of the main model ───────────────────────────── */

const Fact = ({ icon: Icon, label, children }) => <div><dt><Icon size={16} aria-hidden="true" /> {label}</dt><dd>{children}</dd></div>;

/** What moved the model. It explains one crop only. */
function Why({ factors }) {
  return (
    <div className="crop-why">
      <h4>Why the model chose it</h4>
      <ul>
        {factors.map(({ feature, feature_key: key, raw_value: value, supports, impact }) => (
          <li key={key}>
            {supports ? <ArrowUp size={18} aria-hidden="true" /> : <ArrowDown size={18} aria-hidden="true" />}
            <span><strong>{feature}: {value}{UNITS[key]}</strong> speaks {supports ? 'for' : 'against'} it {STRENGTH[impact]}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Crop({ rec, factors, index }) {
  const facts = rec.agronomy;
  const supported = typeof facts.msp_per_qtl === 'number';
  return (
    <Card index={index} as="article">
      <div className="crop-head">
        <span className="crop-emoji" aria-hidden="true">{facts.emoji}</span>
        <div><h3>{nameOf(rec.crop)}</h3><p className="muted">{rec.description}</p></div>
      </div>
      {!rec.in_season && <Note tone="warn"><p>{rec.season_note}</p></Note>}
      <p className="crop-share"><span>Model probability</span><strong className="number">{Math.round(rec.confidence)}%</strong></p>
      <Bar share={rec.confidence / 100} />
      <dl className="facts crop-facts">
        <Fact icon={CalendarDays} label="Sow">{facts.sowing_months}</Fact>
        <Fact icon={Scissors} label="Harvest">{facts.harvest_months}</Fact>
        <Fact icon={Droplets} label="Water">{facts.water_need}</Fact>
        <Fact icon={Package} label="Usual yield">{facts.yield_qtl_per_acre}</Fact>
        <Fact icon={Coins} label={supported ? 'Government support price' : 'Price'}>{supported ? `${rupees(facts.msp_per_qtl)} per quintal` : 'No support price, sold at the market price'}</Fact>
      </dl>
      {factors && <Why factors={factors} />}
      <More label="How to grow it">
        <dl className="facts">
          <div><dt>Time to harvest</dt><dd>{facts.duration_days}</dd></div>
          <div><dt>Good temperature</dt><dd>{facts.ideal_temp}</dd></div>
          <div><dt>Good soil pH</dt><dd>{facts.ideal_ph}</dd></div>
          <div><dt>Demand</dt><dd>{facts.market_demand}</dd></div>
        </dl>
        <p className="crop-tip">{facts.tips}</p>
        <p className="crop-tip"><strong>Fertilizer:</strong> {facts.fertilizer_hint}</p>
      </More>
    </Card>
  );
}

function ValuesUsed({ data }) {
  const soil = data.soil_summary;
  const weather = data.weather_inputs;
  const live = data.weather_source === 'openweathermap';
  return (
    <Card title="Values used" index={4}>
      <p className="muted">
        Soil: {SOIL_SOURCE[data.soil_match]}{data.soil_match !== 'manual' && `, ${data.soil_type.toLowerCase()}`}.
        {data.weather_source !== 'manual' && ` Weather: ${live ? 'today, from OpenWeatherMap' : 'typical for the season'}.`}
      </p>
      <dl className="facts crop-values">
        <div><dt>Nitrogen</dt><dd>{soil.nitrogen}</dd></div>
        <div><dt>Phosphorus</dt><dd>{soil.phosphorous}</dd></div>
        <div><dt>Potassium</dt><dd>{soil.potassium}</dd></div>
        <div><dt>Soil pH</dt><dd>{soil.ph}</dd></div>
        <div><dt>Temperature</dt><dd>{weather.temperature} °C</dd></div>
        <div><dt>Humidity</dt><dd>{weather.humidity}%</dd></div>
        <div><dt>Rainfall</dt><dd>{weather.rainfall} mm</dd></div>
      </dl>
    </Card>
  );
}

/** Crops that grow in the chosen season come first. The order within each group is the model's. */
function MainResult({ data }) {
  const season = seasonName(data.season);
  const usual = data.recommendations.filter((rec) => rec.in_season);
  const other = data.recommendations.filter((rec) => !rec.in_season);
  const factorsFor = (rec) => (rec.crop === data.shap_explanation?.crop ? data.shap_explanation.top_factors : null);
  const where = data.input_mode === 'manual' ? 'your soil values' : data.location;
  return (
    <>
      <h2>{usual.length ? `${season} crops for ${where}` : `No clear ${season} crop for ${where}`}</h2>
      {data.notices.length > 0 && (
        <Note tone="warn" title="Please note"><ul className="crop-notices">{data.notices.map((text) => <li key={text}>{text}</li>)}</ul></Note>
      )}
      {usual.map((rec, index) => <Crop key={rec.crop} rec={rec} factors={factorsFor(rec)} index={index} />)}
      {other.length > 0 && <h2 className="crop-other">{usual.length ? 'These would also fit, but in another season' : 'These would fit, but in another season'}</h2>}
      {other.map((rec, index) => <Crop key={rec.crop} rec={rec} factors={factorsFor(rec)} index={usual.length + index} />)}
      <ValuesUsed data={data} />
      <p className="muted small">The probability says how sure the model is. It does not promise a harvest or a profit.</p>
    </>
  );
}

/* ── Result from the district records ───────────────────── */

function Band({ band }) {
  const { label, tone } = BANDS[band] || BANDS.low;
  return <Badge tone={tone}>{label}</Badge>;
}

function PastCrop({ rec, index }) {
  return (
    <Card index={index} as="article">
      <div className="crop-head">
        <span className="row-icon"><CropPicture crop={rec.crop} /></span>
        <div><h3>{rec.rank}. {nameOf(rec.crop)}</h3><p className="muted">{rec.history_note}</p></div>
        <Band band={rec.confidence_band} />
      </div>
      <Bar share={rec.prior_score} />
      {rec.guardrail_warnings.length > 0 && (
        <ul className="ticks crop-warnings">{rec.guardrail_warnings.map((text) => <li key={text}><TriangleAlert size={18} aria-hidden="true" /><span>{text}</span></li>)}</ul>
      )}
      <More label="What the model says">
        <ul className="crop-reasons">{rec.reasons.map((text) => <li key={text}>{text}</li>)}</ul>
      </More>
    </Card>
  );
}

function HistoryResult({ data }) {
  const { context, provenance } = data;
  const model = Math.round(provenance.hybrid_alpha * 100);
  return (
    <>
      <h2>{seasonName(data.season)} crops in {data.district}, {data.state}</h2>
      {data.abstain && <Note tone="warn" title="The records are not clear here"><p>{data.abstain_reason} Please ask your Krishi Vigyan Kendra.</p></Note>}
      {data.recommendations.map((rec, index) => <PastCrop key={rec.crop} rec={rec} index={index} />)}
      <Card title={`${seasonName(data.season)} in this district`} index={3}>
        <dl className="facts">
          <div><dt>Average temperature</dt><dd>{context.temp_mean.toFixed(1)} °C</dd></div>
          <div><dt>Rain in the season</dt><dd>{Math.round(context.rainfall_total)} mm</dd></div>
          <div><dt>Irrigated land</dt><dd>{Math.round(context.irrigated_share * 100)}%</dd></div>
          <div>
            <dt>Soil pH</dt>
            <dd>{context.soil_ph.toFixed(1)}{data.ph_source === 'farmer_measured' && <small>Your value. The average here is {context.regional_ph.toFixed(1)}</small>}</dd>
          </div>
        </dl>
      </Card>
      <Card index={4}>
        <More label={`All ${data.all_candidates.length} crops compared`}>
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Crop</th><th>Score</th><th>In the records</th></tr></thead>
              <tbody>
                {data.all_candidates.map((rec) => (
                  <tr key={rec.crop}>
                    <td>{nameOf(rec.crop)}{rec.excluded_reason && <span className="muted">Out of season</span>}</td>
                    <td className="crop-score">{rec.score.toFixed(2)}<Bar share={rec.score} /></td>
                    <td><Band band={rec.confidence_band} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="muted small">The score is {100 - model}% district records and {model}% model. It says nothing about yield or profit.</p>
        </More>
        <More label="Where does this come from?">
          <ul className="crop-reasons">{data.limits.map((text) => <li key={text}>{text}</li>)}</ul>
          <p className="muted small crop-tip">
            Crops: {provenance.crop_data.source}. Climate: {provenance.climate.source}, {provenance.climate.window}. Soil: {provenance.soil.source}.
            Irrigation: {provenance.irrigation.source}. Model: {provenance.model_version}.
          </p>
        </More>
      </Card>
    </>
  );
}

/* ── Page ───────────────────────────────────────────────── */

const HINTS = {
  place: {
    text: 'Choose the place and the season. ALIP compares 22 crops.', title: 'Which crop fits your place?',
    result: 'You will see when to sow and harvest, how much water it needs, and the usual yield and price.',
  },
  soil: {
    text: 'Enter the values from your soil test. The result then fits your own field better.', title: 'Do you have a soil test?',
    result: 'With your own values ALIP does not need an estimate for the region.',
  },
  history: {
    text: 'The usual field crops of a district, from government records up to 2014.', title: 'What do others grow here?',
    result: 'You will see how often each crop was a main crop in the district.',
  },
};

export default function CropRecommendation() {
  const { user } = useAuth();
  const [tab, setTab] = useState('place');
  const [place, setPlace] = useState(user.location?.trim() || '');
  const [season, setSeason] = useState(seasonNow);
  const [soil, setSoil] = useState(NO_VALUES);
  const [ph, setPh] = useState('');
  const [answers, setAnswers] = useState({});  // each tab keeps its own answer
  const [asking, setAsking] = useState(null);

  const seasons = tab === 'history' ? SEASONS.slice(0, 2) : SEASONS;
  const seasonHere = seasons.some(({ id }) => id === season) ? season : 'kharif';
  const answer = answers[tab];

  const request = () => {
    if (tab === 'place') return getCropRecommendation({ location: place.trim(), season });
    if (tab === 'history') return getCropRecommendationRegional({ location: place.trim(), season: seasonHere, measured_ph: ph === '' ? null : Number(ph) });
    return getCropRecommendationManual({ ...Object.fromEntries(Object.entries(soil).map(([id, value]) => [id, Number(value)])), season });
  };

  const ask = async (event) => {
    event.preventDefault();
    setAsking(tab);
    setAnswers((before) => ({ ...before, [tab]: null }));
    let reply;
    try {
      reply = { data: (await request()).data };
    } catch (error) {
      reply = { error: getErrorMessage(error, 'Please check your connection and try again.') };
    }
    setAnswers((before) => ({ ...before, [tab]: reply }));
    setAsking(null);
  };

  const content = () => {
    if (asking === tab) return <><p className="strong">Comparing the crops…</p><SkeletonCards count={2} lines={6} className="stack" /></>;
    if (answer?.error) {
      return (
        <Note tone="bad" title="There is no result" role="alert">
          <p>{answer.error}</p>
          {tab === 'history' && <p>The records cover Andhra Pradesh, Telangana, Karnataka, Maharashtra, Punjab, Uttar Pradesh, Bihar and West Bengal. For other places use “By place”.</p>}
        </Note>
      );
    }
    if (answer?.data) return tab === 'history' ? <HistoryResult data={answer.data} /> : <MainResult data={answer.data} />;
    return <div className="card crop-start"><Empty icon={Sprout} title={HINTS[tab].title}><p>{HINTS[tab].result}</p></Empty></div>;
  };

  return (
    <Page title="Which crop to grow" intro={HINTS[tab].text}>
      <Tabs label="Method" value={tab} onChange={setTab} items={TABS} />
      <div className="crop-columns">
        <form className="card form" onSubmit={ask}>
          {tab !== 'soil' && (
            <Field label={tab === 'history' ? 'District' : 'City, district or state'}>
              <input required minLength={2} maxLength={100} value={place} onChange={(event) => setPlace(event.target.value)} />
            </Field>
          )}
          {tab === 'soil' && (
            <div>
              <div className="fields crop-soil">
                {SOIL.map(({ id, label, min = 0, max, example }) => (
                  <Field key={id} label={label}>
                    <input
                      required type="number" inputMode="decimal" min={min} max={max} step="any" placeholder={`e.g. ${example}`}
                      value={soil[id]} onChange={(event) => setSoil({ ...soil, [id]: event.target.value })}
                    />
                  </Field>
                ))}
              </div>
              <button type="button" className="btn crop-example" onClick={() => setSoil(EXAMPLE)}>Fill in example values</button>
              <p className="muted small crop-tip">N, P and K follow the scale of the training data, which has no stated unit. Values in kg/ha from a Soil Health Card may not be comparable.</p>
            </div>
          )}
          <div className="field">
            Season
            <Choices label="Season" className="crop-seasons" value={seasonHere} onChange={setSeason} items={seasons} />
          </div>
          {tab === 'history' && (
            <Field label="Soil pH from your own test (optional)" hint="It is used instead of the average for the state.">
              <input type="number" inputMode="decimal" min="3" max="10" step="any" value={ph} onChange={(event) => setPh(event.target.value)} />
            </Field>
          )}
          <button className="btn btn-main btn-big" disabled={asking !== null}>{asking === tab ? 'Comparing…' : 'Show the crops'}</button>
          {tab === 'place' && <p className="muted small">Soil and rainfall are estimates for your region. Temperature and humidity come from today's weather when it is available.</p>}
        </form>
        <AnswerArea waiting={asking !== null} className="stack crop-results">{content()}</AnswerArea>
      </div>
    </Page>
  );
}
