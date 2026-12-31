import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import {
  Bug, CalendarDays, Camera, ChartLine, Check, CircleCheck, CircleX, Clock, Droplets, Gauge, Info, MapPin,
  SprayCan, TriangleAlert, Wheat,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getErrorMessage, getWeatherDashboard, resolveDiseaseScan } from '../services/api';
import FieldScene from '../components/FieldScene';
import { CropPicture } from '../components/Market';
import { Badge, Bar, Card, CountUp, Empty, Failed, Later, LeavingList, LeavingRow, More, Note, Page, Skeleton, SkeletonCards, Tabs } from '../components/ui';
import useLoad from '../components/useLoad';
import { ANSWERS, WORK, formatDay, formatTime, formatWindow, hourInIndia, isNightHour, weatherIcon } from '../components/weather';
import './WeatherAdvisory.css';

// All scores and advice come from the server. This page only shows them.

const CROPS = { tomato: 'Tomato', potato: 'Potato', corn: 'Corn', pepper: 'Pepper and chilli' };
const cropName = (crop) => CROPS[crop] || crop;
const LEVELS = {
  good: { label: 'Good', tone: 'good', color: 'var(--good)' },
  warning: { label: 'Fair', tone: 'warn', color: '#c98a00' },
  critical: { label: 'Poor', tone: 'bad', color: 'var(--bad)' },
};
const SCORE_NAMES = {
  temperature: 'Temperature', humidity: 'Humidity', wind: 'Wind', rainfall: 'Rainfall',
  environmental_risk: 'Weather stress', field_conditions: 'Field conditions',
};
const RISKS = {
  LOW: { label: 'Low risk', tone: 'good' }, MEDIUM: { label: 'Medium risk', tone: 'warn' }, HIGH: { label: 'High risk', tone: 'bad' },
  CONFIRMED: { label: 'From your photo', tone: 'bad' },
};
const RATINGS = {
  optimal: { label: 'Good day', tone: 'good' }, moderate: { label: 'Mixed', tone: 'warn' }, poor: { label: 'Poor day', tone: 'bad' },
};

/* ── Now ────────────────────────────────────────────────── */

function Now({ data, night }) {
  const now = data.current;
  return (
    <section className="card wa-now rise" aria-label="Weather now">
      <div className={night ? 'wa-sky wa-night' : 'wa-sky'}>
        <FieldScene key={now.condition_group} weather={now.condition_group} night={night} />
        <div className="wa-sky-text">
          <p className="wa-temp">{Math.round(now.temperature)}°</p>
          <p className="wa-condition">{now.condition}</p>
          <p>Feels like {Math.round(now.feels_like)}°</p>
        </div>
      </div>
      <dl className="facts wa-now-facts">
        <div><dt>Rain today</dt><dd>{now.rain_today} mm</dd></div>
        <div><dt>Humidity</dt><dd>{now.humidity}%</dd></div>
        <div><dt>Wind</dt><dd>{Math.round(now.wind_speed)} km/h</dd></div>
      </dl>
    </section>
  );
}

function Work({ data }) {
  const harvest = data.best_harvest_window;
  return (
    <Card title="Work in the field now" icon={Check} index={1} className="wa-work">
      <ul className="rows">
        {Object.entries(data.operations).map(([name, work]) => {
          const { icon: Icon, label } = WORK[name] || { icon: Info, label: work.label };
          const answer = ANSWERS[work.status];
          return (
            <li key={name}>
              <div className="row">
                <span className="row-icon"><Icon size={24} aria-hidden="true" /></span>
                <div className="row-main"><strong>{label}</strong><span>{work.explanation}</span></div>
                <Badge tone={answer.tone} icon={answer.icon}>{answer.label}</Badge>
              </div>
            </li>
          );
        })}
      </ul>
      <dl className="wa-next">
        <div><dt><SprayCan size={18} aria-hidden="true" /> Next good time to spray</dt><dd>{formatWindow(data.best_spray_window)}</dd></div>
        <div><dt><Wheat size={18} aria-hidden="true" /> Dry days for harvesting</dt><dd>{harvest.available ? `${harvest.dry_days} days from ${formatDay(harvest.start_date)}` : harvest.reason}</dd></div>
      </dl>
    </Card>
  );
}

/* ── Next hours and days ────────────────────────────────── */

function NextHours({ slots }) {
  const isNow = (slot) => new Date(slot.start) <= Date.now() && Date.now() < new Date(slot.end);
  return (
    <Card title="Next 24 hours" icon={Clock} index={2}>
      <ol className="wa-hours" tabIndex={0} aria-label="Weather for the next 24 hours, in steps of 3 hours">
        {slots.slice(0, 8).map((slot) => {
          const Icon = weatherIcon(slot.condition_group, isNightHour(Number(slot.start.slice(11, 13))));
          return (
            <li key={slot.end} className={slot.spraying === 'safe' ? 'wa-can-spray' : ''}>
              <span className="small">{isNow(slot) ? 'Now' : formatTime(slot.start)}</span>
              <Icon size={28} strokeWidth={1.75} role="img" aria-label={slot.condition} />
              <strong>{Math.round(slot.temp)}°</strong>
              <span className="small number">{slot.rainfall > 0 ? `${slot.rainfall.toFixed(1)} mm` : 'dry'}</span>
              {slot.spraying === 'safe' && <span className="wa-spray"><SprayCan size={14} aria-hidden="true" /> Spray</span>}
            </li>
          );
        })}
      </ol>
      <p className="muted small">Each column covers the 3 hours from the time shown.</p>
    </Card>
  );
}

function NextDays({ days, rain }) {
  const low = Math.min(...days.map((day) => day.temp_min));
  const span = Math.max(...days.map((day) => day.temp_max)) - low || 1;
  return (
    <Card title="Next 5 days" icon={CalendarDays} index={2} action={<span className="muted number">{rain > 0 ? `${rain} mm of rain` : 'No rain'}</span>}>
      <ul className="wa-days">
        {days.map((day) => {
          const Icon = weatherIcon(day.condition_group);
          return (
            <li key={day.date}>
              <strong>{formatDay(day.date)}</strong>
              <Icon size={24} strokeWidth={1.75} role="img" aria-label={day.condition} />
              <span className="number">{day.rainfall > 0 ? `${day.rainfall.toFixed(1)} mm` : 'dry'}</span>
              <span className="wa-range number">
                {Math.round(day.temp_min)}°
                <span className="wa-range-line" aria-hidden="true">
                  <span style={{ left: `${((day.temp_min - low) / span) * 100}%`, right: `${100 - ((day.temp_max - low) / span) * 100}%` }} />
                </span>
                {Math.round(day.temp_max)}°
              </span>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}

/* ── Plan for a leaf that was checked ───────────────────── */

function LeafPlan({ plan, busy, onTreated }) {
  const [, disease] = plan.disease.split(' - ');
  return (
    <section className="card needs-you wa-plan">
      <div className="card-head">
        <h2><CropPicture crop={plan.crop} /> {cropName(plan.crop)}: {plan.certainty === 'likely' ? 'likely' : 'this may be'} {disease}</h2>
        {plan.threat_level === 'HIGH' && <Badge tone="bad" icon={TriangleAlert}>Weather helps it spread</Badge>}
      </div>
      <p className="muted">From your leaf photo of {formatDay(plan.created_at)}. {plan.weather_catalyst}</p>
      <dl className="wa-plan-steps">
        {[['Spraying', plan.spray_action], ['Watering', plan.irrigation_action], ['Field care', plan.cultural_action]].map(([name, text]) => (
          <div key={name}><dt>{name}</dt><dd>{text}</dd></div>
        ))}
      </dl>
      <div className="actions">
        <button type="button" className="btn btn-main" onClick={onTreated} disabled={busy}><Check size={20} aria-hidden="true" /> {busy ? 'Saving…' : 'I have treated it'}</button>
        <Link className="btn" to="/disease"><Camera size={20} aria-hidden="true" /> Check another leaf</Link>
      </div>
    </section>
  );
}

/* ── Tabs ───────────────────────────────────────────────── */

const Works = ({ icon: Icon, names, tone, word }) => names.length > 0 && (
  <p className={`wa-works wa-${tone}`}><Icon size={17} aria-hidden="true" /><span><span className="sr-only">{word}: </span>{names.map((name) => (name === 'Irrigation' ? 'Watering' : name)).join(', ')}</span></p>
);

function DayPlan({ days }) {
  return (
    <Card>
      <p className="wa-key">
        <span className="wa-good"><CircleCheck size={17} aria-hidden="true" /> suitable</span>
        <span className="wa-warn"><TriangleAlert size={17} aria-hidden="true" /> take care</span>
        <span className="wa-bad"><CircleX size={17} aria-hidden="true" /> avoid</span>
      </p>
      <table className="table table-cards wa-table">
        <thead><tr><th>Day</th><th>Morning</th><th>Afternoon</th><th>Evening</th></tr></thead>
        <tbody>
          {days.map((day) => (
            <tr key={day.date}>
              <td data-label="Day">
                <div><strong>{formatDay(day.date)}</strong> <span className="muted">{day.rainfall > 0 ? `${day.rainfall} mm of rain` : 'dry'}</span>
                  <Badge tone={RATINGS[day.day_rating].tone}>{RATINGS[day.day_rating].label}</Badge></div>
              </td>
              {['morning', 'afternoon', 'evening'].map((time) => {
                const plan = day.schedule[time];
                return (
                  <td key={time} data-label={time.charAt(0).toUpperCase() + time.slice(1)}>
                    {plan ? (
                      <div>
                        <Works icon={CircleCheck} names={plan.recommended} tone="good" word="Suitable" />
                        <Works icon={TriangleAlert} names={plan.caution} tone="warn" word="Take care" />
                        <Works icon={CircleX} names={plan.avoid} tone="bad" word="Avoid" />
                      </div>
                    ) : <span className="muted">No forecast</span>}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted small">Work is left out when the forecast does not reach far enough to judge it.</p>
    </Card>
  );
}

function DiseaseRisk({ risks }) {
  return (
    <>
      <p className="muted wa-tab-intro">Diseases that this weather helps. It does not mean that your crop has them.</p>
      <div className="cards">
        {Object.entries(risks).map(([crop, item], index) => {
          const risk = RISKS[item.risk] || { label: item.risk };
          return (
            <Card key={crop} index={index} title={<><CropPicture crop={crop} /> {cropName(crop)}</>} action={<Badge tone={risk.tone}>{risk.label}</Badge>}>
              {item.disease_watch && <p className="strong">{item.confirmed ? item.disease_watch.split(' - ').pop() : `Look for: ${item.disease_watch}`}</p>}
              <p className="muted">{item.reason}</p>
              <p>{item.action}</p>
            </Card>
          );
        })}
      </div>
    </>
  );
}

const loadCharts = () => import('../components/charts').then((charts) => charts.WeatherCharts);

function Charts({ slots }) {
  const points = slots.map((slot) => ({
    name: `${formatDay(slot.end)}, ${formatTime(slot.end)}`, day: formatDay(slot.end),
    temp: Math.round(slot.temp * 10) / 10, rain: Math.round(slot.rainfall * 10) / 10,
  }));
  return (
    <Card>
      <Later load={loadCharts} what="The charts" lines={8} points={points} />
      <More label="Show the numbers">
        <div className="table-wrap wa-numbers">
          <table className="table">
            <thead><tr><th>Until</th><th className="right">Temperature</th><th className="right">Rain</th></tr></thead>
            <tbody>{points.map((point) => <tr key={point.name}><td>{point.name}</td><td className="right">{point.temp} °C</td><td className="right">{point.rain} mm</td></tr>)}</tbody>
          </table>
        </div>
      </More>
    </Card>
  );
}

/* ── Side ───────────────────────────────────────────────── */

function Score({ data }) {
  const level = LEVELS[data.farm_score_status];
  return (
    <Card title="Weather score" icon={Gauge} index={4} action={<Badge tone={level.tone}>{level.label}</Badge>}>
      <p><span className="wa-score"><CountUp value={data.farm_score} /></span> of 100 for work in the field</p>
      <More label="How is it made up?">
        <ul className="wa-parts">
          {Object.entries(data.farm_score_breakdown).map(([name, part]) => (
            <li key={name}>
              <span><strong>{SCORE_NAMES[name]}</strong><span className="number">{part.score}</span></span>
              <Bar share={part.score / 100} color={LEVELS[part.status].color} />
              <span className="muted small">{part.detail}</span>
            </li>
          ))}
        </ul>
      </More>
    </Card>
  );
}

function SoilWater({ field }) {
  const more = field.water_balance_mm > 0;
  return (
    <Card title="Water in the soil" icon={Droplets} index={3}>
      <p className="strong">{more ? 'Gains' : 'Loses'} about {Math.abs(field.water_balance_mm)} mm in the next 24 hours</p>
      <p>{field.detail}</p>
      <p className="muted small">An estimate: {field.rain_24h_mm} mm of rain minus {field.evapotranspiration_mm} mm that dries up. The soil was not measured.</p>
    </Card>
  );
}

const TABS = [
  { id: 'plan', label: 'Plan by day', icon: CalendarDays },
  { id: 'disease', label: 'Disease risk', icon: Bug },
  { id: 'charts', label: 'Charts', icon: ChartLine },
];

/* ── Page ───────────────────────────────────────────────── */

export default function WeatherAdvisory() {
  const { user } = useAuth();
  const [place, setPlace] = useState(user.location?.trim() || '');
  const [draft, setDraft] = useState(place);
  const [tab, setTab] = useState('plan');
  const [busy, setBusy] = useState(null);
  const [treated, setTreated] = useState([]);
  const weather = useLoad(() => getWeatherDashboard(place), place || null);
  const { data } = weather;
  const night = isNightHour(hourInIndia());
  const plans = (data?.diagnosed_disease_action_plan || []).filter((plan) => !treated.includes(plan.scan_id));

  const changePlace = (event) => {
    event.preventDefault();
    const wanted = draft.trim();
    if (wanted === place) weather.reload();
    else setPlace(wanted);
  };

  const markTreated = async (scanId) => {
    setBusy(scanId);
    try {
      await resolveDiseaseScan(scanId);
      setTreated((before) => [...before, scanId]);
      toast.success('Saved. The plan is finished.');
    } catch (error) {
      toast.error(getErrorMessage(error, 'This could not be saved. Please try again.'));
    }
    setBusy(null);
  };

  const placeForm = (
    <form className="wa-place" onSubmit={changePlace} role="search">
      <MapPin size={20} aria-hidden="true" />
      <input value={draft} onChange={(event) => setDraft(event.target.value)} aria-label="City or district" placeholder="City or district" minLength={2} maxLength={100} required />
      <button className="btn btn-main" disabled={weather.loading}>Show</button>
    </form>
  );

  return (
    <Page
      title="Weather" actions={placeForm}
      intro={data ? `${data.location}. Updated ${formatDay(data.updated_at)}, ${formatTime(data.updated_at)}, from OpenWeatherMap.` : undefined}
    >
      {!place && <Card><Empty icon={MapPin} title="Where is your farm?"><p>Enter your city or district above to see the weather and the right time for work.</p></Empty></Card>}
      {weather.error && <Failed what="The weather" error={weather.error} onRetry={weather.reload} />}
      {place && !data && !weather.error && (
        <div className="columns"><div className="stack"><div className="card wa-waiting"><Skeleton lines={7} /></div></div><SkeletonCards count={2} className="stack" /></div>
      )}
      {data && (
        <>
          <div className="columns">
            <div className="stack">
              {data.alerts.map((alert) => (
                <Note key={alert.title} tone={alert.type === 'danger' ? 'bad' : 'warn'} title={alert.title} role="alert"><p>{alert.message} {alert.action}</p></Note>
              ))}
              <Now data={data} night={night} />
              <Work data={data} />
              <NextHours slots={data.hourly} />
              {data.ai_insights.length > 0 && (
                <Card title="What this weather means" icon={Info} index={3}>
                  <ul className="wa-meaning">{data.ai_insights.map((text) => <li key={text}>{text}</li>)}</ul>
                  {data.insights_source === 'gemini' && <p className="muted small">Wording by Gemini AI</p>}
                </Card>
              )}
            </div>
            <div className="stack">
              <LeavingList className="wa-plans">
                {plans.map((plan) => (
                  <LeavingRow key={plan.scan_id}><LeafPlan plan={plan} busy={busy === plan.scan_id} onTreated={() => markTreated(plan.scan_id)} /></LeavingRow>
                ))}
              </LeavingList>
              <NextDays days={data.forecast} rain={data.rain_total_mm} />
              <SoilWater field={data.field_conditions} />
              <Score data={data} />
            </div>
          </div>
          <div className="wa-tabs"><Tabs label="More about the weather" value={tab} onChange={setTab} items={TABS} /></div>
          {tab === 'plan' && <DayPlan days={data.weekly_calendar} />}
          {tab === 'disease' && <DiseaseRisk risks={data.crop_disease_risk} />}
          {tab === 'charts' && <Charts slots={data.hourly} />}
          <p className="muted small wa-guidance">{data.guidance_note}</p>
        </>
      )}
    </Page>
  );
}
