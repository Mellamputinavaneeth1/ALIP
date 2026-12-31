import React, { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { addCropListing, editCropListing, getErrorMessage, getListingGuide } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { CropPicture, RegionOptions, day, kg, pricePerKg, rupees, useMarketLists } from '../components/Market';
import { Card, Choices, Field, More, Note, Page, Skeleton, Tick } from '../components/ui';
import './Sell.css';

const UNIT_KG = { kg: 1, quintal: 100, tonne: 1000 };
const EMPTY = {
  location: '', crop_name: '', quantity: '', unit: 'kg', kg_per_container: '',
  price: '', price_unit: 'kg', variety: '', quality: '', moisture_percent: '', contact: '',
};

function formFrom(listing) {
  if (!listing) return EMPTY;
  const text = (value) => (value == null ? '' : String(value));
  return {
    location: listing.region, crop_name: listing.crop,
    quantity: text(listing.entered_quantity ?? listing.quantity_kg), unit: listing.entered_unit || 'kg',
    kg_per_container: text(listing.kg_per_container),
    price: text(listing.price_per_kg), price_unit: 'kg',
    variety: text(listing.variety), quality: text(listing.quality),
    moisture_percent: text(listing.moisture_percent), contact: text(listing.contact),
  };
}

/** Stands beside the price field: what this crop usually costs here. */
function PriceGuide({ guide, perKg }) {
  const usual = guide?.state_price;
  if (!usual && !guide?.support_price_per_kg) return null;
  const gap = usual?.is_recent && perKg > 0 ? perKg - usual.price_per_kg : null;
  return (
    <div className="sell-guide" aria-live="polite">
      {usual && (
        <p>
          Usual price in {usual.state}: <strong>{pricePerKg(usual.price_per_kg)}</strong>
          <span className="muted"><br />On {day(usual.date)}{usual.is_recent ? '' : ', which is out of date'}. Approximate, from khetisetu.com.</span>
        </p>
      )}
      {guide.support_price_per_kg && <p>Government support price: <strong>{pricePerKg(guide.support_price_per_kg)}</strong></p>}
      {gap !== null && (
        <p className="strong">
          {Math.abs(gap) < 0.005 ? 'You ask the usual price.' : `You ask ${rupees(Math.abs(gap))} ${gap > 0 ? 'more' : 'less'} per kg than usual.`}
        </p>
      )}
    </div>
  );
}

function Saved({ saved, onAnother }) {
  const { listing, notes } = saved;
  return (
    <Page title="Sell a crop" narrow>
      <Card>
        <div className="saved" role="status">
          <Tick />
          <h2>Your listing is saved</h2>
          <p>
            {kg(listing.quantity_kg)} of {listing.crop_label} at {pricePerKg(listing.price_per_kg)} in {listing.region}.{' '}
            {listing.status === 'available'
              ? `Brokers can see it until ${day(listing.expires_at)}.`
              : 'Brokers cannot see it until you put it back on sale.'}
          </p>
          {notes.length > 0 && <Note tone="warn" title="Please check">{notes.map((note) => <p key={note}>{note}</p>)}</Note>}
          <div className="actions">
            <Link className="btn btn-main" to="/my-listings">See my listings</Link>
            <button type="button" className="btn" onClick={onAnother}>Add another crop</button>
          </div>
        </div>
      </Card>
    </Page>
  );
}

export default function CropListing() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const editing = useLocation().state?.listing;
  const lists = useMarketLists();
  const [form, setForm] = useState(() => formFrom(editing));
  const [guide, setGuide] = useState(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(null);

  const set = (changes) => setForm((current) => ({ ...current, ...changes }));
  const field = (name) => ({ value: form[name], onChange: (event) => set({ [name]: event.target.value }) });

  // Start with the farmer's own region, if ALIP knows it
  useEffect(() => {
    const home = Object.keys(lists.states)
      .find((region) => region.toLowerCase() === user?.location?.trim().toLowerCase());
    if (home) setForm((current) => (current.location ? current : { ...current, location: home }));
  }, [lists.states, user]);

  // What is usual for this crop in this place
  useEffect(() => {
    let active = true;
    setGuide(null);
    if (form.crop_name && form.location) {
      getListingGuide(form.crop_name, form.location)
        .then((reply) => active && setGuide(reply.data))
        .catch((error) => active && toast.error(getErrorMessage(error, 'The usual price could not be loaded')));
    }
    return () => { active = false; };
  }, [form.crop_name, form.location]);

  const inContainers = !(form.unit in UNIT_KG);
  const usualKg = guide?.container?.unit === form.unit ? guide.container.kg : null;
  const changeUnit = (unit) => set({
    unit, kg_per_container: guide?.container?.unit === unit ? String(guide.container.kg) : '',
  });
  // Another crop or place can use a different bag, so it must be entered again
  const changePlaceOrCrop = (changes) => set({ ...changes, kg_per_container: '' });

  const totalKg = Number(form.quantity) * (inContainers ? Number(form.kg_per_container) : UNIT_KG[form.unit]);
  const perKg = Number(form.price) / (form.price_unit === 'quintal' ? 100 : 1);

  const submit = async (event) => {
    event.preventDefault();
    setSaving(true);
    try {
      const reply = editing ? await editCropListing(editing.id, form) : await addCropListing(form);
      setSaved(reply.data);
      window.scrollTo(0, 0);
    } catch (error) {
      toast.error(getErrorMessage(error, 'The listing could not be saved'));
    }
    setSaving(false);
  };

  const another = () => {
    setForm({ ...EMPTY, location: saved.listing.region });
    setSaved(null);
    navigate('/listing', { replace: true, state: null });
  };

  if (saved) return <Saved saved={saved} onAnother={another} />;
  const hasDetails = Boolean(form.variety || form.quality || form.moisture_percent);

  return (
    <Page
      narrow title={editing ? 'Change your listing' : 'Sell a crop'} back={{ to: '/my-listings', label: 'Your crops for sale' }}
      intro={editing ? undefined : 'Brokers see your listing and can send you an offer.'}
    >
      <form className="stack" onSubmit={submit}>
        {editing?.interests.some((interest) => interest.status === 'pending') && (
          <Note tone="warn" title="Offers are waiting for this crop"><p>Changing the crop, region, quantity or price cancels them.</p></Note>
        )}

        <Card title="1. Which crop?">
          {lists.crops.length ? (
            <Choices
              label="Crop" className="sell-crops" required value={form.crop_name} onChange={(crop) => changePlaceOrCrop({ crop_name: crop })}
              items={lists.crops.map((crop) => ({ id: crop, label: lists.labels[crop] || crop, picture: <CropPicture crop={crop} size={28} /> }))}
            />
          ) : <Skeleton lines={4} />}
        </Card>

        {guide?.not_listed ? <Note tone="warn" title="This crop cannot be listed"><p>{guide.not_listed}</p></Note> : (
          <>
            <Card title="2. Where, and how much?" index={1}>
              <div className="form">
                <Field label="Region">
                  <select required value={form.location} onChange={(event) => changePlaceOrCrop({ location: event.target.value })}>
                    <option value="">Choose a region</option>
                    <RegionOptions states={lists.states} />
                  </select>
                </Field>
                <div className="fields">
                  <Field label="Quantity"><input required type="number" inputMode="decimal" min="0" step="any" {...field('quantity')} /></Field>
                  <Field label="Unit">
                    <select value={form.unit} onChange={(event) => changeUnit(event.target.value)}>
                      <option value="kg">kg</option>
                      <option value="quintal">quintal (100 kg)</option>
                      <option value="tonne">tonne (1,000 kg)</option>
                      <option value="bag">bags</option>
                      <option value="crate">crates</option>
                    </select>
                  </Field>
                </div>
                {inContainers && (
                  <Field
                    label={`Weight of one ${form.unit} in kg`}
                    hint={usualKg ? `Often ${usualKg} kg in ${guide.state}. Change it if yours is different.` : 'This differs from place to place, so please enter your own.'}
                  >
                    <input required type="number" inputMode="decimal" min="0" step="any" {...field('kg_per_container')} />
                  </Field>
                )}
              </div>
            </Card>

            <Card title="3. Your price" index={2}>
              <div className="sell-price">
                <div className="fields">
                  <Field label="Price in ₹"><input required type="number" inputMode="decimal" min="0" step="any" {...field('price')} /></Field>
                  <Field label="Price is for">
                    <select {...field('price_unit')}>
                      <option value="kg">1 kg</option>
                      <option value="quintal">1 quintal (100 kg)</option>
                    </select>
                  </Field>
                </div>
                <PriceGuide guide={guide} perKg={perKg} />
              </div>
              {totalKg > 0 && perKg > 0 && (
                <p className="total sell-total number"><span>{kg(totalKg)} at {pricePerKg(perKg)}</span><strong>{rupees(totalKg * perKg)}</strong></p>
              )}
            </Card>

            <Card index={3}>
              <More label="More details (optional)" open={hasDetails}>
                <div className="form sell-more">
                  <div className="fields">
                    <Field label="Variety"><input maxLength={60} {...field('variety')} /></Field>
                    <Field label="Quality, in your view">
                      <select {...field('quality')}>
                        <option value="">Not stated</option>
                        <option value="good">Good</option>
                        <option value="average">Average</option>
                        <option value="mixed">Mixed</option>
                      </select>
                    </Field>
                  </div>
                  {guide?.moisture_limit && (
                    <Field label="Moisture in %" hint={`Buyers often want ${guide.moisture_limit}% or less.`}>
                      <input type="number" inputMode="decimal" min="0" max="100" step="any" {...field('moisture_percent')} />
                    </Field>
                  )}
                  <Field label="Phone number" hint="Only a broker you accept can see it. If empty, the number in your profile is used.">
                    <input type="tel" {...field('contact')} />
                  </Field>
                </div>
              </More>
            </Card>

            <button className="btn btn-main btn-big btn-wide" disabled={saving}>
              {saving ? 'Saving…' : editing ? 'Save the changes' : 'Put it on sale'}
            </button>
          </>
        )}
      </form>
    </Page>
  );
}
