import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import {
  cancelInterest, getErrorMessage, getMarketListings, getMyRequests, sendInterest,
} from '../services/api';
import {
  CropOptions, ListingFacts, MarketPage, RegionOptions, StatusBadge,
  day, kg, pricePerKg, requestLabel, useMarketLists,
} from '../components/Market';

const NO_FILTERS = { crop: '', state: '', region: '', min_price: '', max_price: '', sort: 'newest' };

function RequestForm({ listing, busy, onSend, onCancel }) {
  const [offer, setOffer] = useState('');
  const [message, setMessage] = useState('');
  return (
    <form className="mk-request" onSubmit={(event) => {
      event.preventDefault();
      onSend({ offer_price_per_kg: offer, message });
    }}>
      <label className="mk-field">
        Your price per kg (₹)
        <input type="number" min="0" step="any" value={offer} onChange={(e) => setOffer(e.target.value)}
          placeholder={`Empty = ${listing.price_per_kg}`} />
      </label>
      <label className="mk-field">
        Message
        <input maxLength={300} value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Optional" />
      </label>
      <div className="mk-actions">
        <button className="mk-btn mk-btn-broker" disabled={busy}>Send request</button>
        <button type="button" className="mk-btn" onClick={onCancel}>Close</button>
      </div>
    </form>
  );
}

export default function AllListings() {
  const navigate = useNavigate();
  const lists = useMarketLists();
  const [params] = useSearchParams();
  const [view, setView] = useState(params.get('view') === 'requests' ? 'requests' : 'open');
  const [filters, setFilters] = useState(NO_FILTERS);
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [failed, setFailed] = useState(false);
  const [asking, setAsking] = useState(null);        // id of the listing with an open form
  const [busy, setBusy] = useState(false);
  const latest = useRef(0);

  const load = useCallback(async () => {
    const number = ++latest.current;  // ignore an older, slower reply
    try {
      const wanted = Object.fromEntries(Object.entries({ ...filters, page }).filter(([, value]) => value !== ''));
      const reply = await (view === 'open' ? getMarketListings(wanted) : getMyRequests());
      if (number === latest.current) { setResult(reply.data); setFailed(false); }
    } catch (error) {
      if (number === latest.current) {
        setFailed(true);
        toast.error(getErrorMessage(error, 'Could not load the listings'));
      }
    }
  }, [view, filters, page]);

  // A short pause, so typing a price does not send a request for every digit
  useEffect(() => {
    const timer = setTimeout(load, 250);
    return () => clearTimeout(timer);
  }, [load]);

  const change = (name) => (event) => {
    const { value } = event.target;
    setFilters((current) => ({
      ...current, [name]: value,
      ...(name === 'state' && { region: '' }),
    }));
    setPage(1);
  };
  const show = (next) => { setResult(null); setAsking(null); setPage(1); setView(next); };

  const run = async (request, message) => {
    setBusy(true);
    try {
      await request;
      toast.success(message);
      setAsking(null);
    } catch (error) {
      toast.error(getErrorMessage(error, 'This did not work. Please try again.'));
    }
    await load();
    setBusy(false);
  };

  const stateNames = [...new Set(Object.values(lists.states))].sort();
  const regionsShown = Object.fromEntries(
    Object.entries(lists.states).filter(([, state]) => !filters.state || state === filters.state)
  );

  const card = (listing) => {
    const mine = listing.my_interest;
    const open = listing.status === 'available' && listing.has_owner;
    const canCancel = mine && (mine.status === 'pending' || (mine.status === 'accepted' && listing.status === 'reserved' && !listing.shipped_kg));
    const toSend = mine?.status === 'accepted' ? listing.quantity_kg - listing.shipped_kg : 0;
    return (
      <article key={listing.id} className="mk-card">
        <div className="mk-card-top"><h3>{listing.crop_label}</h3><StatusBadge status={listing.status} /></div>
        <p>👨‍🌾 {listing.farmer_name}</p>
        <ListingFacts listing={listing} />
        <p className="mk-muted">Listed on {day(listing.created_at)}</p>
        {mine && (
          <div className="mk-request">
            <strong>{requestLabel(mine.status)}</strong>
            <p>Your offer: {mine.offer_price_per_kg ? pricePerKg(mine.offer_price_per_kg) : 'the asking price'}</p>
            {mine.status === 'accepted' && (
              <>
                <p>Agreed price: <strong>{pricePerKg(listing.agreed_price_per_kg)}</strong></p>
                <p>📞 {listing.contact || 'This farmer has not added a phone number.'}</p>
              </>
            )}
          </div>
        )}
        {!listing.has_owner && <p className="mk-muted">An older listing without an owner. Nobody can answer requests.</p>}
        {asking === listing.id ? (
          <RequestForm
            listing={listing} busy={busy} onCancel={() => setAsking(null)}
            onSend={(data) => run(sendInterest(listing.id, data), 'Request sent. The farmer will decide.')}
          />
        ) : (
          <div className="mk-actions">
            {toSend > 0 && (
              <button type="button" className="mk-btn mk-btn-broker" onClick={() => navigate(`/demand?listing=${listing.id}`)}>
                Find a market for {kg(toSend)}
              </button>
            )}
            {open && mine?.status !== 'pending' && (
              <button type="button" className="mk-btn mk-btn-broker" disabled={busy} onClick={() => setAsking(listing.id)}>
                {mine ? 'Send a new request' : "I'm interested"}
              </button>
            )}
            {canCancel && (
              <button type="button" className="mk-btn" disabled={busy}
                onClick={() => run(cancelInterest(listing.id), 'Request cancelled')}>
                {mine.status === 'accepted' ? 'Cancel the deal' : 'Cancel request'}
              </button>
            )}
          </div>
        )}
      </article>
    );
  };

  return (
    <MarketPage title="📦 Crop Listings" back="/broker" broker>
      <div className="mk-tabs">
        <button type="button" className="mk-btn" aria-pressed={view === 'open'} onClick={() => show('open')}>Open listings</button>
        <button type="button" className="mk-btn" aria-pressed={view === 'requests'} onClick={() => show('requests')}>My requests</button>
        <button type="button" className="mk-btn" onClick={load}>🔄 Refresh</button>
      </div>

      {view === 'open' && (
        <div className="mk-card">
          <div className="mk-filters">
            <label className="mk-field">Crop
              <select value={filters.crop} onChange={change('crop')}>
                <option value="">All crops</option><CropOptions {...lists} />
              </select>
            </label>
            <label className="mk-field">State
              <select value={filters.state} onChange={change('state')}>
                <option value="">All states</option>
                {stateNames.map((state) => <option key={state}>{state}</option>)}
              </select>
            </label>
            <label className="mk-field">Region
              <select value={filters.region} onChange={change('region')}>
                <option value="">All regions</option><RegionOptions states={regionsShown} />
              </select>
            </label>
            <label className="mk-field">Lowest price (₹/kg)
              <input type="number" min="0" step="any" value={filters.min_price} onChange={change('min_price')} />
            </label>
            <label className="mk-field">Highest price (₹/kg)
              <input type="number" min="0" step="any" value={filters.max_price} onChange={change('max_price')} />
            </label>
            <label className="mk-field">Sort by
              <select value={filters.sort} onChange={change('sort')}>
                <option value="newest">Newest first</option>
                <option value="price_low">Lowest price</option>
                <option value="price_high">Highest price</option>
                <option value="quantity">Largest quantity</option>
              </select>
            </label>
          </div>
          {result?.total != null && (
            <p>
              <strong>{result.total}</strong> open listings, <strong>{kg(result.total_quantity_kg)}</strong> in total,
              in {result.regions} {result.regions === 1 ? 'region' : 'regions'}
            </p>
          )}
        </div>
      )}

      {!result && <p>{failed ? 'The listings could not be loaded.' : 'Loading...'}</p>}
      {result?.listings.length === 0 && (
        <div className="mk-card mk-empty">
          <h2>{view === 'open' ? 'No listings match' : 'No requests yet'}</h2>
          <p>{view === 'open' ? 'Try fewer filters.' : 'Open a listing and choose "I\'m interested".'}</p>
        </div>
      )}
      {result?.listings.length > 0 && <div className="mk-grid">{result.listings.map(card)}</div>}

      {view === 'open' && result?.pages > 1 && (
        <div className="mk-actions" style={{ justifyContent: 'center', alignItems: 'center', marginTop: 24 }}>
          <button type="button" className="mk-btn" disabled={result.page <= 1} onClick={() => setPage(result.page - 1)}>← Previous</button>
          <span>Page {result.page} of {result.pages}</span>
          <button type="button" className="mk-btn" disabled={result.page >= result.pages} onClick={() => setPage(result.page + 1)}>Next →</button>
        </div>
      )}
    </MarketPage>
  );
}
