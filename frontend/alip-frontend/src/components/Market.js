import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { getCrops, getErrorMessage, getRegions } from '../services/api';
import './Market.css';

export const kg = (value) => `${Number(value).toLocaleString('en-IN', { maximumFractionDigits: 2 })} kg`;

export const rupees = (value) => `₹${Number(value).toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;

export const pricePerKg = (value) => `${rupees(value)}/kg`;

export const day = (value) =>
  new Date(value).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });

export const placeName = (region, state) =>
  (state && state !== region ? `${region}, ${state}` : region);

const STATUS_LABELS = {
  available: '🟢 Open', reserved: '🤝 Reserved', sold: '✅ Sold',
  withdrawn: '⏸ Removed', expired: '⌛ Expired',
};

const REQUEST_LABELS = {
  pending: '⏳ Waiting for the farmer', accepted: '🤝 Accepted', rejected: '✖ Not accepted',
  cancelled: '✖ Cancelled', closed: '✖ Listing closed', outdated: '✏️ The farmer changed the listing',
};

export const StatusBadge = ({ status }) => (
  <span className={`mk-badge mk-badge-${status}`}>{STATUS_LABELS[status] || status}</span>
);

export const requestLabel = (status) => REQUEST_LABELS[status] || status;

export function MarketPage({ title, back, broker, children }) {
  const navigate = useNavigate();
  return (
    <div className="mk-page">
      <header className={broker ? 'mk-header mk-header-broker' : 'mk-header'}>
        <button type="button" className="mk-back" onClick={() => navigate(back)}>← Back</button>
        <h1>{title}</h1>
      </header>
      <main className="mk-content">{children}</main>
    </div>
  );
}

/** The crops and regions that ALIP supports, for the dropdowns. */
export function useMarketLists() {
  const [lists, setLists] = useState({ crops: [], labels: {}, states: {} });
  useEffect(() => {
    let active = true;
    Promise.all([getCrops(), getRegions()])
      .then(([crops, regions]) => {
        if (active) {
          setLists({ crops: crops.data.crops, labels: crops.data.labels, states: regions.data.states });
        }
      })
      .catch((error) => active && toast.error(getErrorMessage(error, 'Could not load crops and regions')));
    return () => { active = false; };
  }, []);
  return lists;
}

/** Regions grouped by state. */
export function RegionOptions({ states }) {
  const groups = {};
  Object.entries(states).forEach(([region, state]) => {
    groups[state] = [...(groups[state] || []), region];
  });
  return Object.keys(groups).sort().map((state) => (
    <optgroup key={state} label={state}>
      {groups[state].sort().map((region) => <option key={region} value={region}>{region}</option>)}
    </optgroup>
  ));
}

export const CropOptions = ({ crops, labels }) =>
  crops.map((crop) => <option key={crop} value={crop}>{labels[crop] || crop}</option>);

/** Quantity, price and the details the farmer stated. */
export function ListingFacts({ listing }) {
  const stated = [
    listing.variety && `Variety: ${listing.variety}`,
    listing.quality && `Quality: ${listing.quality}`,
    listing.moisture_percent != null && `Moisture: ${listing.moisture_percent}%`,
  ].filter(Boolean);
  const inOtherUnit = listing.entered_unit && listing.entered_unit !== 'kg';
  return (
    <>
      <p>📍 {placeName(listing.region, listing.state)}</p>
      <p>
        ⚖️ {kg(listing.quantity_kg)}
        {inOtherUnit && (
          <span className="mk-muted">
            {' '}({listing.entered_quantity} {listing.entered_unit}{listing.entered_quantity === 1 ? '' : 's'}
            {listing.kg_per_container ? ` of ${listing.kg_per_container} kg` : ''})
          </span>
        )}
      </p>
      <p>
        💰 {pricePerKg(listing.price_per_kg)}
        <span className="mk-muted"> ({rupees(listing.price_per_kg * 100)} per quintal)</span>
      </p>
      {stated.length > 0 && <p className="mk-muted">Stated by the farmer: {stated.join(' · ')}</p>}
    </>
  );
}
