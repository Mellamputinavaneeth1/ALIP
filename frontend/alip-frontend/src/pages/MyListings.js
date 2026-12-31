import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Handshake, PackagePlus, Pencil, RefreshCw, Store, Trash2 } from 'lucide-react';
import { answerBroker, changeListingStatus, getErrorMessage, getMyListings } from '../services/api';
import { CallButton, CropPicture, ListingFacts, RequestBadge, StatusBadge, count, day, kg, placeName, pricePerKg, rupees } from '../components/Market';
import { Badge, Card, Dialog, Empty, LeavingList, LeavingRow, Loaded, More, Note, Page, SkeletonCards, Tabs, Tick } from '../components/ui';
import useLoad from '../components/useLoad';
import { useOnAlert } from '../context/NotificationContext';
import './Sell.css';

const DAY = 24 * 60 * 60 * 1000;
const OPEN = ['available', 'reserved', 'expired'];

// These steps cannot be taken back, or they reach the broker
const QUESTIONS = {
  sold: {
    title: 'Is this crop sold?', text: 'The listing closes and cannot be opened again.',
    yes: 'Yes, it is sold', no: 'Not yet', done: 'Marked as sold',
  },
  release: {
    title: 'Cancel the deal?', text: 'The broker is told. Other brokers can then see your crop again.',
    yes: 'Yes, cancel the deal', no: 'Keep the deal', done: 'The deal is cancelled. Your crop is open again.',
  },
  withdraw: {  // only asked if offers are waiting
    title: 'Remove this listing?', text: 'You can put the crop back on sale later, but the offers do not come back.',
    yes: 'Yes, remove it', no: 'Keep it', done: 'Removed. You find it under Finished.',
  },
};

// Offers for a reserved crop wait in case the deal is cancelled. They cannot be accepted before.
const waitingOffers = (listing) => listing.interests
  .filter((offer) => offer.status === 'pending')
  .map((offer) => ({ ...offer, price: offer.offer_price_per_kg || listing.price_per_kg }))
  .sort((a, b) => b.price - a.price);

const dealOf = (listing) => listing.interests.find((offer) => offer.status === 'accepted');

function comparison(price, asked) {
  if (price === asked) return 'the price you ask';
  return `${rupees(Math.abs(price - asked))} ${price > asked ? 'more' : 'less'} than you ask`;
}

/** One broker's offer beside the farmer's own price. */
function Offer({ offer, listing, best, busy, onAnswer, onRenew }) {
  const ended = listing.status === 'expired';
  return (
    <article className="offer">
      <div className="offer-head">
        <span className="row-icon"><CropPicture crop={listing.crop} /></span>
        <div className="row-main">
          <h3>{offer.broker_name}</h3>
          <span>{kg(listing.quantity_kg)} of {listing.crop_label}, {listing.region}</span>
        </div>
        {best && <Badge tone="good">Best price</Badge>}
      </div>
      <dl className="facts">
        <div><dt>Offer</dt><dd>{pricePerKg(offer.price)}<small>{comparison(offer.price, listing.price_per_kg)}</small></dd></div>
        <div><dt>In total</dt><dd>{rupees(offer.price * listing.quantity_kg)}</dd></div>
      </dl>
      {offer.message && <p className="offer-message">“{offer.message}”</p>}
      {ended && <p className="muted">This listing has ended. Renew it first, then you can accept.</p>}
      <div className="actions">
        {ended
          ? <button type="button" className="btn btn-main" disabled={busy} onClick={onRenew}><RefreshCw size={18} aria-hidden="true" /> Renew the listing</button>
          : <button type="button" className="btn btn-main" disabled={busy} onClick={() => onAnswer('accept')}><Handshake size={20} aria-hidden="true" /> Accept</button>}
        <button type="button" className="btn" disabled={busy} onClick={() => onAnswer('reject')}>Refuse</button>
      </div>
    </article>
  );
}

function Deal({ listing }) {
  const deal = dealOf(listing);
  if (!deal) return null;
  return (
    <div className="deal">
      <p><strong>{listing.status === 'sold' ? 'Sold to' : 'Deal with'} {deal.broker_name}</strong> at {pricePerKg(listing.agreed_price_per_kg)}, {rupees(listing.agreed_price_per_kg * listing.quantity_kg)} in total.</p>
      {listing.shipped_kg > 0 && <p className="muted">{kg(listing.shipped_kg)} of it is in a shipment.</p>}
      <CallButton name={deal.broker_name} phone={deal.broker_phone} />
    </div>
  );
}

function Listing({ listing, index, busy, onChange, onAsk, onRefuse }) {
  const { status } = listing;
  const daysLeft = listing.expires_at ? Math.ceil((new Date(listing.expires_at) - Date.now()) / DAY) : null;
  const endsSoon = status === 'available' && daysLeft !== null && daysLeft <= 2;
  const earlier = listing.interests.filter((offer) => !['pending', 'accepted'].includes(offer.status));
  const waiting = waitingOffers(listing);
  return (
    <article className="card listing rise" style={{ '--i': index }}>
      <div className="offer-head">
        <span className="row-icon"><CropPicture crop={listing.crop} /></span>
        <div className="row-main"><h3>{listing.crop_label}</h3><span>{placeName(listing.region, listing.state)}</span></div>
        <StatusBadge status={status} />
      </div>
      <ListingFacts listing={listing} />
      {status === 'available' && listing.expires_at && (
        <p className={endsSoon ? 'listing-soon' : 'muted'}>
          Brokers can see it until {day(listing.expires_at)}{endsSoon ? `. It ends ${daysLeft <= 1 ? 'within a day' : 'in 2 days'}.` : '.'}
        </p>
      )}
      {status === 'expired' && <p className="listing-soon">Brokers no longer see it. Renew it if you still have the crop.</p>}
      {waiting.length > 0 && status !== 'reserved' && <p className="muted">{count(waiting.length, 'offer')} waiting above</p>}
      <Deal listing={listing} />
      {waiting.length > 0 && status === 'reserved' && (
        <More label={`${count(waiting.length, 'other offer')} waiting`}>
          <p className="muted">You can accept one only if you cancel the deal.</p>
          <ul className="earlier">
            {waiting.map((offer) => (
              <li key={offer.broker_id}>
                <span>{offer.broker_name}, {pricePerKg(offer.price)}</span>
                <button type="button" className="btn" disabled={busy} onClick={() => onRefuse(offer)}>Refuse</button>
              </li>
            ))}
          </ul>
        </More>
      )}
      {earlier.length > 0 && (
        <More label={count(earlier.length, 'earlier request')}>
          <ul className="earlier">
            {earlier.map((offer) => (
              <li key={offer.broker_id}>
                <span>{offer.broker_name}, {offer.offer_price_per_kg ? pricePerKg(offer.offer_price_per_kg) : 'your price'}</span>
                <RequestBadge status={offer.status} />
              </li>
            ))}
          </ul>
        </More>
      )}
      <div className="actions">
        {status === 'withdrawn' && <button type="button" className="btn btn-main" disabled={busy} onClick={() => onChange('relist', 'Your crop is on sale again')}><RefreshCw size={18} aria-hidden="true" /> Put back on sale</button>}
        {(status === 'expired' || endsSoon) && <button type="button" className="btn btn-main" disabled={busy} onClick={() => onChange('relist', 'Renewed. Brokers can see your crop.')}><RefreshCw size={18} aria-hidden="true" /> Renew</button>}
        {['available', 'expired', 'withdrawn'].includes(status) && <Link className="btn" to="/listing" state={{ listing }}><Pencil size={18} aria-hidden="true" /> Edit</Link>}
        {OPEN.includes(status) && <button type="button" className="btn" disabled={busy} onClick={() => onAsk('sold')}>Mark as sold</button>}
        {['available', 'expired'].includes(status) && <button type="button" className="btn btn-danger" disabled={busy} onClick={() => (waiting.length ? onAsk('withdraw') : onChange('withdraw', QUESTIONS.withdraw.done))}><Trash2 size={18} aria-hidden="true" /> Remove</button>}
        {status === 'reserved' && !listing.shipped_kg && <button type="button" className="btn btn-danger" disabled={busy} onClick={() => onAsk('release')}>Cancel the deal</button>}
      </div>
    </article>
  );
}

function Agreed({ listing, onClose }) {
  const deal = dealOf(listing);
  return (
    <Dialog title="The deal is agreed" onClose={onClose}>
      <div className="agreed">
        <Tick />
        <p><strong>{deal.broker_name}</strong> buys {kg(listing.quantity_kg)} of {listing.crop_label} at {pricePerKg(listing.agreed_price_per_kg)}. That is <strong>{rupees(listing.agreed_price_per_kg * listing.quantity_kg)}</strong> in total.</p>
        <p className="muted">Call to agree on the day, the place and the payment. Other brokers no longer see this crop.</p>
        <CallButton name={deal.broker_name} phone={deal.broker_phone} />
        <button type="button" className="btn btn-wide" onClick={onClose}>Done</button>
      </div>
    </Dialog>
  );
}

export default function MyListings() {
  const from = useLoad(getMyListings);
  const [tab, setTab] = useState('open');
  const [busy, setBusy] = useState(false);
  const [question, setQuestion] = useState(null);  // { action, listing }
  const [agreed, setAgreed] = useState(null);      // the listing whose offer was just accepted
  const { reload } = from;
  useOnAlert(() => reload(true));

  const run = async (request, message) => {
    setBusy(true);
    let reply = null;
    try {
      reply = await request;
      if (message) toast.success(message);
    } catch (error) {
      toast.error(getErrorMessage(error, 'This did not work. Please try again.'));
    }
    setQuestion(null);
    await reload(true);
    setBusy(false);
    return reply;
  };
  const change = (listing) => (action, message) => run(changeListingStatus(listing.id, action), message);
  const answer = async (listing, offer, decision) => {
    const reply = await run(answerBroker(listing.id, offer.broker_id, decision), decision === 'reject' && 'The broker is told that you refused');
    if (reply && decision === 'accept') setAgreed(reply.data.listing);
  };

  const addButton = <Link className="btn btn-main" to="/listing"><PackagePlus size={20} aria-hidden="true" /> Sell a crop</Link>;
  return (
    <Page title="Your crops for sale" intro="Brokers see your open listings and send you offers. You decide." actions={addButton}>
      <Loaded from={from} what="Your listings" waiting={<SkeletonCards count={3} />}>
        {({ listings }) => {
          if (!listings.length) {
            return <Card><Empty icon={Store} title="Nothing for sale yet"><p>Add your first crop. Brokers in ALIP can then see it and send you an offer.</p>{addButton}</Empty></Card>;
          }
          const offers = listings.filter((listing) => ['available', 'expired'].includes(listing.status)).flatMap((listing) => waitingOffers(listing).map((offer, i, all) => ({ ...offer, listing, best: i === 0 && all.length > 1 && offer.price > all[1].price })));
          const open = listings.filter((listing) => OPEN.includes(listing.status));
          const finished = listings.filter((listing) => !OPEN.includes(listing.status));
          const shown = tab === 'open' ? open : finished;
          return (
            <>
              <LeavingList>
                {offers.length > 0 && (
                  <LeavingRow key="offers" className="offers">
                    <Card title={`${count(offers.length, 'offer')} ${offers.length === 1 ? 'needs' : 'need'} your answer`} icon={Store} className="needs-you">
                      <LeavingList>
                        {offers.map(({ listing, best, ...offer }) => (
                          <LeavingRow key={`${listing.id}-${offer.broker_id}`}>
                            <Offer offer={offer} listing={listing} best={best} busy={busy} onAnswer={(decision) => answer(listing, offer, decision)} onRenew={() => change(listing)('relist', 'Renewed. You can now accept the offer.')} />
                          </LeavingRow>
                        ))}
                      </LeavingList>
                      <p className="muted offers-note">After you accept, the crop is reserved for this broker and you see each other's phone number.</p>
                    </Card>
                  </LeavingRow>
                )}
              </LeavingList>

              <h2 className="sr-only">Your listings</h2>
              <Tabs label="Listings" value={tab} onChange={setTab} items={[{ id: 'open', label: 'On sale', count: open.length }, { id: 'finished', label: 'Finished', count: finished.length }]} />
              {shown.length > 0
                ? <div className="cards listings" key={tab}>{shown.map((listing, index) => <Listing key={listing.id} listing={listing} index={index} busy={busy} onChange={change(listing)} onAsk={(action) => setQuestion({ action, listing })} onRefuse={(offer) => answer(listing, offer, 'reject')} />)}</div>
                : <Empty icon={Store} title={tab === 'open' ? 'Nothing is on sale at the moment' : 'Nothing is finished yet'}><p>{tab === 'open' ? 'Add a crop, or put one back on sale under Finished.' : 'Sold and removed listings appear here.'}</p></Empty>}
            </>
          );
        }}
      </Loaded>

      {question && (
        <Dialog title={QUESTIONS[question.action].title} onClose={() => setQuestion(null)}>
          <p className="strong">{kg(question.listing.quantity_kg)} of {question.listing.crop_label} in {question.listing.region}</p>
          <p>{QUESTIONS[question.action].text}</p>
          {question.action !== 'release' && waitingOffers(question.listing).length > 0 && (
            <Note tone="warn"><p>{count(waitingOffers(question.listing).length, 'waiting offer')} will be closed, and the {waitingOffers(question.listing).length === 1 ? 'broker is' : 'brokers are'} told.</p></Note>
          )}
          <div className="actions">
            <button type="button" className="btn btn-main" disabled={busy} onClick={() => change(question.listing)(question.action, QUESTIONS[question.action].done)}>{QUESTIONS[question.action].yes}</button>
            <button type="button" className="btn" disabled={busy} onClick={() => setQuestion(null)}>{QUESTIONS[question.action].no}</button>
          </div>
        </Dialog>
      )}
      {agreed && <Agreed listing={agreed} onClose={() => setAgreed(null)} />}
    </Page>
  );
}
