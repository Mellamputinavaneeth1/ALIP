import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import { ChevronDown, Handshake, Send, ShoppingBasket, SlidersHorizontal, TrendingUp } from 'lucide-react';
import { cancelInterest, getErrorMessage, getMarketListings, getMyRequests, sendInterest } from '../services/api';
import {
  CallButton, CropOptions, CropPicture, RegionOptions, RequestBadge, count, enteredAs, kg, placeName, pricePerKg, rupees, shortDay, statedBy, useMarketLists,
} from '../components/Market';
import { Card, Dialog, Empty, Field, Loaded, Page, Pager, SkeletonCards, Tabs } from '../components/ui';
import useLoad from '../components/useLoad';
import { useOnAlert } from '../context/NotificationContext';
import './Buy.css';

const NO_FILTERS = { crop: '', state: '', region: '', min_price: '', max_price: '', sort: 'newest' };

const stillOpen = (listing) => listing.status === 'available' && listing.has_owner;
const dealRunning = (listing) => listing.my_interest?.status === 'accepted' && listing.status === 'reserved' && !listing.shipped_kg;
const toSend = (listing) => (listing.my_interest?.status === 'accepted' ? listing.quantity_kg - listing.shipped_kg : 0);

function RequestForm({ listing, onClose, onDone }) {
  const [offer, setOffer] = useState('');
  const [message, setMessage] = useState('');
  const [sending, setSending] = useState(false);
  const price = Number(offer) || listing.price_per_kg;

  const send = async (event) => {
    event.preventDefault();
    setSending(true);
    try {
      await sendInterest(listing.id, { offer_price_per_kg: offer, message });
      onDone('Your request is sent. The farmer will decide.');
    } catch (error) {
      toast.error(getErrorMessage(error, 'Your request could not be sent. Please try again.'));
      setSending(false);
    }
  };

  return (
    <Dialog title={`Ask for ${kg(listing.quantity_kg)} of ${listing.crop_label}`} onClose={onClose}>
      <form className="form" onSubmit={send}>
        <p>{listing.farmer_name} in {placeName(listing.region, listing.state)} asks <strong>{pricePerKg(listing.price_per_kg)}</strong>.</p>
        <Field label="Your price per kg in ₹" hint={`Leave it empty to accept ${pricePerKg(listing.price_per_kg)}.`}>
          <input type="number" inputMode="decimal" min="0.01" step="any" value={offer} onChange={(event) => setOffer(event.target.value)} />
        </Field>
        <Field label="Message (optional)" hint="For example when you can collect the crop.">
          <input maxLength={300} value={message} onChange={(event) => setMessage(event.target.value)} />
        </Field>
        <p className="total number"><span>{kg(listing.quantity_kg)} at {pricePerKg(price)}</span><strong>{rupees(price * listing.quantity_kg)}</strong></p>
        <button className="btn btn-main btn-big" disabled={sending}><Send size={20} aria-hidden="true" /> {sending ? 'Sending…' : 'Send the request'}</button>
        <p className="muted small">After a deal you and the farmer see each other's phone number.</p>
      </form>
    </Dialog>
  );
}

/** One line on a computer, so amounts and prices stand below each other. A small block on a phone. */
function OpenListing({ listing, busy, onAsk, onCancel }) {
  const mine = listing.my_interest;
  const stated = statedBy(listing);
  return (
    <li className="buy-row">
      <div className="buy-crop">
        <span className="row-icon"><CropPicture crop={listing.crop} /></span>
        <div className="row-main"><h3>{listing.crop_label}</h3><span>{listing.farmer_name}</span></div>
      </div>
      <p className="buy-place">{listing.region}<small>{listing.state}</small></p>
      <p className="buy-amount number"><strong>{kg(listing.quantity_kg)}</strong>{enteredAs(listing) && <small>{enteredAs(listing)}</small>}</p>
      <p className="buy-price number"><strong>{pricePerKg(listing.price_per_kg)}</strong><small>{rupees(listing.price_per_kg * 100)} per quintal</small></p>
      <p className="buy-more">{stated && <span>{stated}</span>}<small>Listed on {shortDay(listing.created_at)}</small>{listing.expires_at && <small>Ends on {shortDay(listing.expires_at)}</small>}</p>
      <div className="buy-action">
        {mine && <RequestBadge status={mine.status} open={stillOpen(listing)} />}
        {!listing.has_owner && <small>An older listing. Nobody can answer requests.</small>}
        {stillOpen(listing) && mine?.status !== 'pending' && <button type="button" className={mine ? 'btn' : 'btn btn-main'} disabled={busy} onClick={onAsk}>{mine ? 'New request' : 'Send a request'}</button>}
        {mine?.status === 'pending' && <button type="button" className="btn" disabled={busy} onClick={onCancel}>Cancel request</button>}
      </div>
    </li>
  );
}

function OpenListings({ filters, page, lists, busy, onFilter, onPage, onAsk, onCancel, from }) {
  const [more, setMore] = useState(false);
  const used = ['state', 'region', 'min_price', 'max_price'].filter((name) => filters[name] !== '').length;
  const field = (name) => ({ value: filters[name], onChange: (event) => onFilter({ [name]: event.target.value, ...(name === 'state' && { region: '' }) }) });
  const states = [...new Set(Object.values(lists.states))].sort();
  const regions = Object.fromEntries(Object.entries(lists.states).filter(([, state]) => !filters.state || state === filters.state));
  return (
    <>
      <Card className="buy-filters">
        <Field label="Crop"><select {...field('crop')}><option value="">All crops</option><CropOptions {...lists} /></select></Field>
        <Field label="Order">
          <select {...field('sort')}>
            <option value="newest">Newest first</option>
            <option value="price_low">Lowest price</option>
            <option value="price_high">Highest price</option>
            <option value="quantity">Largest quantity</option>
          </select>
        </Field>
        <button type="button" className="btn buy-toggle" aria-expanded={more} onClick={() => setMore(!more)}>
          <SlidersHorizontal size={18} aria-hidden="true" /> {more ? 'Fewer filters' : `Place and price${used ? ` (${used} chosen)` : ''}`} <ChevronDown size={18} aria-hidden="true" />
        </button>
        <div className={more ? 'buy-extra buy-extra-open' : 'buy-extra'}>
          <Field label="State"><select {...field('state')}><option value="">All states</option>{states.map((state) => <option key={state}>{state}</option>)}</select></Field>
          <Field label="Region"><select {...field('region')}><option value="">All regions</option><RegionOptions states={regions} /></select></Field>
          <Field label="Price from ₹/kg"><input type="number" inputMode="decimal" min="0" step="any" {...field('min_price')} /></Field>
          <Field label="Price to ₹/kg"><input type="number" inputMode="decimal" min="0" step="any" {...field('max_price')} /></Field>
        </div>
      </Card>
      <Loaded from={from} what="The listings" waiting={<SkeletonCards count={1} lines={8} className="" />}>
        {({ listings, total, total_quantity_kg: amount, regions: places, pages }) => (listings.length ? (
          <>
            <h2 className="sr-only">Open listings</h2>
            <p className="buy-count"><strong>{count(total, 'listing')}</strong> with {kg(amount)} in {count(places, 'region')}</p>
            <Card className="buy">
              <div className="buy-row buy-head" aria-hidden="true"><span>Crop</span><span>Place</span><span className="buy-amount">Quantity</span><span className="buy-price">Price</span><span>Details</span><span /></div>
              <ul>{listings.map((listing) => <OpenListing key={listing.id} listing={listing} busy={busy} onAsk={() => onAsk(listing)} onCancel={() => onCancel(listing)} />)}</ul>
            </Card>
            <Pager page={page} pages={pages} onChange={onPage} />
          </>
        ) : (
          <Card>
            <Empty icon={ShoppingBasket} title="No listing fits">
              <p>Try fewer filters. New listings appear every day in harvest time.</p>
              <button type="button" className="btn" onClick={() => onFilter(NO_FILTERS)}>Remove all filters</button>
            </Empty>
          </Card>
        ))}
      </Loaded>
    </>
  );
}

function MyRequest({ listing, index, busy, onAsk, onCancel }) {
  const mine = listing.my_interest;
  const accepted = mine.status === 'accepted';
  const left = toSend(listing);
  return (
    <article className="card listing rise" style={{ '--i': index }}>
      <div className="offer-head">
        <span className="row-icon"><CropPicture crop={listing.crop} /></span>
        <div className="row-main"><h3>{listing.crop_label}</h3><span>{listing.farmer_name}, {placeName(listing.region, listing.state)}</span></div>
      </div>
      <p><RequestBadge status={mine.status} open={stillOpen(listing)} /></p>
      <dl className="facts">
        <div><dt>Quantity</dt><dd>{kg(listing.quantity_kg)}{listing.shipped_kg > 0 && <small>{kg(listing.shipped_kg)} in shipments</small>}</dd></div>
        <div><dt>The farmer asks</dt><dd>{pricePerKg(listing.price_per_kg)}</dd></div>
        <div>
          <dt>{accepted ? 'Agreed price' : 'Your offer'}</dt>
          <dd>{accepted ? pricePerKg(listing.agreed_price_per_kg) : (mine.offer_price_per_kg ? pricePerKg(mine.offer_price_per_kg) : "The farmer's price")}{accepted && <small>{rupees(listing.agreed_price_per_kg * listing.quantity_kg)} in total</small>}</dd>
        </div>
      </dl>
      {accepted && <div className="deal"><CallButton name={listing.farmer_name} phone={listing.contact} /></div>}
      {(left > 0 || dealRunning(listing) || mine.status === 'pending' || (stillOpen(listing) && !accepted)) && (
        <div className="actions">
          {left > 0 && <Link className="btn btn-main" to={`/demand?listing=${listing.id}`}><TrendingUp size={18} aria-hidden="true" /> Find a market for {kg(left)}</Link>}
          {dealRunning(listing) && <button type="button" className="btn btn-danger" disabled={busy} onClick={onCancel}>Cancel the deal</button>}
          {mine.status === 'pending' && <button type="button" className="btn" disabled={busy} onClick={onCancel}>Cancel request</button>}
          {stillOpen(listing) && !['pending', 'accepted'].includes(mine.status) && <button type="button" className="btn" disabled={busy} onClick={onAsk}>Send a new request</button>}
        </div>
      )}
    </article>
  );
}

// Deals with goods to send come first, then open requests
const rank = (listing) => (toSend(listing) > 0 ? 0 : listing.my_interest.status === 'pending' ? 1 : stillOpen(listing) ? 2 : 3);

function MyRequests({ from, ...actions }) {
  return (
    <Loaded from={from} what="Your requests" waiting={<SkeletonCards count={2} lines={6} className="cards listings" />}>
      {({ listings }) => (listings.length ? (
        <>
          <h2 className="sr-only">My requests</h2>
          <div className="cards listings">
            {[...listings].sort((a, b) => rank(a) - rank(b)).map((listing, index) => (
              <MyRequest key={listing.id} listing={listing} index={index} busy={actions.busy} onAsk={() => actions.onAsk(listing)} onCancel={() => actions.onCancel(listing)} />
            ))}
          </div>
        </>
      ) : <Card className="listings"><Empty icon={Handshake} title="No requests yet"><p>Choose a listing and send the farmer a request. The answer appears here.</p></Empty></Card>)}
    </Loaded>
  );
}

export default function AllListings() {
  const lists = useMarketLists();
  const [params] = useSearchParams();
  const [view, setView] = useState(params.get('view') === 'requests' ? 'requests' : 'open');
  // Other pages link to one crop or one region
  const [show, setShow] = useState(() => ({ filters: { ...NO_FILTERS, crop: params.get('crop') || '', region: params.get('region') || '' }, page: 1 }));
  const [wanted, setWanted] = useState(show);
  const [asking, setAsking] = useState(null);      // the listing with an open request form
  const [leaving, setLeaving] = useState(null);    // the deal that may be cancelled
  const [busy, setBusy] = useState(false);

  // A short pause, so typing a price does not send a request for every digit
  useEffect(() => {
    const timer = setTimeout(() => setWanted(show), 250);
    return () => clearTimeout(timer);
  }, [show]);

  const open = useLoad(
    () => getMarketListings(Object.fromEntries(Object.entries({ ...wanted.filters, page: wanted.page }).filter(([, value]) => value !== ''))),
    JSON.stringify(wanted),
  );
  const requests = useLoad(getMyRequests);
  const refresh = () => Promise.all([open.reload(true), requests.reload(true)]);
  useOnAlert(refresh);

  const cancel = async (listing) => {
    setBusy(true);
    try {
      await cancelInterest(listing.id);
      toast.success(dealRunning(listing) ? 'The deal is cancelled' : 'Your request is cancelled');
    } catch (error) {
      toast.error(getErrorMessage(error, 'This did not work. Please try again.'));
    }
    setLeaving(null);
    await refresh();
    setBusy(false);
  };

  const actions = { busy, onAsk: setAsking, onCancel: (listing) => (dealRunning(listing) ? setLeaving(listing) : cancel(listing)) };
  const pending = requests.data?.listings.filter((listing) => listing.my_interest.status === 'pending').length;

  return (
    <Page title="Buy crops" intro="Farmers offer these crops. Send a request, and the farmer decides.">
      <Tabs label="Listings" value={view} onChange={setView} items={[{ id: 'open', label: 'Open listings' }, { id: 'requests', label: 'My requests', count: pending }]} />
      {view === 'open' ? (
        <OpenListings
          filters={show.filters} page={show.page} lists={lists} from={open} {...actions}
          onFilter={(change) => setShow({ filters: { ...show.filters, ...change }, page: 1 })} onPage={(page) => setShow({ ...show, page })}
        />
      ) : <MyRequests from={requests} {...actions} />}

      {asking && <RequestForm listing={asking} onClose={() => setAsking(null)} onDone={(message) => { setAsking(null); toast.success(message); refresh(); }} />}
      {leaving && (
        <Dialog title="Cancel the deal?" onClose={() => setLeaving(null)}>
          <p className="strong">{kg(leaving.quantity_kg)} of {leaving.crop_label} from {leaving.farmer_name}</p>
          <p>The farmer is told and can then sell to another broker.</p>
          <div className="actions">
            <button type="button" className="btn btn-main" disabled={busy} onClick={() => cancel(leaving)}>Yes, cancel the deal</button>
            <button type="button" className="btn" disabled={busy} onClick={() => setLeaving(null)}>Keep the deal</button>
          </div>
        </Dialog>
      )}
    </Page>
  );
}
