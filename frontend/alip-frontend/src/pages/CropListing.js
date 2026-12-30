import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import {
  addCropListing, editCropListing, getErrorMessage, getListingGuide,
} from '../services/api';
import { useAuth } from '../context/AuthContext';
import {
  CropOptions, MarketPage, RegionOptions, day, kg, pricePerKg, rupees, useMarketLists,
} from '../components/Market';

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
        .catch((error) => active && toast.error(getErrorMessage(error, 'Could not load the price guide')));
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
    } catch (error) {
      toast.error(getErrorMessage(error, 'Could not save the listing'));
    }
    setSaving(false);
  };

  const title = editing ? '✏️ Edit Listing' : '📦 Add Crop Listing';

  if (saved) {
    const { listing, notes } = saved;
    return (
      <MarketPage title={title} back="/farmer">
        <div className="mk-card mk-narrow">
          <h2>✅ Your listing is saved</h2>
          <p>
            {listing.crop_label}, {kg(listing.quantity_kg)} at {pricePerKg(listing.price_per_kg)} in {listing.region}.
            {listing.status === 'available'
              ? ` Brokers can see it until ${day(listing.expires_at)}.`
              : ' It is not visible to brokers until you put it back on sale.'}
          </p>
          {notes.length > 0 && (
            <div className="mk-note mk-note-warn">
              <strong>⚠️ Please check</strong>
              {notes.map((note) => <p key={note}>{note}</p>)}
            </div>
          )}
          <div className="mk-actions">
            <button type="button" className="mk-btn mk-btn-main" onClick={() => navigate('/my-listings')}>
              See my listings
            </button>
            <button type="button" className="mk-btn" onClick={() => {
              setSaved(null);
              setForm({ ...EMPTY, location: listing.region });
              navigate('/listing', { replace: true, state: null });
            }}>
              Add another
            </button>
          </div>
        </div>
      </MarketPage>
    );
  }

  return (
    <MarketPage title={title} back={editing ? '/my-listings' : '/farmer'}>
      <form className="mk-card mk-narrow" onSubmit={submit}>
        <h2>{editing ? 'Change your listing' : 'List your crop for sale'}</h2>
        {editing?.interests.some((interest) => interest.status === 'pending') && (
          <p className="mk-note mk-note-warn">
            ⚠️ Changing the crop, region, quantity or price cancels the requests that brokers have sent.
          </p>
        )}

        <div className="mk-row">
          <label className="mk-field">
            Region *
            <select required value={form.location} onChange={(e) => changePlaceOrCrop({ location: e.target.value })}>
              <option value="">Choose a region</option>
              <RegionOptions states={lists.states} />
            </select>
          </label>
          <label className="mk-field">
            Crop *
            <select required value={form.crop_name} onChange={(e) => changePlaceOrCrop({ crop_name: e.target.value })}>
              <option value="">Choose a crop</option>
              <CropOptions {...lists} />
            </select>
          </label>
        </div>

        {guide?.not_listed ? (
          <p className="mk-note mk-note-warn">ℹ️ {guide.not_listed}</p>
        ) : (
          <>
            <div className="mk-row">
              <label className="mk-field">
                Quantity *
                <input required type="number" min="0" step="any" {...field('quantity')} />
              </label>
              <label className="mk-field">
                Unit
                <select value={form.unit} onChange={(e) => changeUnit(e.target.value)}>
                  <option value="kg">kg</option>
                  <option value="quintal">quintal (100 kg)</option>
                  <option value="tonne">tonne (1,000 kg)</option>
                  <option value="bag">bags</option>
                  <option value="crate">crates</option>
                </select>
              </label>
            </div>
            {inContainers && (
              <label className="mk-field">
                Weight of one {form.unit} in kg *
                <input required type="number" min="0" step="any" {...field('kg_per_container')} />
                <small>
                  {usualKg
                    ? `Often ${usualKg} kg in ${guide.state}. Change it if yours is different.`
                    : 'This differs from place to place, so please enter your own.'}
                </small>
              </label>
            )}

            <div className="mk-row">
              <label className="mk-field">
                Price (₹) *
                <input required type="number" min="0" step="any" {...field('price')} />
              </label>
              <label className="mk-field">
                Price is for
                <select {...field('price_unit')}>
                  <option value="kg">1 kg</option>
                  <option value="quintal">1 quintal (100 kg)</option>
                </select>
              </label>
            </div>

            {totalKg > 0 && perKg > 0 && (
              <p className="mk-note">
                <strong>{kg(totalKg)}</strong> at <strong>{pricePerKg(perKg)}</strong> comes
                to <strong>{rupees(totalKg * perKg)}</strong>
              </p>
            )}
            {guide?.state_price && (
              <p className="mk-note">
                Usual price in {guide.state_price.state}: <strong>{pricePerKg(guide.state_price.price_per_kg)}</strong> on{' '}
                {day(guide.state_price.date)}{guide.state_price.is_recent ? '' : ' (this is out of date)'}.
                <span className="mk-muted"> Approximate, from khetisetu.com.</span>
              </p>
            )}
            {guide?.support_price_per_kg && (
              <p className="mk-note">Government support price: <strong>{pricePerKg(guide.support_price_per_kg)}</strong></p>
            )}

            <div className="mk-row">
              <label className="mk-field">
                Variety
                <input maxLength={60} placeholder="Optional" {...field('variety')} />
              </label>
              <label className="mk-field">
                Quality, in your view
                <select {...field('quality')}>
                  <option value="">Not stated</option>
                  <option value="good">Good</option>
                  <option value="average">Average</option>
                  <option value="mixed">Mixed</option>
                </select>
              </label>
            </div>
            {guide?.moisture_limit && (
              <label className="mk-field">
                Moisture (%)
                <input type="number" min="0" max="100" step="any" placeholder="Optional" {...field('moisture_percent')} />
                <small>Buyers often want {guide.moisture_limit}% or less.</small>
              </label>
            )}
            <label className="mk-field">
              Phone number
              <input type="tel" {...field('contact')} />
              <small>Only a broker you accept can see it. If empty, the number in your profile is used.</small>
            </label>

            <button className="mk-btn mk-btn-main" disabled={saving}>
              {saving ? 'Saving...' : editing ? 'Save changes' : 'Add listing'}
            </button>
          </>
        )}
      </form>
    </MarketPage>
  );
}
