import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Camera, Clock, Leaf, MapPin, PackagePlus, Phone, Store } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import {
  getActiveDiseaseScans, getErrorMessage, getMyListings, getNotifications, getWeatherDashboard, updateMyProfile,
} from '../services/api';
import FieldScene from '../components/FieldScene';
import { CropPicture, StatusBadge, count, kg, pricePerKg } from '../components/Market';
import NewestAlerts from '../components/NewestAlerts';
import { Badge, Card, CardLink, Failed, Field, Loaded, Note, Page, Row, Skeleton } from '../components/ui';
import useLoad from '../components/useLoad';
import { ANSWERS, WORK, formatDay, formatWindow, greeting, hourInIndia, isNightHour, todayInIndia } from '../components/weather';
import './Home.css';

const DAY = 24 * 60 * 60 * 1000;

function PlaceForm() {
  const { updateUser } = useAuth();
  const [place, setPlace] = useState('');
  const [saving, setSaving] = useState(false);
  const save = async (event) => {
    event.preventDefault();
    setSaving(true);
    try {
      const { data } = await updateMyProfile({ location: place.trim() });
      updateUser({ location: data.location || '' });
    } catch (error) {
      toast.error(getErrorMessage(error, 'Your place could not be saved'));
      setSaving(false);
    }
  };
  return (
    <Card title="Where is your farm?" icon={MapPin}>
      <p>ALIP then shows the weather, the right time to spray and prices near you.</p>
      <form className="place-form" onSubmit={save}>
        <Field label="City or district"><input required minLength={2} maxLength={100} value={place} onChange={(event) => setPlace(event.target.value)} /></Field>
        <button className="btn btn-main" disabled={saving}>{saving ? 'Saving…' : 'Save'}</button>
      </form>
    </Card>
  );
}

function Today({ weather, night }) {
  const { data, error } = weather;
  if (error) {
    return (
      <Card title="Weather today">
        <Failed what="The weather" error={error} onRetry={weather.reload} />
        <p className="muted">Is the place wrong? <Link to="/profile">Change it in your profile</Link></p>
      </Card>
    );
  }
  const now = data?.current;
  return (
    <section className="card today rise" aria-label="Weather and field work today">
      <div className={night ? 'today-sky today-night' : 'today-sky'}>
        <FieldScene key={now?.condition_group} weather={now?.condition_group || 'Clear'} night={night} />
        {now && (
          <div className="today-now">
            <p>{data.location}</p>
            <p className="today-temp">{Math.round(now.temperature)}°</p>
            <p className="strong">{now.condition}</p>
            <p>{now.rain_today > 0 ? `${now.rain_today} mm of rain today` : 'No rain today'}</p>
          </div>
        )}
      </div>
      {!data ? <div className="today-wait"><Skeleton lines={4} /></div> : (
        <>
          <ul className="answers">
            {['spraying', 'irrigation', 'harvesting'].map((name) => {
              const work = data.operations[name];
              const { icon: Icon, label } = WORK[name];
              const answer = ANSWERS[work.status];
              return (
                <li key={name}>
                  <span className="row-icon"><Icon size={24} aria-hidden="true" /></span>
                  <div className="answer-text"><strong>{label}</strong><p>{work.explanation}</p></div>
                  <Badge tone={answer.tone} icon={answer.icon}>{answer.label}</Badge>
                </li>
              );
            })}
          </ul>
          <div className="today-foot">
            <p><Clock size={18} aria-hidden="true" /><span>Next good time to spray: <strong>{formatWindow(data.best_spray_window)}</strong></span></p>
            <CardLink to="/weather">All weather advice</CardLink>
          </div>
        </>
      )}
    </section>
  );
}

function Offers({ listings }) {
  const offers = listings
    .filter((listing) => listing.status === 'available')
    .flatMap((listing) => listing.interests.filter((offer) => offer.status === 'pending').map((offer) => ({ ...offer, listing })));
  if (!offers.length) return null;
  return (
    <Card title={`${count(offers.length, 'offer')} ${offers.length === 1 ? 'needs' : 'need'} your answer`} icon={Store} className="needs-you" index={2} action={<CardLink to="/my-listings">Answer</CardLink>}>
      <div className="rows">
        {offers.slice(0, 4).map((offer) => (
          <Row
            key={`${offer.listing.id}-${offer.broker_id}`} to="/my-listings" picture={<CropPicture crop={offer.listing.crop} />}
            title={offer.offer_price_per_kg ? `${offer.broker_name} offers ${pricePerKg(offer.offer_price_per_kg)}` : `${offer.broker_name} accepts your price`}
            text={`${kg(offer.listing.quantity_kg)} of ${offer.listing.crop_label}. You ask ${pricePerKg(offer.listing.price_per_kg)}.`}
          />
        ))}
      </div>
    </Card>
  );
}

function endText(listing) {
  if (listing.status === 'expired') return 'Brokers no longer see it. Renew it if you still have the crop.';
  const days = Math.ceil((new Date(listing.expires_at) - Date.now()) / DAY);
  const base = `${kg(listing.quantity_kg)} at ${pricePerKg(listing.agreed_price_per_kg || listing.price_per_kg)}`;
  return listing.status === 'available' && days <= 2 ? `${base}. Ends ${days <= 1 ? 'today' : 'tomorrow'}.` : base;
}

function ForSale({ from }) {
  return (
    <Card title="Your crops for sale" icon={Store} index={3} action={<CardLink to="/my-listings">All</CardLink>}>
      <Loaded from={from} what="Your listings">
        {({ listings }) => {
          const open = listings.filter(({ status }) => ['available', 'reserved', 'expired'].includes(status));
          if (!open.length) return <p className="muted">Nothing is for sale at the moment.</p>;
          return (
            <div className="rows">
              {open.slice(0, 4).map((listing) => (
                <Row key={listing.id} to="/my-listings" picture={<CropPicture crop={listing.crop} />} title={listing.crop_label}
                  text={endText(listing)} end={<StatusBadge status={listing.status} />} />
              ))}
            </div>
          );
        }}
      </Loaded>
    </Card>
  );
}

function LeafProblems({ scans }) {
  const open = scans.filter((scan) => scan.feedback !== 'no');  // the farmer said the result was wrong
  if (!open.length) return null;
  return (
    <Card title="Leaf problems to follow up" icon={Leaf} index={2}>
      <div className="rows">
        {open.slice(0, 3).map((scan) => {
          const [crop, disease] = scan.disease.split(' - ');
          return (
            <Row key={scan.scan_id} to="/weather" picture={<CropPicture crop={scan.crop} />}
              title={scan.certainty === 'likely' ? `${crop}: likely ${disease}` : `${crop}: this may be ${disease}`}
              text={`Checked on ${formatDay(scan.created_at)}. See what to do.`} />
          );
        })}
      </div>
    </Card>
  );
}

export default function FarmerDashboard() {
  const { user } = useAuth();
  const place = user.location?.trim();
  const weather = useLoad(() => getWeatherDashboard(place), place || null);
  const listings = useLoad(getMyListings);
  const scans = useLoad(getActiveDiseaseScans);
  const alerts = useLoad(() => getNotifications({ unread_only: true, page: 1 }));

  return (
    <Page title={`${greeting()}, ${user.full_name}`} intro={todayInIndia()}>
      <div className="columns">
        <div className="stack">
          {weather.data?.alerts.map((alert) => (
            <Note key={alert.title} tone={alert.type === 'danger' ? 'bad' : 'warn'} title={alert.title} role="alert"><p>{alert.message} {alert.action}</p></Note>
          ))}
          {place ? <Today weather={weather} night={isNightHour(hourInIndia())} /> : <PlaceForm />}
          <div className="big-actions rise" style={{ '--i': 1 }}>
            <Link className="big-action big-action-main" to="/disease">
              <Camera size={34} aria-hidden="true" /><span><strong>Check a leaf</strong>Take a photo and see what it may be</span>
            </Link>
            <Link className="big-action" to="/listing">
              <PackagePlus size={34} aria-hidden="true" /><span><strong>Sell a crop</strong>Brokers can then send you offers</span>
            </Link>
          </div>
          {listings.data && <Offers listings={listings.data.listings} />}
          {scans.data && <LeafProblems scans={scans.data.scans} />}
        </div>
        <div className="stack">
          <ForSale from={listings} />
          <NewestAlerts from={alerts} index={4} />
          <Card title="Talk to a person" icon={Phone} index={5}>
            <p>The Kisan Call Centre answers farming questions in your language, every day from 6 am to 10 pm.</p>
            <a className="btn btn-call btn-wide call-button" href="tel:18001801551"><Phone size={20} aria-hidden="true" /> 1800-180-1551</a>
          </Card>
        </div>
      </div>
    </Page>
  );
}
