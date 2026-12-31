import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import { CalendarDays, ChartLine, ClipboardList, Pencil, Store, ThumbsUp, TrendingUp, Truck } from 'lucide-react';
import { createShipment, getErrorMessage, getFullDemandAnalysis, getMyStock } from '../services/api';
import { CropOptions, CropPicture, RegionOptions, count, kg, pricePerKg, rupees, signedRupees, useMarketLists } from '../components/Market';
import { AnswerArea, Badge, Bar, Card, Choices, Dialog, Empty, Failed, Field, Later, More, Note, Page, SkeletonCards, Tick } from '../components/ui';
import useLoad from '../components/useLoad';
import './DemandAnalysis.css';

// The same trucks as TRANSPORT_RATES in backend/data/crops.py
const TRUCKS = [
  { id: 'small', name: 'Small', tonnes: 3, rate: 25 },
  { id: 'medium', name: 'Medium', tonnes: 10, rate: 35 },
  { id: 'large', name: 'Large', tonnes: 25, rate: 50 },
];

/** Large trucks cost less per kg, but only if they are full. */
export function cheapestTruck(kilograms) {
  const cost = ({ tonnes, rate }) => rate * Math.max(1, Math.ceil(kilograms / (tonnes * 1000)));
  return TRUCKS.reduce((best, truck) => (cost(truck) < cost(best) ? truck : best)).id;
}

/** An empty `value` stands for the cheapest truck. */
const TruckField = ({ value, kilograms, onChange }) => (
  <Field label="Truck">
    <select value={value} onChange={(event) => onChange(event.target.value)}>
      <option value="">{`Cheapest: ${cheapestTruck(kilograms)} truck`}</option>
      {TRUCKS.map(({ id, name, tonnes, rate }) => <option key={id} value={id}>{`${name}: up to ${tonnes} tonnes, ₹${rate}/km`}</option>)}
    </select>
  </Field>
);

const FACTORS = {
  demand_gap: 'Demand gap', reliability: 'Broker reliability', price_advantage: 'Price', transport: 'Transport',
  storage: 'Storage', weather: 'Weather', saturation: 'Free market space',
};

// How full a market is and how risky the weather is. The urgency has its own words.
const RISK = { LOW: 'good', MEDIUM: 'warn', HIGH: 'bad', CRITICAL: 'bad' };
const URGENCY = { WATCH: 'good', HIGH: 'warn', CRITICAL: 'bad', EMERGENCY: 'bad' };
const Level = ({ value, tones = RISK }) => <Badge tone={tones[value]}>{value.charAt(0) + value.slice(1).toLowerCase()}</Badge>;

const toneOf = (value) => (value > 0 ? 'da-gain' : value < 0 ? 'da-loss' : undefined);
const Money = ({ value }) => <span className={toneOf(value)}>{signedRupees(value)}</span>;

const Fact = ({ label, note, children }) => <div><dt>{label}</dt><dd>{children}{note && <small>{note}</small>}</dd></div>;

/* ── One place ──────────────────────────────────────────── */

/** The deciding numbers stand in one line, so the places can be compared. Everything else is in the details. */
function Place({ place, rank, index, best, canShip, onShip }) {
  const { money, price, weather, saturation } = place;
  return (
    <Card as="article" index={index} className={best ? 'da-place da-best' : 'da-place'}>
      <div className="da-line">
        <span className="da-rank number" aria-hidden="true">{rank}</span>
        <div className="da-name">
          <h3>{place.region}</h3>
          <p className="muted">{place.state}, {Math.round(place.distance_km)} km</p>
          {best && <Badge tone="good" icon={ThumbsUp}>Best choice today</Badge>}
        </div>
        <p className="da-cell"><small>Against selling at home</small><strong className="number"><Money value={money.profit} /></strong><small>{money.profit > 0 ? 'after transport' : 'not profitable today'}</small></p>
        <p className="da-cell"><small>Price there</small><strong className="number">{pricePerKg(price.price_per_kg)}</strong><small>{rupees(money.transport)} transport</small></p>
        <div className="da-score">
          <p><strong className="number">{place.score}</strong> of 100 <span className="da-stars" role="img" aria-label={`${place.stars} of 5 stars`}>{'★'.repeat(place.stars)}{'☆'.repeat(5 - place.stars)}</span></p>
          <Bar share={place.score / 100} />
        </div>
        {canShip && <button type="button" className={best ? 'btn btn-main' : 'btn'} onClick={onShip}><Truck size={20} aria-hidden="true" /> Send it here</button>}
      </div>
      <More label="Details and reasons" open={best}>
        <dl className="facts da-facts">
          <Fact label="Send up to" note={count(place.transport.trucks, `${place.transport.truck_type} truck`)}>{kg(place.quantity_kg)}</Fact>
          <Fact label="ROI" note="profit for each ₹1 of transport"><span className={toneOf(money.roi)}>{String(money.roi).replace('-', '−')}</span></Fact>
          {money.profit_after_purchase != null && <Fact label="Profit on what you paid" note="after transport"><Money value={money.profit_after_purchase} /></Fact>}
          <Fact label="Saturation" note={place.has_listings ? 'from ALIP listings' : 'no listings there yet'}><Level value={saturation} /></Fact>
          <Fact label="Weather risk" note={weather.timing}><Level value={weather.level} /></Fact>
        </dl>
        <h4 className="da-why">Why this score?</h4>
        <ul className="da-factors">
          {place.factors.map((factor) => (
            <li key={factor.name}>
              <p><strong>{FACTORS[factor.name]}</strong> <span className="muted">counts {Math.round(factor.weight * 100)}%</span></p>
              <p className="number">{Math.round(factor.score)}</p>
              <Bar share={factor.score / 100} />
              <p className="muted">{factor.reason}</p>
            </li>
          ))}
        </ul>
        <p className="muted small">Price: {price.source}.</p>
      </More>
    </Card>
  );
}

/* ── New shipment ───────────────────────────────────────── */

function ShipmentDialog({ place, stock, result, truck, onClose, onCreated }) {
  const [form, setForm] = useState({
    quantity_kg: String(Math.min(stock.remaining_kg, place.room_kg, place.quantity_kg)),
    receiver_id: place.brokers[0]?.id || '',
    price_per_kg: String(place.price.price_per_kg),
    truck_type: truck,
    notes: '',
  });
  const [sending, setSending] = useState(false);
  const [created, setCreated] = useState(false);
  const field = (name) => ({ value: form[name], onChange: (event) => setForm({ ...form, [name]: event.target.value }) });
  const receiver = place.brokers.find((broker) => broker.id === form.receiver_id);
  const amount = Number(form.quantity_kg) || 0;

  const submit = async (event) => {
    event.preventDefault();
    setSending(true);
    try {
      await createShipment({
        ...form, listing_id: stock.listing_id, destination_region: place.region, price_per_kg: receiver ? form.price_per_kg : '',
        truck_type: form.truck_type || cheapestTruck(amount),
      });
      setCreated(true);
      onCreated();
    } catch (error) {
      toast.error(getErrorMessage(error, 'The shipment could not be created'));
      setSending(false);
    }
  };

  if (created) {
    return (
      <Dialog title="The shipment is created" onClose={onClose}>
        <div className="agreed" role="status">
          <Tick />
          <p><strong>{kg(amount)} of {result.crop_label}</strong> from {result.region} to {place.region}</p>
          <p className="muted">{receiver ? `${receiver.name} is asked to accept it. After that you can send the truck.` : 'You can send the truck now, and confirm the arrival yourself.'}</p>
          <Link className="btn btn-main btn-wide" to="/shipments">Go to my shipments</Link>
          <button type="button" className="btn btn-wide" onClick={onClose}>Stay here</button>
        </div>
      </Dialog>
    );
  }
  return (
    <Dialog title={`${result.crop_label} to ${place.region}`} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <Field
          label="Who receives it?"
          hint={receiver ? 'This broker has to accept before you can send the truck.' : place.brokers.length ? 'You confirm the arrival yourself.' : `No other broker is registered in ${place.region}. You confirm the arrival yourself.`}
        >
          <select {...field('receiver_id')}>
            {place.brokers.map((broker) => (
              <option key={broker.id} value={broker.id}>{broker.name} (reliability {Math.round(broker.reliability)}{broker.is_new ? ', new' : ''})</option>
            ))}
            <option value="">My own buyer</option>
          </select>
        </Field>
        <div className="fields">
          <Field
            label="Quantity in kg" hint={`You have ${kg(stock.remaining_kg)}.`}
            error={amount > place.room_kg && `This is more than ${place.region} can take (${kg(place.room_kg)}).`}
          >
            <input type="number" inputMode="decimal" min="1" max={stock.remaining_kg} step="any" required {...field('quantity_kg')} />
          </Field>
          {receiver && <Field label="Your price per kg in ₹"><input type="number" inputMode="decimal" min="0" step="any" {...field('price_per_kg')} /></Field>}
        </div>
        <TruckField value={form.truck_type} kilograms={amount} onChange={(value) => setForm({ ...form, truck_type: value })} />
        <Field label="Note (optional)"><input maxLength={300} {...field('notes')} /></Field>
        {receiver && Number(form.price_per_kg) > 0 && (
          <p className="total number"><span>{kg(amount)} at {pricePerKg(form.price_per_kg)}</span><strong>{rupees(amount * form.price_per_kg)}</strong></p>
        )}
        <button className="btn btn-main btn-big" disabled={sending}>{sending ? 'Creating…' : 'Create the shipment'}</button>
      </form>
    </Dialog>
  );
}

/* ── Result ─────────────────────────────────────────────── */

function Plan({ allocation }) {
  if (!allocation.plan.length) return null;
  return (
    <Card title="Suggested plan" icon={ClipboardList}>
      <ul className="da-plan">
        {allocation.plan.map((row) => (
          <li key={row.region}><span><strong className="number">{kg(row.quantity_kg)}</strong> to {row.region}</span><span><Money value={row.profit} /> <small className="muted">against selling at home today</small></span></li>
        ))}
        {allocation.not_placed_kg > 0 && <li><span><strong className="number">{kg(allocation.not_placed_kg)}</strong> stays</span><small className="muted">no profitable place among these regions</small></li>}
      </ul>
      <p className="muted">Compared with waiting {allocation.wait_days} days and selling at the projected price at home, this plan is worth {signedRupees(allocation.gain_over_waiting)}.</p>
    </Card>
  );
}

function Home({ result }) {
  const { source, urgency } = result;
  const { need } = source;
  return (
    <Card title={`The market in ${result.region}`} icon={Store}>
      <dl className="facts da-home">
        <Fact label="Supply against need" note={`Need: about ${kg(source.threshold_kg)} a day`}>{source.oversupply_ratio}×</Fact>
        <Fact label="On offer" note={`yours ${kg(source.quantity_kg)}, others ${kg(source.other_listings_kg)}`}>{kg(source.supply_kg)}</Fact>
        <Fact label="Price at home" note={result.source_price.source}>{pricePerKg(result.source_price.price_per_kg)}</Fact>
        <Fact label="Unusual supply (Z-score)" note={`${source.z.interpretation} Trend: ${source.trend === 'unknown' ? 'not enough data yet' : source.trend.replace('_', ' ')}.`}>{source.z.z_score == null ? '–' : source.z.z_score.toFixed(1)}</Fact>
      </dl>
      <p className="da-urgency"><strong>Urgency {urgency.score} of 10</strong> <Level value={urgency.label} tones={URGENCY} /></p>
      <Bar share={urgency.score / 10} />
      <p className="muted da-reason">{urgency.reasoning}</p>
      <More label={`How is the need calculated? (${need.quality === 'rough' ? 'rough estimate' : 'estimate'})`}>
        <p>
          About {need.population.toLocaleString('en-IN')} people, each using about {need.kg_per_person_month.toFixed(2)} kg
          a month, need roughly {kg(need.daily_need_kg)} a day. ALIP assumes that {Math.round(need.alip_share * 100)}% of
          this is bought here: {kg(source.threshold_kg)}. This is an estimate, not a measurement.
        </p>
        {need.sources.map((text) => <p className="muted small" key={text}>Source: {text}</p>)}
      </More>
    </Card>
  );
}

const loadChart = () => import('../components/charts').then((charts) => charts.PriceChart);

function Projection({ path, region }) {
  const points = path.day_prices.map((price, number) => ({ name: number ? `In ${count(number, 'day')}` : 'Today', number, price }));
  return (
    <Card title={`Price in ${region} if you wait`} icon={ChartLine}>
      <p className="muted">₹ per kg, today and the next {points.length - 1} days</p>
      <div className="da-chart"><Later load={loadChart} what="The chart" lines={6} points={points} /></div>
      <p>{path.recommendation}</p>
      <More label="Show the numbers">
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>Day</th><th className="right">Price</th></tr></thead>
            <tbody>{points.map((point) => <tr key={point.name}><td>{point.name}</td><td className="right">{pricePerKg(point.price)}</td></tr>)}</tbody>
          </table>
        </div>
      </More>
      <p className="muted small">A projection from a rule with assumed price effects, not a forecast.</p>
    </Card>
  );
}

function Results({ result, stock, onShip }) {
  const { source, seasonal_context: season, allocation, excluded, destinations } = result;
  const near = excluded.filter((place) => !place.too_far);
  const far = excluded.length - near.length;
  const best = allocation.plan[0]?.region;  // the first place in this order that earns something
  return (
    <div className="stack">
      <Note tone={source.oversupplied ? 'warn' : 'good'} title={source.oversupplied ? 'More supply than need at home' : 'No oversupply at home'}><p>{result.message}</p></Note>
      <Plan allocation={allocation} />

      <div className="da-title">
        <h2 className="section-title">Where to send it</h2>
        {destinations.length > 0 && <p className="muted">Distances are straight lines, so the road is longer.{!stock && ' To create a shipment, choose a crop that you bought.'}</p>}
      </div>
      {destinations.length === 0 && <Card><Empty icon={TrendingUp} title="No region within 500 km is suitable right now" /></Card>}
      {destinations.map((place, index) => <Place key={place.region} place={place} rank={index + 1} index={index} best={place.region === best} canShip={Boolean(stock)} onShip={() => onShip(place)} />)}
      {excluded.length > 0 && (
        <More label={`${count(excluded.length, 'region')} left out`}>
          <ul className="da-out">
            {near.map((place) => <li key={place.region}>{place.region}: {place.reason}</li>)}
            {far > 0 && <li>{count(far, 'region')} more than 500 km away</li>}
          </ul>
        </More>
      )}

      <div className="columns da-below">
        <div className="stack">
          <Home result={result} />
          <Card title={`Season: ${season.month_name}`} icon={CalendarDays}>
            <p>{season.reasoning}</p>
            <p>{season.recommendation}</p>
            <p className="muted small">{season.note}</p>
          </Card>
        </div>
        <Projection path={result.price_trajectory} region={result.region} />
      </div>
    </div>
  );
}

/* ── Page ───────────────────────────────────────────────── */

const OTHER = 'other';
const fromStock = (item) => ({ region: item.region, crop: item.crop, quantity: String(item.remaining_kg), bought: item.price_per_kg ? String(item.price_per_kg) : '' });
const NOTHING = { region: '', crop: '', quantity: '', bought: '' };

export default function DemandAnalysis() {
  const [params] = useSearchParams();
  const lists = useMarketLists();
  const stock = useLoad(getMyStock);
  const [chosen, setChosen] = useState('');       // a listing id, or OTHER
  const [form, setForm] = useState({ ...NOTHING, truck: '' });
  const [answer, setAnswer] = useState(null);     // { result, item, truck } or { error }
  const [comparing, setComparing] = useState(false);
  const [target, setTarget] = useState(null);     // the place of the new shipment
  const items = stock.data?.stock;

  const compare = useCallback(async (values, item) => {
    setComparing(true);
    setAnswer(null);
    try {
      const { data } = await getFullDemandAnalysis(values.region, values.crop, values.quantity, {
        truck_type: values.truck || cheapestTruck(Number(values.quantity)), ...(values.bought && { bought_at: values.bought }),
      });
      setAnswer({ result: data, item, truck: values.truck });
    } catch (error) {
      setAnswer({ error: getErrorMessage(error, 'Please check your connection and try again.') });
    }
    setComparing(false);
  }, []);

  // Choose the crop of the link and compare at once. Without a link, choose the first crop that was bought.
  const wanted = params.get('listing');
  const started = useRef(false);
  useEffect(() => {
    if (!items || started.current) return;
    started.current = true;
    const linked = items.find((item) => item.listing_id === wanted);
    const first = linked || items[0];
    setChosen(first ? first.listing_id : OTHER);
    if (!first) return;
    const values = { ...fromStock(first), truck: '' };
    setForm(values);
    if (linked) compare(values, linked);
  }, [items, wanted, compare]);

  const choose = (id) => {
    const item = items.find((entry) => entry.listing_id === id);
    setChosen(id);
    setAnswer(null);
    setForm({ ...(item ? fromStock(item) : NOTHING), truck: form.truck });
  };
  const field = (name) => ({ value: form[name], onChange: (event) => setForm({ ...form, [name]: event.target.value }) });
  const item = items?.find((entry) => entry.listing_id === chosen);
  const sendable = items?.find((entry) => entry.listing_id === answer?.item?.listing_id);  // gone when all of it is in shipments

  return (
    <Page title="Find the best market" intro="ALIP compares the places within 500 km: price, transport, need, weather and brokers.">
      {stock.error ? <Failed what="The crops you bought" error={stock.error} onRetry={stock.reload} /> : !items ? <SkeletonCards count={1} lines={5} className="" /> : (
        <form className="card form rise" onSubmit={(event) => { event.preventDefault(); compare(form, item); }}>
          {items.length > 0 && (
            <div className="field">
              Which crop do you want to sell?
              <Choices
                label="Crop" className="da-stock" value={item ? chosen : OTHER} onChange={choose}
                items={[
                  ...items.map((entry) => ({ id: entry.listing_id, label: `${kg(entry.remaining_kg)} of ${entry.crop_label}`, hint: `${entry.region}, from ${entry.farmer_name}`, picture: <CropPicture crop={entry.crop} /> })),
                  { id: OTHER, label: 'Another crop', hint: 'Only compare, without a shipment', icon: Pencil },
                ]}
              />
            </div>
          )}
          {items.length === 0 && <p className="muted">You have no crop in stock. You can compare markets for any crop. To send a shipment, <Link to="/listings">buy a crop</Link> first.</p>}
          {!item && (
            <div className="fields">
              <Field label="Where is it?"><select required {...field('region')}><option value="">Choose a region</option><RegionOptions states={lists.states} /></select></Field>
              {/* Sugarcane is sold to mills, not on ALIP */}
              <Field label="Crop"><select required {...field('crop')}><option value="">Choose a crop</option><CropOptions crops={lists.crops.filter((crop) => crop !== 'sugarcane')} labels={lists.labels} /></select></Field>
            </div>
          )}
          <div className="fields da-fields">
            <Field label="Quantity in kg"><input type="number" inputMode="decimal" min="1" max="500000" step="any" required {...field('quantity')} /></Field>
            <Field label="You paid per kg in ₹"><input type="number" inputMode="decimal" min="0" step="any" placeholder="Optional" {...field('bought')} /></Field>
            <TruckField value={form.truck} kilograms={Number(form.quantity) || 0} onChange={(truck) => setForm({ ...form, truck })} />
          </div>
          <button className="btn btn-main btn-big" disabled={comparing}>{comparing ? 'Comparing…' : 'Compare the markets'}</button>
        </form>
      )}

      <AnswerArea waiting={comparing} className="da-results">
        {comparing && <><p className="strong">Comparing the markets…</p><SkeletonCards count={2} lines={6} className="stack" /></>}
        {answer?.error && <Note tone="bad" title="There is no result" role="alert"><p>{answer.error}</p></Note>}
        {answer?.result && <Results result={answer.result} stock={sendable} onShip={setTarget} />}
      </AnswerArea>

      {target && <ShipmentDialog place={target} stock={sendable || answer.item} result={answer.result} truck={answer.truck} onClose={() => setTarget(null)} onCreated={() => stock.reload(true)} />}
    </Page>
  );
}
