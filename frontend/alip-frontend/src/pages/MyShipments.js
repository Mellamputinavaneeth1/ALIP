import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Ban, CircleCheck, Handshake, Hourglass, PackageCheck, ShieldCheck, Star, TrendingUp, Truck } from 'lucide-react';
import { changeShipment, getErrorMessage, getMyShipments, rateShipment } from '../services/api';
import { CallButton, CropPicture, count, kg, pricePerKg, rupees } from '../components/Market';
import Road from '../components/Road';
import { Badge, Bar, Card, Dialog, Empty, Field, LeavingList, LeavingRow, Loaded, More, Page, SkeletonCards, Tabs, Tick } from '../components/ui';
import useLoad from '../components/useLoad';
import { useOnAlert } from '../context/NotificationContext';
import './Shipments.css';

const STATUS = {
  pending: { label: 'Not sent yet', tone: 'warn', icon: Hourglass },
  in_transit: { label: 'On the way', tone: 'info', icon: Truck },
  delivered: { label: 'Delivered', tone: 'good', icon: CircleCheck },
  cancelled: { label: 'Cancelled', icon: Ban },
};
const DONE = { accept: 'Shipment accepted', send: 'Marked as sent', deliver: 'Marked as delivered', cancel: 'Shipment cancelled' };
const RUNNING = ['pending', 'in_transit'];

const goods = (shipment) => `${kg(shipment.quantity_kg)} of ${shipment.crop_label}`;
const refuses = (shipment) => shipment.role === 'receiver' && !shipment.accepted_at;

/** What this broker waits for, or has to do. */
function nextStep({ status, role, partner, accepted_at: accepted, expired, cancelled_by_me: byMe, price_per_kg: price }) {
  if (status === 'pending' && partner && !accepted) {
    return role === 'sender' ? `Waiting for ${partner.name} to accept.` : `${partner.name} asks if you can take this crop${price ? ` for ${pricePerKg(price)}` : ''}.`;
  }
  if (status === 'pending') return role === 'sender' ? 'Ready to be sent.' : `Waiting for ${partner.name} to send it.`;
  if (status === 'in_transit') return partner && role === 'sender' ? `${partner.name} confirms the arrival.` : 'Please confirm when it has arrived.';
  if (status === 'cancelled') {
    if (expired) return 'Cancelled automatically, because it did not leave within 7 days.';
    return byMe ? 'You cancelled this shipment.' : `${partner?.name || 'The other broker'} cancelled this shipment.`;
  }
  return null;
}

const ACTIONS = {
  accept: { label: 'Accept', icon: Handshake },
  send: { label: 'The truck has left', icon: Truck },
  deliver: { label: 'It has arrived', icon: PackageCheck },
};

const Stars = ({ number }) => <span className="ship-given" role="img" aria-label={`${number} of 5 stars`}>{'★'.repeat(number)}{'☆'.repeat(5 - number)}</span>;

function RatingForm({ shipment, busy, onSend }) {
  const [stars, setStars] = useState(0);
  const [comment, setComment] = useState('');
  return (
    <form className="form" onSubmit={(event) => { event.preventDefault(); onSend({ stars, comment }); }}>
      <fieldset className="ship-stars">
        <legend>How was the deal with {shipment.partner.name}?</legend>
        {[1, 2, 3, 4, 5].map((value) => (
          <label key={value} className={value <= stars ? 'ship-star ship-star-on' : 'ship-star'}>
            <input type="radio" className="sr-only" name={`stars-${shipment.id}`} checked={stars === value} onChange={() => setStars(value)} aria-label={`${value} of 5 stars`} />
            <Star size={32} aria-hidden="true" />
          </label>
        ))}
      </fieldset>
      <Field label="Comment (optional)"><input maxLength={300} value={comment} onChange={(event) => setComment(event.target.value)} /></Field>
      <button className="btn btn-main" disabled={busy || !stars}>Send the rating</button>
    </form>
  );
}

function Shipment({ shipment, index, busy, onAct, onRate }) {
  const { partner, status, actions } = shipment;
  const badge = STATUS[status];
  const next = nextStep(shipment);
  const steps = actions.filter((action) => ACTIONS[action]);
  const callable = partner && shipment.accepted_at && RUNNING.includes(status);
  return (
    <Card as="article" index={index} className={steps.length || shipment.can_rate ? 'ship needs-you' : 'ship'}>
      <div className="offer-head">
        <span className="row-icon"><CropPicture crop={shipment.crop} /></span>
        <div className="row-main">
          <h3>{goods(shipment)}</h3>
          <span>{shipment.source_region} to {shipment.destination_region}{partner && `, ${shipment.role === 'sender' ? 'for' : 'from'} ${partner.name}`}</span>
        </div>
        <Badge tone={badge.tone} icon={badge.icon}>{badge.label}</Badge>
      </div>

      <Road shipment={shipment} />
      {next && <p className="ship-next">{next}</p>}

      {(steps.length > 0 || callable) && (
        <div className="actions">
          {steps.map((action) => {
            const { label, icon: Icon } = ACTIONS[action];
            return <button key={action} type="button" className="btn btn-main" disabled={busy} onClick={() => onAct(action)}><Icon size={20} aria-hidden="true" /> {label}</button>;
          })}
          {callable && <CallButton name={partner.name} phone={partner.phone} />}
          {refuses(shipment) && actions.includes('cancel') && <button type="button" className="btn" disabled={busy} onClick={() => onAct('cancel')}>Refuse</button>}
        </div>
      )}

      {shipment.can_rate && <div className="ship-rate"><RatingForm shipment={shipment} busy={busy} onSend={onRate} /></div>}
      {shipment.my_rating && <p className="muted ship-rate">Your rating: <Stars number={shipment.my_rating.stars} /></p>}

      <div className="ship-foot">
        <More label="Details" open={refuses(shipment) && status === 'pending'}>
          <dl className="facts">
            {shipment.price_per_kg && <div><dt>Price asked</dt><dd>{pricePerKg(shipment.price_per_kg)}<small>{rupees(shipment.price_per_kg * shipment.quantity_kg)} in total</small></dd></div>}
            <div><dt>Transport</dt><dd>about {rupees(Math.round(shipment.transport_cost))}<small>{count(shipment.trucks, `${shipment.truck_type} truck`)}</small></dd></div>
            <div><dt>Distance</dt><dd>{Math.round(shipment.distance_km)} km<small>straight-line</small></dd></div>
          </dl>
          {shipment.notes && <p className="muted">Note: {shipment.notes}</p>}
        </More>
        {!refuses(shipment) && actions.includes('cancel') && <button type="button" className="ship-cancel" disabled={busy} onClick={() => onAct('cancel')}>Cancel shipment</button>}
      </div>
    </Card>
  );
}

function Reliability({ result }) {
  const facts = [
    result.finished ? `${result.delivered} of ${count(result.finished, 'shipment')} completed` : 'No finished shipment yet',
    result.average_hours_to_accept != null && `You accept within ${Math.max(1, Math.ceil(result.average_hours_to_accept))} h on average`,
    result.average_stars != null && `${result.average_stars} of 5 stars from ${count(result.ratings, 'rating')}`,
  ].filter(Boolean);
  return (
    <Card title="Your reliability" icon={ShieldCheck} index={1}>
      <p className="ship-score"><strong className="number">{Math.round(result.score)}</strong> of 100</p>
      <Bar share={result.score / 100} />
      <ul className="ship-facts">{facts.map((fact) => <li key={fact}>{fact}</li>)}</ul>
      <p className="muted small">Other brokers see this score when they choose where to send a crop. Everyone starts at 65. Only shipments with a second broker count.</p>
    </Card>
  );
}

const QUESTIONS = {
  deliver: { title: 'Has all of it arrived?', text: 'This finishes the shipment. It cannot be changed later.', yes: 'Yes, it has arrived', no: 'Not yet' },
  cancel: { title: 'Cancel this shipment?', text: 'The crop goes back to the stock of the sender. A cancelled shipment cannot be started again.', yes: 'Yes, cancel it', no: 'Keep it' },
  refuse: { title: 'Refuse this shipment?', text: 'The sender keeps the crop and is told. This cannot be undone.', yes: 'Yes, refuse it', no: 'Go back' },
};
const questionFor = ({ action, shipment }) => QUESTIONS[action === 'cancel' && refuses(shipment) ? 'refuse' : action];

export default function MyShipments() {
  const from = useLoad(getMyShipments);
  const [tab, setTab] = useState('running');
  const [busy, setBusy] = useState(false);
  const [question, setQuestion] = useState(null);  // { action, shipment }
  const [arrived, setArrived] = useState(null);    // the shipment that was just delivered
  const { reload } = from;
  useOnAlert(() => reload(true));

  const run = async (request, message) => {
    setBusy(true);
    let worked = true;
    try {
      await request;
      if (message) toast.success(message);
    } catch (error) {
      worked = false;
      toast.error(getErrorMessage(error, 'This did not work. Please try again.'));
    }
    setQuestion(null);
    await reload(true);
    setBusy(false);
    return worked;
  };
  const act = async (shipment, action) => {
    const rateNow = action === 'deliver' && shipment.partner;
    const worked = await run(changeShipment(shipment.id, action), rateNow ? null : DONE[action]);
    if (worked && rateNow) setArrived(shipment);
  };
  const rate = (shipment) => async (data) => {
    if (await run(rateShipment(shipment.id, data), 'Thank you for your rating')) setArrived(null);
  };

  return (
    <Page title="Shipments" intro="Every shipment on its way from the farmer's region to the market." actions={<Link className="btn btn-main" to="/demand"><TrendingUp size={20} aria-hidden="true" /> Find a market</Link>}>
      <Loaded from={from} what="Your shipments" waiting={<SkeletonCards count={2} lines={6} className="stack" />}>
        {({ shipments, reliability }) => {
          const running = shipments.filter((shipment) => RUNNING.includes(shipment.status));
          const finished = shipments.filter((shipment) => !RUNNING.includes(shipment.status));
          const shown = tab === 'running' ? running : finished;
          return (
            <div className="columns">
              <div>
                <h2 className="sr-only">Your shipments</h2>
                <Tabs label="Shipments" value={tab} onChange={setTab} items={[{ id: 'running', label: 'Running', count: running.length }, { id: 'finished', label: 'Finished', count: finished.length }]} />
                {shown.length > 0 ? (
                  <LeavingList key={tab} className="ship-list">
                    {shown.map((shipment, index) => (
                      <LeavingRow key={shipment.id}>
                        <Shipment
                          shipment={shipment} index={index} busy={busy} onRate={rate(shipment)}
                          onAct={(action) => (QUESTIONS[action] ? setQuestion({ action, shipment }) : act(shipment, action))}
                        />
                      </LeavingRow>
                    ))}
                  </LeavingList>
                ) : (
                  <Card className="ship-empty">
                    <Empty icon={Truck} title={tab === 'running' ? 'No truck is waiting or on the way' : 'Nothing is finished yet'}>
                      <p>{shipments.length ? 'Look at the other list, or find a market for a crop that you bought.' : 'Buy a crop from a farmer first. Then find a market for it.'}</p>
                    </Empty>
                  </Card>
                )}
              </div>
              <Reliability result={reliability} />
            </div>
          );
        }}
      </Loaded>

      {question && (
        <Dialog title={questionFor(question).title} onClose={() => setQuestion(null)}>
          <p className="strong">{goods(question.shipment)} from {question.shipment.source_region} to {question.shipment.destination_region}</p>
          <p>{questionFor(question).text}</p>
          <div className="actions">
            <button type="button" className="btn btn-main" disabled={busy} onClick={() => act(question.shipment, question.action)}>{questionFor(question).yes}</button>
            <button type="button" className="btn" disabled={busy} onClick={() => setQuestion(null)}>{questionFor(question).no}</button>
          </div>
        </Dialog>
      )}
      {arrived && (
        <Dialog title="The crop has arrived" onClose={() => setArrived(null)}>
          <div className="agreed"><Tick /><p>{goods(arrived)} in {arrived.destination_region}</p></div>
          <div className="ship-rate"><RatingForm shipment={arrived} busy={busy} onSend={rate(arrived)} /></div>
          <button type="button" className="btn btn-wide ship-later" onClick={() => setArrived(null)}>Rate later</button>
        </Dialog>
      )}
    </Page>
  );
}
