import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useAuth } from '../context/AuthContext';
import { getErrorMessage, getWeatherDashboard, resolveDiseaseScan } from '../services/api';
import './WeatherAdvisory.css';

// All scores and advice come from the backend. This screen only displays them.

const CROP_META = {
  tomato: { label: 'Tomato', icon: '🍅' },
  potato: { label: 'Potato', icon: '🥔' },
  corn:   { label: 'Corn', icon: '🌽' },
  pepper: { label: 'Pepper / Chilli', icon: '🌶️' },
};
const cropMeta = crop => CROP_META[crop] || { label: crop || 'Crop', icon: '🌱' };

const GLYPHS = { Clear: '☀️', Clouds: '⛅', Rain: '🌧️', Drizzle: '🌦️', Thunderstorm: '⛈️', Snow: '❄️' };
const weatherGlyph = group => GLYPHS[group] || '🌫️';
const WET_GROUPS = ['Rain', 'Drizzle', 'Thunderstorm'];
const isWet = now => Boolean(now) && (now.rainfall > 0 || WET_GROUPS.includes(now.condition_group));

const SCORE_LEVELS = {
  good:     { label: 'Good', color: '#34d399' },
  warning:  { label: 'Fair', color: '#fbbf24' },
  critical: { label: 'Poor', color: '#f87171' },
};
const SCORE_NAMES = {
  temperature: 'Temperature', humidity: 'Humidity', wind: 'Wind', rainfall: 'Rainfall',
  environmental_risk: 'Weather stress', field_conditions: 'Field conditions',
};
const STATUS = {
  safe:    { label: 'Safe', icon: '✓', style: 'safe' },
  warning: { label: 'Caution', icon: '!', style: 'warn' },
  unsafe:  { label: 'Unsafe', icon: '✕', style: 'unsafe' },
};

const INDIA = { timeZone: 'Asia/Kolkata' };
const formatTime = iso => new Date(iso).toLocaleTimeString('en-IN', { ...INDIA, hour: 'numeric', minute: '2-digit' });
const formatDay = iso => new Date(iso).toLocaleDateString('en-IN', { ...INDIA, weekday: 'short', day: 'numeric', month: 'short' });
const formatWindow = w => (w.available ? `${formatDay(w.start)}, ${formatTime(w.start)} – ${formatTime(w.end)}` : 'None in the next 48 hours');

function WeatherCanvas({ wx, isNightMode }) {
  const canvasRef = useRef(null);
  const wxRef = useRef(wx);
  const nightRef = useRef(isNightMode);

  useEffect(() => { wxRef.current = wx; }, [wx]);
  useEffect(() => { nightRef.current = isNightMode; }, [isNightMode]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let raf;

    const STARS = Array.from({ length: 130 }, () => ({
      x: Math.random(),
      y: Math.random() * 0.72,
      r: Math.random() * 1.5 + 0.5,
      phase: Math.random() * Math.PI * 2,
      speed: 0.015 + Math.random() * 0.025,
    }));

    const CLOUDS = Array.from({ length: 8 }, () => ({
      x: Math.random() * 1.4 - 0.2,
      y: 0.10 + Math.random() * 0.40,
      scale: 0.7 + Math.random() * 0.85,
      speed: 0.00014 + Math.random() * 0.00022,
      opacity: 0.30 + Math.random() * 0.30,
      puffs: Array.from({ length: 6 }, () => ({
        dx: (Math.random() - 0.5) * 120,
        dy: (Math.random() - 0.5) * 32,
        rx: 50 + Math.random() * 55,
        ry: 26 + Math.random() * 24,
      })),
    }));

    const RAIN_DROPS = Array.from({ length: 90 }, () => ({
      x: Math.random(),
      y: Math.random(),
      len: 12 + Math.random() * 18,
      speed: 0.018 + Math.random() * 0.022,
    }));

    const resize = () => {
      const parent = canvas.parentElement;
      if (!parent) return;
      const rect = parent.getBoundingClientRect();
      const dpr = window.devicePixelRatio || 1;
      canvas.width = rect.width * dpr;
      canvas.height = rect.height * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };

    const draw = () => {
      const parent = canvas.parentElement;
      if (!parent) return;
      const W = parent.clientWidth;
      const H = parent.clientHeight;
      const isRain = isWet(wxRef.current);
      const isNight = nightRef.current;

      ctx.clearRect(0, 0, W, H);

      // 1. Sky Gradient
      const skyGrad = ctx.createLinearGradient(0, 0, 0, H);
      if (isNight) {
        skyGrad.addColorStop(0, '#07101f');
        skyGrad.addColorStop(0.45, '#0b1b36');
        skyGrad.addColorStop(0.75, '#122b52');
        skyGrad.addColorStop(1, '#1a3a69');
      } else if (isRain) {
        skyGrad.addColorStop(0, '#0f1722');
        skyGrad.addColorStop(0.5, '#1c2838');
        skyGrad.addColorStop(1, '#27384d');
      } else {
        skyGrad.addColorStop(0, '#105caa');
        skyGrad.addColorStop(0.5, '#3b8ecc');
        skyGrad.addColorStop(0.85, '#7ec4ea');
        skyGrad.addColorStop(1, '#a6dbf7');
      }
      ctx.fillStyle = skyGrad;
      ctx.fillRect(0, 0, W, H);

      // 2. Stars (Night Sky)
      if (isNight) {
        STARS.forEach(s => {
          s.phase += s.speed;
          const alpha = 0.3 + 0.6 * Math.abs(Math.sin(s.phase));
          ctx.beginPath();
          ctx.arc(s.x * W, s.y * H, s.r, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(235, 245, 255, ${alpha})`;
          ctx.fill();
        });
      }

      // 3. Moon or Sun
      const bodyX = W * 0.22;
      const bodyY = H * 0.36;

      if (isNight) {
        // Moon Glow Halo (from Screenshot 2)
        const halo = ctx.createRadialGradient(bodyX, bodyY, 15, bodyX, bodyY, 90);
        halo.addColorStop(0, 'rgba(230, 240, 255, 0.42)');
        halo.addColorStop(0.4, 'rgba(190, 215, 255, 0.16)');
        halo.addColorStop(1, 'transparent');
        ctx.fillStyle = halo;
        ctx.beginPath();
        ctx.arc(bodyX, bodyY, 90, 0, Math.PI * 2);
        ctx.fill();

        // Moon Disc
        const moonGrad = ctx.createRadialGradient(bodyX - 8, bodyY - 8, 4, bodyX, bodyY, 28);
        moonGrad.addColorStop(0, '#ffffff');
        moonGrad.addColorStop(0.65, '#e4eaf5');
        moonGrad.addColorStop(1, '#cbd5e8');
        ctx.fillStyle = moonGrad;
        ctx.beginPath();
        ctx.arc(bodyX, bodyY, 28, 0, Math.PI * 2);
        ctx.fill();

        // Moon Craters
        ctx.fillStyle = 'rgba(150, 168, 198, 0.28)';
        ctx.beginPath();
        ctx.arc(bodyX - 8, bodyY - 6, 6, 0, Math.PI * 2);
        ctx.arc(bodyX + 7, bodyY + 5, 8, 0, Math.PI * 2);
        ctx.arc(bodyX - 4, bodyY + 12, 5, 0, Math.PI * 2);
        ctx.arc(bodyX + 9, bodyY - 10, 4, 0, Math.PI * 2);
        ctx.fill();
      } else {
        // Sun Body & Aura
        const sunHalo = ctx.createRadialGradient(bodyX, bodyY, 20, bodyX, bodyY, 120);
        sunHalo.addColorStop(0, 'rgba(255, 240, 160, 0.7)');
        sunHalo.addColorStop(0.5, 'rgba(255, 210, 90, 0.25)');
        sunHalo.addColorStop(1, 'transparent');
        ctx.fillStyle = sunHalo;
        ctx.beginPath();
        ctx.arc(bodyX, bodyY, 120, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = '#fff4a3';
        ctx.beginPath();
        ctx.arc(bodyX, bodyY, 32, 0, Math.PI * 2);
        ctx.fill();
      }

      // 4. Parallax Clouds Drifting
      CLOUDS.forEach(c => {
        c.x += c.speed;
        if (c.x > 1.25) c.x = -0.35;
        const cx = c.x * W;
        const cy = c.y * H;

        ctx.save();
        ctx.globalAlpha = c.opacity;
        ctx.fillStyle = isNight
          ? 'rgba(180, 205, 235, 0.42)'
          : isRain
          ? 'rgba(65, 80, 102, 0.72)'
          : 'rgba(255, 255, 255, 0.65)';

        c.puffs.forEach(p => {
          ctx.beginPath();
          ctx.ellipse(cx + p.dx * c.scale, cy + p.dy * c.scale, p.rx * c.scale, p.ry * c.scale, 0, 0, Math.PI * 2);
          ctx.fill();
        });
        ctx.restore();
      });

      // 5. Rain Drops (if wet)
      if (isRain) {
        ctx.strokeStyle = 'rgba(180, 215, 245, 0.45)';
        ctx.lineWidth = 1.2;
        RAIN_DROPS.forEach(r => {
          r.y += r.speed;
          r.x -= r.speed * 0.2;
          if (r.y > 1) { r.y = -0.05; r.x = Math.random(); }
          ctx.beginPath();
          ctx.moveTo(r.x * W, r.y * H);
          ctx.lineTo(r.x * W - 3, r.y * H + r.len);
          ctx.stroke();
        });
      }

      // 6. Rolling Farm Hills & Tree Silhouettes at Horizon
      const horizonY = H * 0.76;

      // Far Hill Ridge
      ctx.fillStyle = isNight ? '#081729' : '#1d5a2b';
      ctx.beginPath();
      ctx.moveTo(0, horizonY + 25);
      for (let x = 0; x < W + 40; x += 40) {
        ctx.lineTo(x, horizonY + 25 + Math.sin(x / 140) * 14);
      }
      ctx.lineTo(W, H); ctx.lineTo(0, H); ctx.closePath(); ctx.fill();

      // Near Hill Ridge
      ctx.fillStyle = isNight ? '#050f1d' : '#13401d';
      ctx.beginPath();
      ctx.moveTo(0, horizonY + 45);
      for (let x = 0; x < W + 35; x += 35) {
        ctx.lineTo(x, horizonY + 45 + Math.cos(x / 110) * 10);
      }
      ctx.lineTo(W, H); ctx.lineTo(0, H); ctx.closePath(); ctx.fill();

      // Tree Silhouettes (Pine and Oak clusters along the ridge)
      ctx.fillStyle = isNight ? '#040b17' : '#0e2b14';
      const treePositions = [0.05, 0.08, 0.12, 0.28, 0.31, 0.44, 0.62, 0.65, 0.68, 0.82, 0.85, 0.94];
      treePositions.forEach((pos, idx) => {
        const tx = pos * W;
        const ty = horizonY + 28 + Math.sin(tx / 140) * 12;
        const h = 24 + (idx % 3) * 8;

        if (idx % 2 === 0) {
          // Pine tree
          ctx.beginPath();
          ctx.moveTo(tx, ty - h);
          ctx.lineTo(tx - h * 0.35, ty);
          ctx.lineTo(tx + h * 0.35, ty);
          ctx.closePath();
          ctx.fill();
        } else {
          // Leafy rounded oak tree
          ctx.beginPath();
          ctx.arc(tx, ty - h * 0.6, h * 0.42, 0, Math.PI * 2);
          ctx.arc(tx - h * 0.22, ty - h * 0.4, h * 0.3, 0, Math.PI * 2);
          ctx.arc(tx + h * 0.22, ty - h * 0.4, h * 0.3, 0, Math.PI * 2);
          ctx.fill();
          ctx.fillRect(tx - 2, ty - h * 0.3, 4, h * 0.35);
        }
      });

      raf = requestAnimationFrame(draw);
    };

    resize();
    window.addEventListener('resize', resize);
    raf = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener('resize', resize);
    };
  }, []);

  return <canvas className="wa-sky-canvas" ref={canvasRef} aria-hidden="true" />;
}

// ─── Charts ────────────────────────────────────────────────────────────────
const AXIS = { tick: { fill: '#94a3b8', fontSize: 11 }, axisLine: false, tickLine: false };

function ChartTooltip({ active, payload, unit }) {
  if (!active || !payload?.length) return null;
  const point = payload[0].payload;
  return (
    <div className="wa-chart-tooltip">
      <strong>{payload[0].value} {unit}</strong>
      <span>{point.name}</span>
    </div>
  );
}

function ForecastCharts({ slots }) {
  const points = slots.map(slot => ({
    name: `${formatDay(slot.end)}, ${formatTime(slot.end)}`,
    temp: Math.round(slot.temp * 10) / 10,
    rain: Math.round(slot.rainfall * 10) / 10,
  }));
  // One label per day, at its first point
  const ticks = points
    .filter((point, i) => i === 0 || formatDay(slots[i].end) !== formatDay(slots[i - 1].end))
    .map(point => point.name);
  const xAxis = <XAxis dataKey="name" ticks={ticks} interval={0} {...AXIS} tickFormatter={name => name.split(',')[0]} />;
  const grid = <CartesianGrid vertical={false} stroke="rgba(255,255,255,0.08)" />;
  return (
    <div className="wa-navy-card wa-chart-card">
      <h3 className="wa-heading">Temperature (°C)</h3>
      <ResponsiveContainer width="100%" height={160}>
        <LineChart data={points} margin={{ top: 10, right: 8, left: -20, bottom: 0 }}>
          {grid}{xAxis}
          <YAxis {...AXIS} domain={['dataMin - 2', 'dataMax + 2']} allowDecimals={false} />
          <Tooltip content={<ChartTooltip unit="°C" />} cursor={{ stroke: '#94a3b8', strokeWidth: 1 }} />
          <Line dataKey="temp" type="linear" stroke="#e76624" strokeWidth={2} dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>

      <h3 className="wa-heading">Rain in each 3 hours (mm)</h3>
      <ResponsiveContainer width="100%" height={140}>
        <BarChart data={points} margin={{ top: 10, right: 8, left: -20, bottom: 0 }}>
          {grid}{xAxis}
          <YAxis {...AXIS} domain={[0, max => Math.max(2, Math.ceil(max))]} />
          <Tooltip content={<ChartTooltip unit="mm" />} cursor={{ fill: 'rgba(255,255,255,0.06)' }} />
          <Bar dataKey="rain" fill="#338ced" maxBarSize={24} radius={[4, 4, 0, 0]} isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

// ─── Cards ─────────────────────────────────────────────────────────────────
function StatusBadge({ status }) {
  const { label, icon, style } = STATUS[status];
  return <span className={`wa-status-badge badge-${style}`}>{icon} {label}</span>;
}

function Alerts({ items }) {
  if (!items.length) return null;
  return (
    <div className="wa-stack-gap" role="alert">
      {items.map(alert => (
        <div key={alert.title} className="wa-navy-card wa-warning-banner">
          <span aria-hidden="true">{alert.type === 'danger' ? '🚨' : '⚠️'}</span>
          <div>
            <h3 className="wa-heading">{alert.title}</h3>
            <p className="wa-text">{alert.message} {alert.action}</p>
          </div>
        </div>
      ))}
    </div>
  );
}

function HourlyCard({ slots }) {
  return (
    <div className="wa-hourly-card wa-navy-card">
      <div className="wa-card-header">
        <span className="wa-card-title">Next 24 hours</span>
        <span className="wa-muted">Time shows the end of each 3-hour period</span>
      </div>
      <div className="wa-hourly-scroll">
        {slots.slice(0, 8).map(slot => (
          <div key={slot.end} className={`wa-hourly-item ${slot.spraying === 'safe' ? 'spray-safe' : ''}`}>
            <span className="wa-hourly-time">{formatTime(slot.end)}</span>
            <span className="wa-hourly-glyph" title={slot.condition}>{weatherGlyph(slot.condition_group)}</span>
            <span className="wa-hourly-temp">{Math.round(slot.temp)}°</span>
            <span className="wa-hourly-rain">{slot.rainfall.toFixed(1)} mm</span>
            <span className="wa-hourly-rain">{slot.spraying === 'safe' ? 'Can spray' : ''}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function InfectionPlan({ plan, onTreated, busy, onScan }) {
  const meta = cropMeta(plan.crop);
  return (
    <div className="wa-navy-card wa-active-disease-alert">
      <div className="wa-ada-header">
        <div className="wa-ada-title-wrap">
          <span className="wa-ada-pulse-icon" aria-hidden="true">🚨</span>
          <div>
            <h3 className="wa-heading">{meta.icon} {meta.label}: {plan.disease.split(' - ').pop()}</h3>
            <p className="wa-ada-subtitle">
              From your leaf photo{plan.certainty && ` · ${plan.certainty === 'likely' ? 'likely' : 'possible'}, not confirmed`}
            </p>
          </div>
          <span className="wa-ada-badge">{plan.threat_level === 'HIGH' ? 'Weather helps it spread' : 'Lower weather risk'}</span>
        </div>
        <button className="wa-ada-resolve-btn" onClick={onTreated} disabled={busy}>
          {busy ? 'Updating…' : 'Mark as treated ✓'}
        </button>
      </div>
      <div className="wa-ada-catalyst-box"><p className="wa-ada-catalyst-text">{plan.weather_catalyst}</p></div>
      <div className="wa-ada-actions-grid">
        {[['Spraying', 'spray', plan.spray_action], ['Watering', 'irr', plan.irrigation_action], ['Field care', 'cult', plan.cultural_action]].map(([title, tag, text]) => (
          <div key={title} className="wa-ada-action-card">
            <div className={`wa-ada-action-tag tag-${tag}`}>{title}</div>
            <p className="wa-ada-action-desc">{text}</p>
          </div>
        ))}
      </div>
      <div className="wa-ada-footer">
        <button className="wa-ada-rescan-link" onClick={onScan}>Scan another leaf →</button>
      </div>
    </div>
  );
}

function ScoreCard({ data }) {
  const level = SCORE_LEVELS[data.farm_score_status];
  return (
    <div className="wa-navy-card wa-readiness-card">
      <div className="wa-readiness-top">
        <div className="wa-readiness-left">
          <div className="wa-leaf-badge">🍃</div>
          <div>
            <h3 className="wa-heading">Farm score</h3>
            <p className="wa-text" style={{ color: level.color }}>{level.label} weather for farm work</p>
          </div>
        </div>
        <div className="wa-arc-wrap">
          <svg className="wa-arc-svg" viewBox="0 0 80 80" aria-hidden="true">
            <circle cx="40" cy="40" r="32" stroke="rgba(255,255,255,0.08)" strokeWidth="6" fill="none" />
            <circle cx="40" cy="40" r="32" stroke={level.color} strokeWidth="6" fill="none"
              strokeLinecap="round" strokeDasharray={`${(data.farm_score / 100) * 201} 201`} />
          </svg>
          <span className="wa-arc-text">{data.farm_score}</span>
        </div>
      </div>
      <div className="wa-readiness-bars">
        {Object.entries(data.farm_score_breakdown).map(([name, part]) => (
          <div key={name} className="wa-sub-bar-box">
            <div className="wa-sub-bar-labels"><span>{SCORE_NAMES[name]}</span><span>{part.score}/100</span></div>
            <div className="wa-track">
              <div className="wa-fill" style={{ width: `${part.score}%`, background: SCORE_LEVELS[part.status].color }} />
            </div>
            <p className="wa-muted">{part.detail}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

function FieldCard({ field }) {
  const amount = `${field.water_balance_mm > 0 ? '+' : ''}${field.water_balance_mm} mm`;
  return (
    <div className="wa-navy-card wa-info-card">
      <h3 className="wa-heading">Soil water, next 24 hours (estimate)</h3>
      <p className="wa-figure">{amount}</p>
      <p className="wa-text">{field.detail}</p>
      <p className="wa-muted">
        Rain {field.rain_24h_mm} mm minus estimated evaporation {field.evapotranspiration_mm} mm. This is not a soil measurement.
      </p>
    </div>
  );
}

function OutlookCard({ data }) {
  const harvest = data.best_harvest_window;
  return (
    <div className="wa-navy-card wa-multiday-card">
      <div className="wa-card-header">
        <span className="wa-card-title">5-day forecast</span>
        <span className="wa-muted">{data.rain_total_mm} mm of rain in total</span>
      </div>
      <div className="wa-multiday-list">
        {data.forecast.map(day => (
          <div key={day.date} className="wa-multiday-row">
            <span className="wa-day-name">{formatDay(day.date)}</span>
            <span className="wa-day-glyph" title={day.condition}>{weatherGlyph(day.condition_group)}</span>
            <span className="wa-day-rain">{day.rainfall.toFixed(1)} mm</span>
            <span className="wa-day-temps">{Math.round(day.temp_min)}° / {Math.round(day.temp_max)}°</span>
          </div>
        ))}
      </div>
      <p className="wa-text">
        Dry days for harvesting: {harvest.available ? `${harvest.dry_days} days from ${formatDay(harvest.start_date)}` : harvest.reason}
      </p>
    </div>
  );
}

// ─── Tabs ──────────────────────────────────────────────────────────────────
function DiseaseTab({ risks, onScan }) {
  return (
    <div className="wa-stack-gap">
      <p className="wa-muted">What the weather favours today. It does not mean your crop has the disease.</p>
      <div className="wa-crops-grid">
        {Object.entries(risks).map(([crop, item]) => {
          const level = item.risk === 'CONFIRMED' ? 'high' : item.risk.toLowerCase();
          return (
            <div key={crop} className={`wa-navy-card wa-crop-card risk-${level}`}>
              <div>
                <div className="wa-crop-header">
                  <h4 className="wa-heading">{cropMeta(crop).icon} {cropMeta(crop).label}</h4>
                  <span className={`wa-risk-tag tag-${level}`}>{item.confirmed ? 'FROM YOUR PHOTO' : `${item.risk} RISK`}</span>
                </div>
                {item.disease_watch && <p className="wa-text">Watch for: {item.disease_watch}</p>}
                <p className="wa-muted">{item.reason}</p>
                <div className="wa-crop-action-box">{item.action}</div>
              </div>
              <button className="wa-scan-action-btn" onClick={onScan}>Scan a leaf →</button>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function OperationsTab({ data }) {
  return (
    <div className="wa-stack-gap">
      <div className="wa-navy-card wa-spray-hero">
        <div>
          <h3 className="wa-heading">Next safe time to spray</h3>
          <p className="wa-figure">{formatWindow(data.best_spray_window)}</p>
          <p className="wa-text">{data.best_spray_window.reason}</p>
        </div>
      </div>
      <p className="wa-muted">Conditions now:</p>
      {Object.entries(data.operations).map(([name, op]) => (
        <div key={name} className="wa-navy-card wa-op-row">
          <div>
            <h4 className="wa-heading">{op.label}</h4>
            <p className="wa-text">{op.explanation}</p>
          </div>
          <StatusBadge status={op.status} />
        </div>
      ))}
    </div>
  );
}

function CalendarTab({ days }) {
  return (
    <div className="wa-stack-gap">
      <p className="wa-muted">
        ✓ suitable, ! take care, ✕ avoid. Activities are left out when the forecast does not reach far enough to judge them.
      </p>
      {days.map(day => (
        <div key={day.date} className={`wa-navy-card wa-cal-card cal-${day.day_rating}`}>
          <div className="wa-cal-header">
            <span className="wa-heading">{formatDay(day.date)} · {weatherGlyph(day.condition_group)} {day.rainfall > 0 ? `${day.rainfall} mm` : 'Dry'}</span>
            <span className={`wa-rating-chip chip-${day.day_rating}`}>{{ optimal: 'Good', moderate: 'Mixed', poor: 'Poor' }[day.day_rating]}</span>
          </div>
          <div className="wa-cal-buckets">
            {Object.entries(day.schedule).map(([period, plan]) => (
              <div key={period} className="wa-bucket">
                <p className="wa-bucket-label">{period}</p>
                <div className="wa-bucket-tags">
                  {plan.recommended.map(name => <span key={name} className="tag-ok">✓ {name}</span>)}
                  {plan.caution.map(name => <span key={name} className="tag-caution">! {name}</span>)}
                  {plan.avoid.map(name => <span key={name} className="tag-avoid">✕ {name}</span>)}
                </div>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

function Message({ icon, title, text, children }) {
  return (
    <div className="wa-no-loc-overlay">
      <div className="wa-navy-card wa-no-loc-card" role="status">
        <span style={{ fontSize: 44 }} aria-hidden="true">{icon}</span>
        <h2 className="wa-heading">{title}</h2>
        <p className="wa-text">{text}</p>
        {children}
      </div>
    </div>
  );
}

const TABS = [
  { id: 'operations', label: '🚜 Farm work' },
  { id: 'calendar', label: '📅 Plan' },
  { id: 'disease', label: '🐛 Disease risk' },
  { id: 'charts', label: '📈 Charts' },
];

// ─── Page ──────────────────────────────────────────────────────────────────
export default function WeatherAdvisory() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [place, setPlace] = useState(user?.location || '');
  const [draft, setDraft] = useState(place);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('operations');
  const [busyScan, setBusyScan] = useState(null);
  const latestRequest = useRef(0);

  const load = useCallback(async () => {
    if (!place) return;
    const request = ++latestRequest.current;
    setLoading(true);
    setError('');
    try {
      const reply = await getWeatherDashboard(place);
      if (request === latestRequest.current) setData(reply.data);
    } catch (err) {
      if (request !== latestRequest.current) return;
      setData(null); // never leave old advice on the screen as if it were current
      setError(getErrorMessage(err, 'The weather could not be loaded. Please try again.'));
    }
    setLoading(false);
  }, [place]);

  useEffect(() => { load(); }, [load]);

  const hour = Number(new Intl.DateTimeFormat('en-GB', { ...INDIA, hour: 'numeric', hour12: false }).format(new Date()));
  const isNight = hour < 6 || hour >= 18;
  const openScan = () => navigate('/disease');

  const markTreated = async scanId => {
    setBusyScan(scanId);
    try {
      await resolveDiseaseScan(scanId);
      await load();
    } catch (err) {
      setError(getErrorMessage(err, 'The scan could not be updated. Please try again.'));
    }
    setBusyScan(null);
  };

  const changePlace = event => {
    event.preventDefault();
    if (draft.trim().length < 2) return;
    if (draft.trim() === place) load();
    else setPlace(draft.trim());
  };
  const placeForm = (
    <form className="wa-place-form" onSubmit={changePlace}>
      <input className="wa-place-input" value={draft} onChange={e => setDraft(e.target.value)}
        aria-label="City or district" placeholder="City or district" maxLength={100} />
      <button className="wa-nav-back-btn" type="submit" disabled={loading}>{loading ? 'Loading…' : 'Show weather'}</button>
    </form>
  );

  if (!data) {
    return (
      <div className="wa-page-root">
        <div className="wa-sky-hero"><WeatherCanvas wx={null} isNightMode={isNight} /></div>
        {loading && <Message icon="⏳" title="Loading the weather" text={place} />}
        {!loading && error && (
          <Message icon="⚠️" title="No weather data" text={error}>
            {placeForm}
            <button className="wa-nav-back-btn" onClick={() => navigate('/farmer')}>← Back</button>
          </Message>
        )}
        {!loading && !error && (
          <Message icon="📍" title="Where is your farm?" text="Enter your city or district to see weather advice.">{placeForm}</Message>
        )}
      </div>
    );
  }

  const now = data.current;
  const level = SCORE_LEVELS[data.farm_score_status];
  return (
    <div className="wa-page-root">
      <div className="wa-sky-hero">
        <WeatherCanvas key="loaded" wx={now} isNightMode={isNight} />
        <div className="wa-sky-content">
          <div className="wa-sky-topbar">
            <div>
              <h1 className="wa-loc-title">{data.location}</h1>
              <p className="wa-loc-sub">Updated {formatDay(data.updated_at)}, {formatTime(data.updated_at)} · OpenWeatherMap</p>
              {placeForm}
            </div>
            <button className="wa-nav-back-btn" onClick={() => navigate('/farmer')}>← Back</button>
          </div>
          <div className="wa-hero-center">
            <div className="wa-hero-temp">{Math.round(now.temperature)}°</div>
            <p className="wa-hero-cond">{now.condition}</p>
            <p className="wa-hero-meta">
              Feels like {Math.round(now.feels_like)}° · Humidity {now.humidity}% · Wind {Math.round(now.wind_speed)} km/h · Rain today {now.rain_today} mm
            </p>
            <p className="wa-hero-meta" style={{ color: level.color, fontWeight: 700 }}>Farm score: {data.farm_score} – {level.label}</p>
          </div>
          <div className="wa-hero-bottom-spacer" />
        </div>
      </div>

      <div className="wa-content-wrapper">
        {error && <p className="wa-navy-card wa-warning-banner" role="alert">{error}</p>}
        <Alerts items={data.alerts} />
        <HourlyCard slots={data.hourly} />

        {data.diagnosed_disease_action_plan.length > 0 && (
          <div className="wa-active-infection-section">
            {data.diagnosed_disease_action_plan.map(plan => (
              <InfectionPlan key={plan.scan_id} plan={plan} busy={busyScan === plan.scan_id}
                onTreated={() => markTreated(plan.scan_id)} onScan={openScan} />
            ))}
          </div>
        )}

        <div className="wa-main-grid">
          <div className="wa-grid-left">
            <ScoreCard data={data} />
            <FieldCard field={data.field_conditions} />
            <OutlookCard data={data} />
          </div>

          <div className="wa-grid-right">
            {data.ai_insights.length > 0 && (
              <div className="wa-navy-card wa-info-card">
                <h3 className="wa-heading">What this weather means</h3>
                <ul className="wa-text">{data.ai_insights.map(text => <li key={text}>{text}</li>)}</ul>
                {data.insights_source === 'gemini' && <p className="wa-muted">Wording by Gemini AI</p>}
              </div>
            )}
            <div className="wa-navy-card wa-tab-bar">
              <div className="wa-tab-buttons">
                {TABS.map(tab => (
                  <button key={tab.id} className={`wa-tab-pill ${activeTab === tab.id ? 'active' : ''}`}
                    aria-pressed={activeTab === tab.id} onClick={() => setActiveTab(tab.id)}>
                    {tab.label}
                  </button>
                ))}
              </div>
            </div>
            {activeTab === 'operations' && <OperationsTab data={data} />}
            {activeTab === 'calendar' && <CalendarTab days={data.weekly_calendar} />}
            {activeTab === 'disease' && <DiseaseTab risks={data.crop_disease_risk} onScan={openScan} />}
            {activeTab === 'charts' && <ForecastCharts slots={data.hourly} />}
          </div>
        </div>
        <p className="wa-muted">{data.guidance_note}</p>
      </div>
    </div>
  );
}
