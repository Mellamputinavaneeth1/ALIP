import React, { useEffect, useState } from 'react';
import toast from 'react-hot-toast';
import { Ban, Check, CircleCheck, CircleX, Handshake, Hourglass, Pencil, Phone, RefreshCw, Sprout } from 'lucide-react';
import { getCrops, getErrorMessage, getRegions } from '../services/api';
import { Badge } from './ui';
import './Market.css';

/* Units, words and signs of the market pages */

export const kg = (value) => `${Number(value).toLocaleString('en-IN', { maximumFractionDigits: 2 })} kg`;

/** ₹12 or ₹13.50, never ₹13.5 */
export function rupees(value) {
  const rounded = Math.round(Number(value) * 100) / 100;
  return `₹${rounded.toLocaleString('en-IN', { minimumFractionDigits: Number.isInteger(rounded) ? 0 : 2, maximumFractionDigits: 2 })}`;
}

export const pricePerKg = (value) => `${rupees(value)}/kg`;

export const signedRupees = (value) => `${value < 0 ? '−' : '+'}${rupees(Math.abs(value))}`;

export const day = (value) =>
  new Date(value).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });

export const shortDay = (value) => new Date(value).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });

export const placeName = (region, state) => (state && state !== region ? `${region}, ${state}` : region);

export const count = (number, one, many = `${one}s`) => `${number} ${number === 1 ? one : many}`;

// Pictures help people who read little. The name always stands beside them, because older phones lack some of them.
// Pepper means bell pepper: the leaf check does not know chilli.
const PICTURES = {
  rice: '🌾', wheat: '🌾', maize: '🌽', corn: '🌽', groundnut: '🥜', tomato: '🍅', banana: '🍌', potato: '🥔',
  onion: '🧅', pepper: '🫑', sugarcane: '🎋',
};

export const CropPicture = ({ crop, size = 24 }) => (
  PICTURES[crop]
    ? <span className="crop-picture" aria-hidden="true">{PICTURES[crop]}</span>
    : <Sprout size={size} aria-hidden="true" />
);

/** The label of the server, or the name with a capital letter until the labels are loaded. */
export const cropName = (crop, labels) => labels?.[crop] || crop.charAt(0).toUpperCase() + crop.slice(1);

const STATUS = {
  available: { label: 'Open', tone: 'good', icon: CircleCheck },
  reserved: { label: 'Reserved', tone: 'info', icon: Handshake },
  sold: { label: 'Sold', icon: Check },
  withdrawn: { label: 'Removed', icon: Ban },
  expired: { label: 'Ended', tone: 'warn', icon: Hourglass },
};

export function StatusBadge({ status }) {
  const { label = status, tone, icon } = STATUS[status] || {};
  return <Badge tone={tone} icon={icon}>{label}</Badge>;
}

const REQUESTS = {
  pending: { label: 'Waiting for the farmer', tone: 'warn', icon: Hourglass },
  accepted: { label: 'Accepted', tone: 'good', icon: Handshake },
  rejected: { label: 'Not accepted', tone: 'bad', icon: CircleX },
  cancelled: { label: 'Cancelled', icon: Ban },
  closed: { label: 'Listing closed', icon: Ban },
  reopened: { label: 'Back on sale', tone: 'info', icon: RefreshCw },
  outdated: { label: 'The farmer changed the listing', tone: 'warn', icon: Pencil },
};

/** `open`: brokers can ask for this crop, perhaps again. */
export function RequestBadge({ status, open }) {
  const { label = status, tone, icon } = REQUESTS[status === 'closed' && open ? 'reopened' : status] || {};
  return <Badge tone={tone} icon={icon}>{label}</Badge>;
}

export const requestLabel = (status) => REQUESTS[status]?.label || status;

/** Phone numbers appear only after a deal, so a call is then the next step. */
export const CallButton = ({ name, phone }) => (phone
  ? <a className="btn btn-call" href={`tel:${phone.replace(/[^\d+]/g, '')}`}><Phone size={18} aria-hidden="true" /> Call {name}: {phone}</a>
  : <p className="muted">{name} has not added a phone number.</p>);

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
      .catch((error) => active && toast.error(getErrorMessage(error, 'The crops and regions could not be loaded')));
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

/** How the farmer entered the quantity, if it was not in kg. */
export function enteredAs(listing) {
  if (!listing.entered_unit || listing.entered_unit === 'kg') return null;
  const unit = `${listing.entered_quantity} ${listing.entered_unit}${listing.entered_quantity === 1 ? '' : 's'}`;
  return listing.kg_per_container ? `${unit} of ${listing.kg_per_container} kg` : unit;
}

export const statedBy = (listing) => [
  listing.variety && `Variety: ${listing.variety}`,
  listing.quality && `Quality: ${listing.quality}`,
  listing.moisture_percent != null && `Moisture: ${listing.moisture_percent}%`,
].filter(Boolean).join(' · ');

/** Quantity, price and the details the farmer stated. */
export function ListingFacts({ listing }) {
  const stated = statedBy(listing);
  return (
    <>
      <dl className="facts">
        <div><dt>Quantity</dt><dd>{kg(listing.quantity_kg)}{enteredAs(listing) && <small>{enteredAs(listing)}</small>}</dd></div>
        <div><dt>Your price</dt><dd>{pricePerKg(listing.price_per_kg)}<small>{rupees(listing.price_per_kg * 100)} per quintal</small></dd></div>
      </dl>
      {stated && <p className="muted">{stated}</p>}
    </>
  );
}
