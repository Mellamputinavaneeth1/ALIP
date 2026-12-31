import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ChartColumn, Equal, MapPin, TrendingDown, TrendingUp, Wheat } from 'lucide-react';
import { getCropSupply, getRegionalSupply } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { CropOptions, CropPicture, RegionOptions, count, kg, placeName, pricePerKg, rupees, useMarketLists } from '../components/Market';
import { Badge, Bar, Card, Empty, Field, Loaded, More, Note, Page, Skeleton, Tabs } from '../components/ui';
import useLoad from '../components/useLoad';
import './Supply.css';

const LEVELS = {
  lower: { label: 'Less than usual', icon: TrendingDown, tone: 'info' },
  usual: { label: 'Usual', icon: Equal },
  higher: { label: 'More than usual', icon: TrendingUp, tone: 'warn' },
};
const FIXED_RESULTS = { oversupply: 'above', undersupply: 'below', balanced: 'near' };

function season(row) {
  const parts = [];
  if (row.harvest_time === true) parts.push('Harvest time: more supply is normal');
  if (row.harvest_time === false) parts.push('Outside harvest time: less supply is normal');
  if (row.production === 'major') parts.push('A main growing state');
  if (row.production === 'minor') parts.push('Little is grown in this state');
  return parts.length ? `${parts.join('. ')}.` : 'No information';
}

function Compared({ past }) {
  const level = LEVELS[past.level];
  if (!level) return <>Not enough data yet<span className="muted">{past.days} of {past.days_needed} days recorded</span></>;
  return <><Badge tone={level.tone} icon={level.icon}>{level.label}</Badge><span className="muted">Usual amount: {kg(past.usual_kg)}</span></>;
}

/** The same table for the crops of one region and the regions of one crop. */
function Table({ rows, byRegion, linkTo }) {
  const largest = Math.max(...rows.map((row) => row.quantity_kg));
  return (
    <div className="table-wrap">
      <table className="table table-cards supply-table">
        <thead>
          <tr>
            <th>{byRegion ? 'Region' : 'Crop'}</th><th>Open supply</th><th>Average price</th>{!byRegion && <th>Compared with the past</th>}<th>Season and area</th><th><span className="sr-only">Listings</span></th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={byRegion ? row.region : row.crop}>
              <td className="supply-name">
                <div>
                  {!byRegion && <CropPicture crop={row.crop} />}
                  <p><strong>{byRegion ? row.region : row.crop_label}</strong>{byRegion && <span className="muted">{row.state}</span>}</p>
                </div>
              </td>
              <td data-label="Open supply"><div><strong>{kg(row.quantity_kg)}</strong><Bar share={row.quantity_kg / largest} /></div></td>
              <td data-label="Average price">
                <div>{pricePerKg(row.average_price)}{row.min_price !== row.max_price && <span className="muted">{rupees(row.min_price)} to {rupees(row.max_price)}</span>}</div>
              </td>
              {!byRegion && <td data-label="Compared with the past"><div><Compared past={row.comparison} /></div></td>}
              <td data-label="Season and area">{season(row)}</td>
              <td className="supply-link"><Link className="btn" to={linkTo(row)}>{count(row.listings, 'listing')}</Link></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Result({ data, byRegion }) {
  const rows = byRegion ? data.regions : data.crops;
  const name = byRegion ? data.crop_label : placeName(data.region, data.state);
  if (!rows.length) {
    return (
      <Card className="supply-result">
        <Empty icon={Wheat} title={`No open listing for ${name}`}>
          <p>This does not mean that there is a shortage. No farmer has an open listing here on ALIP.</p>
        </Empty>
      </Card>
    );
  }
  return (
    <Card className="supply-result" title={name}>
      <p><strong className="number">{kg(data.total_quantity_kg)}</strong> on offer in {byRegion ? count(rows.length, 'region') : count(rows.length, 'crop')}</p>
      <Note tone="plain"><p>{data.note}</p></Note>
      <Table
        rows={rows} byRegion={byRegion}
        linkTo={(row) => `/listings?crop=${row.crop}&region=${encodeURIComponent(byRegion ? row.region : data.region)}`}
      />
      {!byRegion && (
        <More label="Basic check against fixed limits">
          <p className="muted">The alerts use one fixed limit per crop for all of India. The limits are small, so treat the result as a first hint.</p>
          <ul className="supply-limits">
            {rows.map((row) => <li key={row.crop}>{row.crop_label}: {FIXED_RESULTS[row.fixed_check.result]} the limit of {kg(row.fixed_check.limit_kg)}</li>)}
          </ul>
        </More>
      )}
    </Card>
  );
}

export default function RegionalSupply() {
  const { user } = useAuth();
  const lists = useMarketLists();
  const [params, setParams] = useSearchParams();   // alerts and the home page link to one region or one crop
  const [view, setView] = useState(params.get('crop') ? 'crop' : 'region');
  const byRegion = view === 'crop';                // one crop is shown by region

  // Without a choice, start with the region of the broker
  const own = Object.keys(lists.states).find((region) => region.toLowerCase() === user.location?.trim().toLowerCase());
  const chosen = byRegion ? params.get('crop') || '' : params.get('region') ?? own ?? '';
  const from = useLoad(() => (byRegion ? getCropSupply(chosen) : getRegionalSupply(chosen)), chosen ? `${view}-${chosen}` : null);
  const choose = (value) => setParams({ [byRegion ? 'crop' : 'region']: value }, { replace: true });

  return (
    <Page title="Supply" intro="What farmers offer on ALIP now, and how it compares with the past.">
      <Tabs label="View" value={view} onChange={(next) => { setView(next); setParams({}, { replace: true }); }} items={[{ id: 'region', label: 'One region', icon: MapPin }, { id: 'crop', label: 'One crop', icon: ChartColumn }]} />
      <Card className="supply-choice">
        <Field label={byRegion ? 'Crop' : 'Region'}>
          <select value={chosen} onChange={(event) => choose(event.target.value)}>
            <option value="">{byRegion ? 'Choose a crop' : 'Choose a region'}</option>
            {byRegion ? <CropOptions {...lists} /> : <RegionOptions states={lists.states} />}
          </select>
        </Field>
      </Card>
      {chosen && (
        <Loaded from={from} what="The supply" waiting={<Card className="supply-result"><Skeleton lines={6} /></Card>}>
          {(data) => <Result data={data} byRegion={byRegion} />}
        </Loaded>
      )}
    </Page>
  );
}
