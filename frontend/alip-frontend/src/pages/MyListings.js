import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import {
  answerBroker, changeListingStatus, getErrorMessage, getMyListings,
} from '../services/api';
import { ListingFacts, MarketPage, StatusBadge, day, pricePerKg, requestLabel } from '../components/Market';

function Request({ request, listing, busy, onAnswer }) {
  return (
    <div className="mk-request">
      <strong>🏪 {request.broker_name}</strong>
      <p>
        {request.offer_price_per_kg ? `Offers ${pricePerKg(request.offer_price_per_kg)}` : 'Accepts your price'}
      </p>
      {request.message && <p>“{request.message}”</p>}
      {request.status === 'pending' ? (
        <div className="mk-actions">
          {listing.status === 'available' && (
            <button type="button" className="mk-btn mk-btn-main" disabled={busy} onClick={() => onAnswer('accept')}>
              Accept
            </button>
          )}
          <button type="button" className="mk-btn" disabled={busy} onClick={() => onAnswer('reject')}>
            Reject
          </button>
        </div>
      ) : (
        <p className="mk-muted">{requestLabel(request.status)}</p>
      )}
      {request.status === 'accepted' && (
        <p>📞 {request.broker_phone || 'This broker has not added a phone number.'}</p>
      )}
    </div>
  );
}

export default function MyListings() {
  const navigate = useNavigate();
  const [listings, setListings] = useState(null);
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [confirmSold, setConfirmSold] = useState(null);

  const load = useCallback(async () => {
    try {
      setListings((await getMyListings()).data.listings);
      setFailed(false);
    } catch (error) {
      setFailed(true);
      toast.error(getErrorMessage(error, 'Could not load your listings'));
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
    setConfirmSold(null);
    await load();
    setBusy(false);
  };

  const card = (listing) => {
    const change = (action, message) => run(changeListingStatus(listing.id, action), message);
    const { status } = listing;
    const button = (label, onClick, main) => (
      <button type="button" className={main ? 'mk-btn mk-btn-main' : 'mk-btn'} disabled={busy} onClick={onClick}>
        {label}
      </button>
    );
    return (
      <article key={listing.id} className="mk-card">
        <div className="mk-card-top"><h3>{listing.crop_label}</h3><StatusBadge status={status} /></div>
        <ListingFacts listing={listing} />
        {status === 'available' && listing.expires_at && (
          <p className="mk-muted">Visible to brokers until {day(listing.expires_at)}</p>
        )}
        {status === 'expired' && <p className="mk-muted">Brokers no longer see it. Renew it if you still have the crop.</p>}
        {listing.agreed_price_per_kg && <p><strong>Agreed price: {pricePerKg(listing.agreed_price_per_kg)}</strong></p>}

        {listing.interests.map((request) => (
          <Request
            key={request.broker_id} request={request} listing={listing} busy={busy}
            onAnswer={(answer) => run(
              answerBroker(listing.id, request.broker_id, answer),
              answer === 'accept' ? 'Accepted. The listing is reserved.' : 'Request rejected'
            )}
          />
        ))}

        {confirmSold === listing.id ? (
          <div className="mk-note mk-note-warn">
            <p>Mark this as sold? It cannot be opened again.</p>
            <div className="mk-actions">
              {button('Yes, it is sold', () => change('sold', 'Marked as sold'), true)}
              {button('Cancel', () => setConfirmSold(null))}
            </div>
          </div>
        ) : (
          <div className="mk-actions">
            {['available', 'expired', 'withdrawn'].includes(status) &&
              button('Edit', () => navigate('/listing', { state: { listing } }))}
            {['expired', 'withdrawn'].includes(status) &&
              button(status === 'expired' ? 'Renew' : 'Put back on sale', () => change('relist', 'Your listing is open again'), true)}
            {['available', 'expired', 'reserved'].includes(status) &&
              button('Mark as sold', () => setConfirmSold(listing.id))}
            {['available', 'expired'].includes(status) &&
              button('Remove', () => change('withdraw', 'Removed. You can put it back on sale later.'))}
            {status === 'reserved' &&
              button('Cancel the deal', () => change('release', 'The listing is open again'))}
          </div>
        )}
      </article>
    );
  };

  return (
    <MarketPage title="🧾 My Listings" back="/farmer">
      <div className="mk-tabs">
        <button type="button" className="mk-btn mk-btn-main" onClick={() => navigate('/listing')}>➕ Add a listing</button>
        <button type="button" className="mk-btn" onClick={load} disabled={busy}>🔄 Refresh</button>
      </div>
      {!listings && <p>{failed ? 'Your listings could not be loaded.' : 'Loading...'}</p>}
      {listings?.length === 0 && (
        <div className="mk-card mk-empty"><h2>No listings yet</h2><p>Add your first crop for brokers to see.</p></div>
      )}
      {listings?.length > 0 && <div className="mk-grid">{listings.map(card)}</div>}
    </MarketPage>
  );
}
