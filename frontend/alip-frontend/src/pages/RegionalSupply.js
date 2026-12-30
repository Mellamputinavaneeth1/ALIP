import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import { getCropSupply, getErrorMessage, getRegionalSupply } from '../services/api';
import { CropOptions, MarketPage, RegionOptions, kg, placeName, pricePerKg, useMarketLists } from '../components/Market';

const LEVELS = {
  lower: '▼ Lower than usual here',
  usual: '● Usual here',
  higher: '▲ Higher than usual here',
};
const FIXED_RESULTS = { oversupply: 'above', undersupply: 'below', balanced: 'near' };

function season(row) {
  const parts = [];
  if (row.harvest_time === true) parts.push('Harvest time: more supply is normal');
  if (row.harvest_time === false) parts.push('Outside harvest time: less supply is normal');
  if (row.production === 'major') parts.push('A main growing state');
  if (row.production === 'minor') parts.push('Little is grown in this state');
  return parts.length ? parts.join('. ') : 'No information';
}

function Quantity({ row, largest }) {
  return (
    <td data-label="Open supply" title={`${kg(row.quantity_kg)} in ${row.listings} listings`}>
      {kg(row.quantity_kg)}
      <div className="mk-bar"><span style={{ width: `${(row.quantity_kg / largest) * 100}%` }} /></div>
    </td>
  );
}

function Price({ row }) {
  return (
    <td data-label="Average price">
      {pricePerKg(row.average_price)}
      {row.min_price !== row.max_price && (
        <span className="mk-muted">{pricePerKg(row.min_price)} to {pricePerKg(row.max_price)}</span>
      )}
    </td>
  );
}

function RegionTable({ crops }) {
  const largest = Math.max(...crops.map((row) => row.quantity_kg));
  return (
    <table className="mk-table">
      <thead><tr>
        <th>Crop</th><th>Open supply</th><th>Listings</th><th>Average price</th><th>Compared with the past</th><th>Season and area</th>
      </tr></thead>
      <tbody>
        {crops.map((row) => {
          const past = row.comparison;
          return (
            <tr key={row.crop}>
              <td data-label="Crop"><strong>{row.crop_label}</strong></td>
              <Quantity row={row} largest={largest} />
              <td data-label="Listings">{row.listings}</td>
              <Price row={row} />
              <td data-label="Compared with the past">
                {LEVELS[past.level] || 'Not enough data yet'}
                <span className="mk-muted">
                  {past.level === 'unknown'
                    ? `${past.days} of ${past.days_needed} days recorded`
                    : `Usual amount: ${kg(past.usual_kg)}`}
                </span>
              </td>
              <td data-label="Season and area">{season(row)}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

function CropTable({ regions }) {
  const largest = Math.max(...regions.map((row) => row.quantity_kg));
  return (
    <table className="mk-table">
      <thead><tr>
        <th>Region</th><th>Open supply</th><th>Listings</th><th>Average price</th><th>Season and area</th>
      </tr></thead>
      <tbody>
        {regions.map((row) => (
          <tr key={row.region}>
            <td data-label="Region"><strong>{row.region}</strong> <span className="mk-muted">{row.state}</span></td>
            <Quantity row={row} largest={largest} />
            <td data-label="Listings">{row.listings}</td>
            <Price row={row} />
            <td data-label="Season and area">{season(row)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default function RegionalSupply() {
  const lists = useMarketLists();
  const [view, setView] = useState('region');   // region | crop
  const [params] = useSearchParams();           // a notification can link to one region
  const [chosen, setChosen] = useState(params.get('region') || '');
  const [result, setResult] = useState(null);

  useEffect(() => {
    let active = true;
    setResult(null);
    if (chosen) {
      (view === 'region' ? getRegionalSupply(chosen) : getCropSupply(chosen))
        .then((reply) => active && setResult(reply.data))
        .catch((error) => {
          if (!active) return;
          toast.error(getErrorMessage(error, 'Could not load the supply'));
          setChosen('');
        });
    }
    return () => { active = false; };
  }, [view, chosen]);

  const show = (next) => { setResult(null); setChosen(''); setView(next); };
  const rows = result && (view === 'region' ? result.crops : result.regions);
  const name = result && (view === 'region' ? placeName(result.region, result.state) : result.crop_label);

  return (
    <MarketPage title="🗺️ Regional Supply" back="/broker" broker>
      <div className="mk-tabs">
        <button type="button" className="mk-btn" aria-pressed={view === 'region'} onClick={() => show('region')}>One region</button>
        <button type="button" className="mk-btn" aria-pressed={view === 'crop'} onClick={() => show('crop')}>One crop in all regions</button>
      </div>

      <div className="mk-card">
        <label className="mk-field" style={{ maxWidth: 360, margin: 0 }}>
          {view === 'region' ? 'Region' : 'Crop'}
          <select value={chosen} onChange={(event) => setChosen(event.target.value)}>
            <option value="">{view === 'region' ? 'Choose a region' : 'Choose a crop'}</option>
            {view === 'region' ? <RegionOptions states={lists.states} /> : <CropOptions {...lists} />}
          </select>
        </label>
      </div>

      {chosen && !result && <p>Loading...</p>}
      {rows?.length === 0 && (
        <div className="mk-card mk-empty">
          <h2>No open listings for {name}</h2>
          <p>This does not mean there is a shortage. No farmer has an open listing here on ALIP.</p>
        </div>
      )}
      {rows?.length > 0 && (
        <div className="mk-card">
          <h2>{name}</h2>
          <p>
            <strong>{kg(result.total_quantity_kg)}</strong> on offer
            in {rows.length} {view === 'region' ? (rows.length === 1 ? 'crop' : 'crops') : (rows.length === 1 ? 'region' : 'regions')}
          </p>
          <p className="mk-note">ℹ️ {result.note}</p>
          <div className="mk-table-wrap">
            {view === 'region' ? <RegionTable crops={rows} /> : <CropTable regions={rows} />}
          </div>
          {view === 'region' && (
            <details style={{ marginTop: 16 }}>
              <summary>Basic check against fixed limits</summary>
              <p className="mk-muted">
                The alerts use one fixed limit per crop for all of India. The limits are small, so treat the result as a first hint.
              </p>
              {rows.map((row) => (
                <p key={row.crop}>
                  {row.crop_label}: {FIXED_RESULTS[row.fixed_check.result]} the limit of {kg(row.fixed_check.limit_kg)}
                </p>
              ))}
            </details>
          )}
        </div>
      )}
    </MarketPage>
  );
}
