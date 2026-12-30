import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { changeShipment, getErrorMessage, getMyShipments, rateShipment } from '../services/api';
import { MarketPage, day, kg, pricePerKg, rupees } from '../components/Market';

const STATUS = {
  pending: '⏳ Not sent yet', in_transit: '🚚 On the way', delivered: '✅ Delivered', cancelled: '✖ Cancelled',
};
const BADGE = { pending: 'reserved', in_transit: 'reserved', delivered: 'available', cancelled: 'cancelled' };
const DONE = {
  accept: 'Shipment accepted', send: 'Marked as sent', deliver: 'Marked as delivered', cancel: 'Shipment cancelled',
};

function actionLabel(action, shipment) {
  if (action === 'accept') return 'Accept';
  if (action === 'send') return '🚚 The truck has left';
  if (action === 'deliver') return '✅ The crop has arrived';
  return shipment.role === 'receiver' && !shipment.accepted_at ? 'Refuse' : 'Cancel shipment';
}

function waitingFor(shipment) {
  const { status, role, partner } = shipment;
  if (status === 'pending' && partner && !shipment.accepted_at) {
    return role === 'sender' ? `Waiting for ${partner.name} to accept.` : `${partner.name} asks if you can take this crop.`;
  }
  if (status === 'pending') return role === 'sender' ? 'Ready to be sent.' : `Waiting for ${partner.name} to send it.`;
  if (status === 'in_transit' && partner && role === 'sender') return `${partner.name} confirms the arrival.`;
  if (status === 'cancelled') {
    if (shipment.expired) return 'Cancelled automatically, because it did not leave within 7 days.';
    return shipment.cancelled_by_me ? 'You cancelled this shipment.' : `${partner?.name || 'The other broker'} cancelled this shipment.`;
  }
  return null;
}

function RatingForm({ name, busy, onSend }) {
  const [stars, setStars] = useState(0);
  const [comment, setComment] = useState('');
  return (
    <form className="mk-request" onSubmit={(event) => { event.preventDefault(); onSend({ stars, comment }); }}>
      <strong>How was the deal with {name}?</strong>
      <div className="mk-stars" role="radiogroup" aria-label="Stars">
        {[1, 2, 3, 4, 5].map((value) => (
          <button key={value} type="button" role="radio" aria-checked={stars === value}
            aria-label={`${value} of 5 stars`} onClick={() => setStars(value)}>
            {value <= stars ? '★' : '☆'}
          </button>
        ))}
      </div>
      <label className="mk-field">
        Comment
        <input maxLength={300} value={comment} onChange={(e) => setComment(e.target.value)} placeholder="Optional" />
      </label>
      <button className="mk-btn mk-btn-broker" disabled={busy || !stars}>Send rating</button>
    </form>
  );
}

function Reliability({ result }) {
  const facts = [
    result.finished ? `${result.delivered} of ${result.finished} shipments completed` : 'No finished shipments yet',
    result.average_hours_to_accept != null && `accepts within ${Math.max(1, Math.ceil(result.average_hours_to_accept))} h on average`,
    result.average_stars != null && `${result.average_stars} of 5 stars from ${result.ratings} ${result.ratings === 1 ? 'rating' : 'ratings'}`,
  ].filter(Boolean);
  return (
    <div className="mk-card">
      <h2>Your reliability: {result.score} of 100</h2>
      <p>{facts.join(' · ')}</p>
      <p className="mk-muted">
        Other brokers see this score when they choose where to send a crop. Everyone starts at 65.
        Only shipments with a second broker count.
      </p>
    </div>
  );
}

export default function MyShipments() {
  const navigate = useNavigate();
  const [result, setResult] = useState(null);
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      setResult((await getMyShipments()).data);
      setFailed(false);
    } catch (error) {
      setFailed(true);
      toast.error(getErrorMessage(error, 'Could not load your shipments'));
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const run = async (request, message) => {
    setBusy(true);
    try {
      await request;
      toast.success(message);
    } catch (error) {
      toast.error(getErrorMessage(error, 'This did not work. Please try again.'));
    }
    await load();
    setBusy(false);
  };

  const card = (shipment) => {
    const { partner } = shipment;
    const steps = [
      ['Created', shipment.created_at], ['Accepted', shipment.accepted_at], ['Sent', shipment.sent_at],
      ['Delivered', shipment.delivered_at], ['Cancelled', shipment.cancelled_at],
    ].filter(([, time]) => time);
    const note = waitingFor(shipment);
    return (
      <article key={shipment.id} className="mk-card">
        <div className="mk-card-top">
          <h3>{shipment.crop_label}</h3>
          <span className={`mk-badge mk-badge-${BADGE[shipment.status]}`}>{STATUS[shipment.status]}</span>
        </div>
        <p>📍 {shipment.source_region} → {shipment.destination_region}</p>
        <p>⚖️ {kg(shipment.quantity_kg)}</p>
        {shipment.price_per_kg && <p>💰 Price asked: {pricePerKg(shipment.price_per_kg)}</p>}
        <p>
          🚚 About {rupees(Math.round(shipment.transport_cost))} for {shipment.trucks} {shipment.truck_type}{' '}
          {shipment.trucks === 1 ? 'truck' : 'trucks'}
          <span className="mk-muted"> ({Math.round(shipment.distance_km)} km straight-line)</span>
        </p>
        <p>
          🏪 {partner ? `${shipment.role === 'sender' ? 'To' : 'From'} ${partner.name}` : 'No receiving broker'}
          {partner && shipment.accepted_at && ` · 📞 ${partner.phone || 'no phone number added'}`}
        </p>
        {shipment.notes && <p>📝 {shipment.notes}</p>}
        <p className="mk-muted">{steps.map(([name, time]) => `${name} ${day(time)}`).join(' · ')}</p>
        {note && <p><strong>{note}</strong></p>}
        {shipment.actions.length > 0 && (
          <div className="mk-actions">
            {shipment.actions.map((action) => (
              <button key={action} type="button" disabled={busy}
                className={action === 'cancel' ? 'mk-btn' : 'mk-btn mk-btn-broker'}
                onClick={() => run(changeShipment(shipment.id, action), DONE[action])}>
                {actionLabel(action, shipment)}
              </button>
            ))}
          </div>
        )}
        {shipment.can_rate && (
          <RatingForm name={partner.name} busy={busy}
            onSend={(data) => run(rateShipment(shipment.id, data), 'Thank you for your rating')} />
        )}
        {shipment.my_rating && <p>Your rating: {shipment.my_rating.stars} of 5 stars</p>}
      </article>
    );
  };

  return (
    <MarketPage title="🚚 My Shipments" back="/broker" broker>
      <div className="mk-tabs">
        <button type="button" className="mk-btn mk-btn-broker" onClick={() => navigate('/demand')}>Send a crop</button>
        <button type="button" className="mk-btn" onClick={load}>🔄 Refresh</button>
      </div>
      {!result && <p>{failed ? 'Your shipments could not be loaded.' : 'Loading...'}</p>}
      {result && <Reliability result={result.reliability} />}
      {result?.shipments.length === 0 && (
        <div className="mk-card mk-empty">
          <h2>No shipments yet</h2>
          <p>Buy a crop from a farmer first. Then use Demand Analysis to find a market for it.</p>
        </div>
      )}
      {result?.shipments.length > 0 && <div className="mk-grid">{result.shipments.map(card)}</div>}
    </MarketPage>
  );
}
