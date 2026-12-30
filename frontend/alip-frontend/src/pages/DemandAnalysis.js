import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import toast from 'react-hot-toast';
import { createShipment, getErrorMessage, getFullDemandAnalysis, getMyStock } from '../services/api';
import { CropOptions, RegionOptions, kg, pricePerKg, rupees, useMarketLists } from '../components/Market';
import './DemandAnalysis.css';

const TRUCKS = [
  { value: 'small', label: 'Small: ₹25/km, up to 3 tonnes' },
  { value: 'medium', label: 'Medium: ₹35/km, up to 10 tonnes' },
  { value: 'large', label: 'Large: ₹50/km, up to 25 tonnes' },
];

const FACTORS = {
  demand_gap: 'Demand gap', reliability: 'Broker reliability', price_advantage: 'Price', transport: 'Transport',
  storage: 'Storage', weather: 'Weather', saturation: 'Free market space',
};

const TRENDS = { unknown: 'not enough data yet' };

const scoreColor = (score) => (score >= 65 ? '#22c55e' : score >= 40 ? '#f59e0b' : '#f87171');

const signedRupees = (value) => `${value < 0 ? '−' : '+'}${rupees(Math.abs(value))}`;

function ScoreBar({ score }) {
  return (
    <div className="da-score-bar-wrap">
      <div className="da-score-bar-bg">
        <div className="da-score-bar-fill" style={{ width: `${score}%`, background: scoreColor(score) }} />
      </div>
      <span className="da-score-num">{score}</span>
    </div>
  );
}

function Fact({ label, children, note }) {
  return (
    <div className="da-fact">
      <span className="da-fact-label">{label}</span>
      <strong>{children}</strong>
      {note && <small>{note}</small>}
    </div>
  );
}

function Destination({ place, rank, canShip, onShip }) {
  const { money, price, weather } = place;
  return (
    <article className="da-dest">
      <div className="da-dest-head">
        <span className="da-dest-rank">{rank}</span>
        <div className="da-dest-name">
          <h4>{place.region}</h4>
          <span>{place.state} · {Math.round(place.distance_km)} km straight-line</span>
          {money.profit <= 0 && <strong className="da-loss">Not profitable at today's prices</strong>}
        </div>
        <div className="da-dest-score">
          <strong style={{ color: scoreColor(place.score) }}>{place.score}<small>/100</small></strong>
          <span className="da-stars" aria-label={`${place.stars} of 5 stars`}>
            {'★'.repeat(place.stars)}{'☆'.repeat(5 - place.stars)}
          </span>
        </div>
      </div>

      <div className="da-facts">
        <Fact label="Send up to">{kg(place.quantity_kg)}</Fact>
        <Fact label="Price there" note={price.source}>{pricePerKg(price.price_per_kg)}</Fact>
        <Fact label="Profit against selling at home" note={`after ${rupees(money.transport)} for transport`}>
          <span className={money.profit > 0 ? 'da-good' : 'da-bad'}>{signedRupees(money.profit)}</span>
        </Fact>
        <Fact label="ROI" note="profit for each ₹1 of transport">
          <span className={money.roi > 0 ? 'da-good' : 'da-bad'}>{money.roi}</span>
        </Fact>
        {money.profit_after_purchase != null && (
          <Fact label="Profit on what you paid" note="after transport">
            <span className={money.profit_after_purchase > 0 ? 'da-good' : 'da-bad'}>
              {signedRupees(money.profit_after_purchase)}
            </span>
          </Fact>
        )}
        <Fact label="Saturation" note={place.has_listings ? 'from ALIP listings' : 'no listings there yet'}>
          <span className={`da-status ${place.saturation.toLowerCase()}`}>{place.saturation}</span>
        </Fact>
        <Fact label="Weather risk" note={weather.timing}>
          <span className={`da-status ${weather.level.toLowerCase()}`}>{weather.level}</span>
        </Fact>
      </div>

      <details className="da-why">
        <summary>Why this score?</summary>
        {place.factors.map((factor) => (
          <div key={factor.name} className="da-factor">
            <span>{FACTORS[factor.name]} <small>{Math.round(factor.weight * 100)}%</small></span>
            <ScoreBar score={Math.round(factor.score)} />
            <p>{factor.reason}</p>
          </div>
        ))}
      </details>

      <button type="button" className="da-ship-btn" disabled={!canShip} onClick={onShip}>🚚 Send a shipment here</button>
    </article>
  );
}

function ShipmentDialog({ place, stock, result, onClose }) {
  const navigate = useNavigate();
  const most = Math.min(stock.remaining_kg, place.room_kg);
  const [form, setForm] = useState({
    quantity_kg: String(Math.min(most, place.quantity_kg)),
    receiver_id: place.brokers[0]?.id || '',
    price_per_kg: String(place.price.price_per_kg),
    truck_type: result.truck_type,
    notes: '',
  });
  const [sending, setSending] = useState(false);
  const change = (name) => (event) => {
    const { value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  };

  useEffect(() => {
    const close = (event) => event.key === 'Escape' && onClose();
    window.addEventListener('keydown', close);
    return () => window.removeEventListener('keydown', close);
  }, [onClose]);

  const submit = async (event) => {
    event.preventDefault();
    setSending(true);
    try {
      await createShipment({
        ...form, listing_id: stock.listing_id, destination_region: place.region,
        price_per_kg: form.receiver_id ? form.price_per_kg : '',
      });
      toast.success('Shipment created');
      navigate('/shipments');
    } catch (error) {
      toast.error(getErrorMessage(error, 'The shipment could not be created'));
      setSending(false);
    }
  };

  return (
    <div className="da-modal-overlay" onClick={() => !sending && onClose()}>
      <form className="da-modal" role="dialog" aria-modal="true" aria-label="New shipment"
        onClick={(event) => event.stopPropagation()} onSubmit={submit}>
        <h3>🚚 {result.crop_label}: {result.region} → {place.region}</h3>
        <div className="da-input-group">
          <label htmlFor="ship-quantity">Quantity in kg (you have {kg(stock.remaining_kg)})</label>
          <input id="ship-quantity" type="number" min="1" max={stock.remaining_kg} step="any" required autoFocus
            value={form.quantity_kg} onChange={change('quantity_kg')} />
          {Number(form.quantity_kg) > place.room_kg && (
            <small className="da-bad">This is more than {place.region} can take ({kg(place.room_kg)}).</small>
          )}
        </div>
        <div className="da-input-group">
          <label htmlFor="ship-receiver">Receiving broker</label>
          <select id="ship-receiver" value={form.receiver_id} onChange={change('receiver_id')}>
            {place.brokers.map((broker) => (
              <option key={broker.id} value={broker.id}>
                {broker.name} (reliability {Math.round(broker.reliability)}{broker.is_new ? ', new' : ''})
              </option>
            ))}
            <option value="">None, I have my own buyer</option>
          </select>
          <small>
            {form.receiver_id ? 'This broker has to accept before you can send the truck.'
              : place.brokers.length ? 'You confirm the arrival yourself.' : `No other broker is registered in ${place.region}.`}
          </small>
        </div>
        {form.receiver_id && (
          <div className="da-input-group">
            <label htmlFor="ship-price">Price you ask per kg (₹)</label>
            <input id="ship-price" type="number" min="0" step="any" value={form.price_per_kg} onChange={change('price_per_kg')} />
          </div>
        )}
        <div className="da-input-group">
          <label htmlFor="ship-truck">Truck</label>
          <select id="ship-truck" value={form.truck_type} onChange={change('truck_type')}>
            {TRUCKS.map((truck) => <option key={truck.value} value={truck.value}>{truck.label}</option>)}
          </select>
        </div>
        <div className="da-input-group">
          <label htmlFor="ship-notes">Note</label>
          <input id="ship-notes" maxLength={300} value={form.notes} onChange={change('notes')} placeholder="Optional" />
        </div>
        <div className="da-modal-actions">
          <button type="button" className="da-modal-cancel" onClick={onClose} disabled={sending}>Close</button>
          <button className="da-modal-confirm" disabled={sending}>{sending ? 'Creating...' : 'Create shipment'}</button>
        </div>
      </form>
    </div>
  );
}

function Results({ result, stock, onShip }) {
  const { source, urgency, price_trajectory: path, seasonal_context: season, allocation, excluded } = result;
  const near = excluded.filter((place) => !place.too_far);
  const far = excluded.length - near.length;
  const { need } = source;
  const chart = path.day_prices.map((price, number) => ({ day: number ? `Day ${number}` : 'Today', price }));
  return (
    <>
      <div className={`da-panel da-summary ${source.oversupplied ? 'da-summary-warn' : ''}`}>
        <strong>{source.oversupplied ? '⚠️ Oversupply' : '✅ No oversupply'}</strong>
        <p>{result.message}</p>
      </div>

      <div className="da-metrics">
        <div className="da-metric-card">
          <div className="da-metric-label">Supply against need</div>
          <div className="da-metric-value">{source.oversupply_ratio}×</div>
          <div className="da-metric-sub">
            {kg(source.supply_kg)} on offer: yours {kg(source.quantity_kg)}, other listings {kg(source.other_listings_kg)}
          </div>
          <div className="da-metric-sub">Expected need: {kg(source.threshold_kg)} a day</div>
        </div>
        <div className="da-metric-card">
          <div className="da-metric-label">Urgency</div>
          <div className="da-metric-value">{urgency.score}/10</div>
          <span className={`da-urgency-tag ${urgency.label.toLowerCase()}`}>{urgency.label}</span>
          <div className="da-metric-sub">{urgency.reasoning}</div>
        </div>
        <div className="da-metric-card">
          <div className="da-metric-label">Unusual supply (Z-score)</div>
          <div className="da-metric-value">{source.z.z_score == null ? '–' : source.z.z_score.toFixed(1)}</div>
          <div className="da-metric-sub">{source.z.interpretation}</div>
          <div className="da-metric-sub">Trend: {TRENDS[source.trend] || source.trend.replace('_', ' ')}</div>
        </div>
        <div className="da-metric-card">
          <div className="da-metric-label">Price at home</div>
          <div className="da-metric-value">{pricePerKg(result.source_price.price_per_kg)}</div>
          <div className="da-metric-sub">{result.source_price.source}</div>
        </div>
      </div>

      <details className="da-panel da-why da-need">
        <summary>How is the expected need calculated? ({need.quality === 'rough' ? 'rough estimate' : 'estimate'})</summary>
        <p>
          About {need.population.toLocaleString('en-IN')} people, each using about {need.kg_per_person_month.toFixed(2)} kg
          a month, need roughly {kg(need.daily_need_kg)} a day. ALIP assumes that {Math.round(need.alip_share * 100)}% of
          this is bought here: {kg(source.threshold_kg)}. This is an estimate, not a measurement.
        </p>
        {need.sources.map((text) => <p key={text}>Source: {text}</p>)}
      </details>

      <section>
        <h2 className="da-section">Where to send it</h2>
        {!stock && result.destinations.length > 0 && (
          <p className="da-hint">To create a shipment, choose a crop you have bought at the top of the page.</p>
        )}
        {result.destinations.length === 0 && <div className="da-panel">No region within 500 km is suitable right now.</div>}
        <div className="da-dests">
          {result.destinations.map((place, index) => (
            <Destination key={place.region} place={place} rank={index + 1} canShip={Boolean(stock)} onShip={() => onShip(place)} />
          ))}
        </div>
        {excluded.length > 0 && (
          <div className="da-excluded">
            <strong>Left out</strong>
            <ul>
              {near.map((place) => <li key={place.region}>{place.region}: {place.reason}</li>)}
              {far > 0 && <li>{far} regions that are more than 500 km away</li>}
            </ul>
          </div>
        )}
      </section>

      {allocation.plan.length > 0 && (
        <div className="da-panel da-plan">
          <h3>Suggested plan</h3>
          <ul>
            {allocation.plan.map((row) => (
              <li key={row.region}>{kg(row.quantity_kg)} to {row.region}: {signedRupees(row.profit)} against selling at home today</li>
            ))}
            {allocation.not_placed_kg > 0 && <li>{kg(allocation.not_placed_kg)} has no profitable place among these regions</li>}
          </ul>
          <p>
            Compared with waiting {allocation.wait_days} days and selling at the projected price at home, this plan
            is worth {signedRupees(allocation.gain_over_waiting)}.
          </p>
        </div>
      )}

      <div className="da-panels">
        <div className="da-panel">
          <div className="da-panel-head"><h3>Price projection at home, ₹ per kg</h3></div>
          <div className="da-chart-wrap">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chart} margin={{ left: -16, right: 28, top: 8 }}>
                <CartesianGrid vertical={false} stroke="rgba(255,255,255,0.08)" />
                <XAxis dataKey="day" tick={{ fill: '#94a3b8', fontSize: 12 }} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 12 }} />
                <Tooltip formatter={(value) => [`₹${value}`, 'Projected price']}
                  contentStyle={{ background: '#0f172a', border: '1px solid rgba(255,255,255,0.2)', color: '#e2e8f0' }} />
                <Area type="monotone" dataKey="price" stroke="#60a5fa" strokeWidth={2} fill="#60a5fa" fillOpacity={0.12} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <div className="da-trajectory-rec">{path.recommendation}</div>
          <p className="da-hint">A projection from a rule with assumed price effects, not a forecast.</p>
        </div>
        <div className="da-panel">
          <div className="da-panel-head"><h3>Season: {season.month_name}</h3></div>
          <p className="da-seasonal-text">{season.reasoning}</p>
          <div className="da-seasonal-rec">{season.recommendation}</div>
          <p className="da-hint">{season.note}</p>
        </div>
      </div>
    </>
  );
}

const EMPTY = { listing: '', region: '', crop: '', quantity: '', bought: '', truck: 'medium' };

export default function DemandAnalysis() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const lists = useMarketLists();
  const [stock, setStock] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [analysis, setAnalysis] = useState(null);   // { result, stock }
  const [loading, setLoading] = useState(false);
  const [target, setTarget] = useState(null);

  const choose = (item) => setForm((current) => (item ? {
    ...current, listing: item.listing_id, region: item.region, crop: item.crop,
    quantity: String(item.remaining_kg), bought: item.price_per_kg ? String(item.price_per_kg) : '',
  } : { ...EMPTY, truck: current.truck }));

  const wanted = params.get('listing');
  useEffect(() => {
    let active = true;
    getMyStock()
      .then(({ data }) => {
        if (!active) return;
        setStock(data.stock);
        const item = data.stock.find((entry) => entry.listing_id === wanted);
        if (item) choose(item);
      })
      .catch((error) => active && toast.error(getErrorMessage(error, 'Could not load the crops you have bought')));
    return () => { active = false; };
  }, [wanted]);

  const change = (name) => (event) => {
    const { value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  };

  const analyze = async (event) => {
    event.preventDefault();
    setLoading(true);
    setAnalysis(null);
    try {
      const { data } = await getFullDemandAnalysis(form.region, form.crop, form.quantity, {
        truck_type: form.truck, ...(form.bought && { bought_at: form.bought }),
      });
      setAnalysis({ result: data, stock: stock.find((item) => item.listing_id === form.listing) || null });
    } catch (error) {
      toast.error(getErrorMessage(error, 'The analysis did not work. Please try again.'));
    }
    setLoading(false);
  };

  const crops = lists.crops.filter((crop) => crop !== 'sugarcane');  // sold to mills, not on ALIP
  const fixed = Boolean(form.listing);

  return (
    <div className="da-page">
      <div className="da-header">
        <button type="button" className="da-back" onClick={() => navigate('/broker')}>← Back</button>
        <h1>📊 Demand Analysis</h1>
        <button type="button" className="da-back da-header-right" onClick={() => navigate('/shipments')}>🚚 My shipments</button>
      </div>

      <div className="da-body">
        <form className="da-input-card" onSubmit={analyze}>
          <h2>Find the best market for a crop</h2>
          <div className="da-input-row">
            <div className="da-input-group da-wide">
              <label htmlFor="da-stock">Crop</label>
              <select id="da-stock" value={form.listing}
                onChange={(event) => choose(stock.find((item) => item.listing_id === event.target.value))}>
                <option value="">Enter the details myself (no shipment)</option>
                {stock.map((item) => (
                  <option key={item.listing_id} value={item.listing_id}>
                    Bought: {kg(item.remaining_kg)} of {item.crop_label} in {item.region}, from {item.farmer_name}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="da-input-row">
            <div className="da-input-group">
              <label htmlFor="da-region">Region</label>
              <select id="da-region" required disabled={fixed} value={form.region} onChange={change('region')}>
                <option value="">Select region</option><RegionOptions states={lists.states} />
              </select>
            </div>
            <div className="da-input-group">
              <label htmlFor="da-crop">Crop type</label>
              <select id="da-crop" required disabled={fixed} value={form.crop} onChange={change('crop')}>
                <option value="">Select crop</option><CropOptions crops={crops} labels={lists.labels} />
              </select>
            </div>
            <div className="da-input-group">
              <label htmlFor="da-quantity">Your quantity (kg)</label>
              <input id="da-quantity" type="number" min="1" max="500000" step="any" required
                value={form.quantity} onChange={change('quantity')} placeholder="For example 5000" />
            </div>
            <div className="da-input-group">
              <label htmlFor="da-bought">Price you paid (₹/kg)</label>
              <input id="da-bought" type="number" min="0" step="any" value={form.bought} onChange={change('bought')} placeholder="Optional" />
            </div>
            <div className="da-input-group">
              <label htmlFor="da-truck">Truck</label>
              <select id="da-truck" value={form.truck} onChange={change('truck')}>
                {TRUCKS.map((truck) => <option key={truck.value} value={truck.value}>{truck.label}</option>)}
              </select>
            </div>
            <button className="da-analyze-btn" disabled={loading}>{loading ? 'Analyzing...' : '🔍 Analyze'}</button>
          </div>
        </form>

        {loading && (
          <div className="da-loading"><div className="da-spinner" /><span className="da-loading-text">Comparing markets...</span></div>
        )}
        {!loading && !analysis && (
          <div className="da-empty">
            <h3>No analysis yet</h3>
            <p>Choose a crop you have bought, or enter a region, crop and quantity.</p>
          </div>
        )}
        {!loading && analysis && <Results {...analysis} onShip={setTarget} />}
      </div>

      {target && (
        <ShipmentDialog place={target} stock={analysis.stock} result={analysis.result} onClose={() => setTarget(null)} />
      )}
    </div>
  );
}
