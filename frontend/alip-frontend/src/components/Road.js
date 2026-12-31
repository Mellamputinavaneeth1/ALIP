import React from 'react';
import { Check, Truck, X } from 'lucide-react';
import { shortDay } from './Market';
import './Road.css';

/** A shipment as a road. The truck drives once to the step that has been reached. */
export default function Road({ shipment }) {
  const { status, partner } = shipment;
  const steps = [
    { name: 'Created', time: shipment.created_at },
    ...(partner ? [{ name: 'Accepted', time: shipment.accepted_at }] : []),
    { name: 'Sent', time: shipment.sent_at },
    { name: 'Arrived', time: shipment.delivered_at },
  ];
  const reached = steps.reduce((last, step, index) => (step.time ? index : last), 0);
  const cancelled = status === 'cancelled';
  // On the way, the truck stands between "Sent" and "Arrived"
  const place = (status === 'in_transit' ? reached + 0.5 : reached) / (steps.length - 1);

  return (
    <div className={`road ${cancelled ? 'road-cancelled' : ''}`} style={{ '--at': place, '--steps': steps.length }}>
      <div className="road-line" aria-hidden="true">
        <span className="road-done" />
        <span className="road-truck">{cancelled ? <X size={18} /> : status === 'delivered' ? <Check size={18} /> : <Truck size={18} />}</span>
      </div>
      <ol>
        {steps.map((step) => (
          <li key={step.name} className={step.time ? 'road-past' : ''}>
            <strong>{step.name}</strong>
            <span>{step.time ? shortDay(step.time) : <span className="sr-only">not yet</span>}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}
