import React from 'react';
import { act, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from './App';
import { kg, rupees, signedRupees } from './components/Market';
import { Dialog, Later } from './components/ui';
import useLoad from './components/useLoad';
import { cheapestTruck } from './pages/DemandAnalysis';
import api, { getErrorMessage } from './services/api';

const LISTING = {
  id: 'one', crop: 'tomato', crop_label: 'Tomato', region: 'Guntur', state: 'Andhra Pradesh', farmer_name: 'Lakshmi',
  quantity_kg: 1000, price_per_kg: 13.5, status: 'available', has_owner: true, created_at: '2026-12-30T10:00:00Z',
};
const REPLIES = {
  '/': { demo: false },
  '/notifications/unread': { unread: 0, newest: null },
  '/market/crops/all': { crops: ['tomato'], labels: { tomato: 'Tomato' } },
  '/market/regions/all': { states: { Guntur: 'Andhra Pradesh' } },
  '/market/listings': { listings: [LISTING], total: 1, total_quantity_kg: 1000, regions: 1, page: 1, pages: 1 },
  '/market/listings/requests': { listings: [] },
};

/** Opens a page as this person. `replies` is what the server answers. An Error means that the request fails. */
function open(path, user, replies = {}) {
  const all = { ...REPLIES, ...replies };
  jest.spyOn(api, 'get').mockImplementation(async (url) => {
    const reply = all[url] ?? new Error(`no reply for ${url}`);
    if (reply instanceof Error) throw reply;
    return { data: reply };
  });
  if (user) {
    localStorage.setItem('token', 'test');
    localStorage.setItem('user', JSON.stringify({ full_name: 'Test Person', location: 'Guntur', ...user }));
  }
  window.history.pushState({}, '', path);
  render(<App />);
}

/** Fills in the login form. The server then says that this is a farmer or a broker. */
async function logIn(role) {
  jest.spyOn(api, 'post').mockResolvedValue({ data: { user_id: '1', email: 'a@example.com', full_name: 'Test Person', role, access_token: 'test' } });
  userEvent.type(await screen.findByLabelText('Email'), 'a@example.com');
  userEvent.type(screen.getByLabelText('Password'), 'only-for-this-test');
  userEvent.click(screen.getByRole('button', { name: 'Log in' }));
}

beforeEach(() => { window.scrollTo = jest.fn(); });
afterEach(() => { localStorage.clear(); jest.restoreAllMocks(); });

test('without a login every page leads to the login page', async () => {
  open('/farmer');
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument();
  expect(window.location.pathname).toBe('/login');
});

test('after the login the wanted page opens, but after "Log out" the home page', async () => {
  open('/listings?crop=tomato');
  await logIn('broker');
  expect(await screen.findByRole('heading', { name: 'Tomato' })).toBeInTheDocument();
  expect(window.location.pathname + window.location.search).toBe('/listings?crop=tomato');

  userEvent.click(screen.getByRole('button', { name: 'Log out' }));
  await logIn('farmer');
  expect(await screen.findByRole('heading', { level: 1, name: /Test Person/ })).toBeInTheDocument();
  expect(window.location.pathname).toBe('/farmer');
});

test('a farmer who opens a broker page comes to the farmer home page, with the farmer menu', async () => {
  open('/listings', { role: 'farmer' });
  expect(await screen.findByRole('heading', { level: 1, name: /Test Person/ })).toBeInTheDocument();
  expect(window.location.pathname).toBe('/farmer');
  const [menu] = screen.getAllByRole('navigation', { name: 'Main menu' });
  expect(within(menu).getAllByRole('link').map((link) => link.textContent)).toEqual(['Home', 'Weather', 'Check leaf', 'Sell', 'Crops']);
});

test('a broker sees the listings of the farmers', async () => {
  open('/listings', { role: 'broker' });
  const row = (await screen.findByRole('heading', { name: 'Tomato' })).closest('li');
  expect(row).toHaveTextContent('1,000 kg');
  expect(row).toHaveTextContent('₹13.50/kg');
  expect(within(row).getByRole('button', { name: 'Send a request' })).toBeEnabled();
});

test('a list that fails says so and can be loaded again', async () => {
  const replies = { '/market/listings': new Error('no connection') };
  open('/listings', { role: 'broker' }, replies);
  expect(await screen.findByRole('alert')).toHaveTextContent('The listings could not be loaded');
  api.get.mockImplementation(async (url) => ({ data: REPLIES[url] }));
  userEvent.click(screen.getByRole('button', { name: 'Try again' }));
  expect(await screen.findByRole('heading', { name: 'Tomato' })).toBeInTheDocument();
});

test('a chart that does not load says so and can be loaded again', async () => {
  const load = jest.fn().mockRejectedValueOnce(new Error('Loading chunk 8 failed')).mockResolvedValue(({ points }) => <p>{points} points</p>);
  render(<Later load={load} what="The chart" points={3} />);
  expect(await screen.findByRole('alert')).toHaveTextContent('The chart could not be loaded');
  userEvent.click(screen.getByRole('button', { name: 'Try again' }));
  expect(await screen.findByText('3 points')).toBeInTheDocument();
});

test('an unknown address has a way back', async () => {
  open('/something', { role: 'broker' });
  expect(await screen.findByRole('link', { name: 'Go to the home page' })).toHaveAttribute('href', '/');
});

test('an answer to an older question is never shown', async () => {
  const waiting = {};
  const ask = (key) => new Promise((resolve) => { waiting[key] = (text) => resolve({ data: text }); });
  const Show = ({ question }) => { const { data } = useLoad(() => ask(question), question); return <p>{data || 'loading'}</p>; };

  const { rerender } = render(<Show question="a" />);
  await act(async () => waiting.a('answer a'));
  expect(screen.getByText('answer a')).toBeInTheDocument();

  rerender(<Show question="b" />);
  expect(screen.getByText('loading')).toBeInTheDocument();
  rerender(<Show question="c" />);
  await act(async () => { waiting.c('answer c'); waiting.b('answer b'); });
  expect(screen.getByText('answer c')).toBeInTheDocument();
});

test('a window closes before it leaves the page, otherwise the focus does not go back to its button', () => {
  const closedOnPage = [];
  Object.assign(HTMLElement.prototype, { showModal() {}, close() { closedOnPage.push(this.isConnected); } });  // jsdom has no windows
  const { unmount } = render(<Dialog title="Sure?" onClose={() => {}}><p>Text</p></Dialog>);
  unmount();
  expect(closedOnPage).toEqual([true]);
});

test('amounts are written the same way everywhere', () => {
  expect(rupees(12)).toBe('₹12');
  expect(rupees(13.5)).toBe('₹13.50');
  expect(rupees(100000)).toBe('₹1,00,000');
  expect(signedRupees(-2500)).toBe('−₹2,500');
  expect(signedRupees(2500)).toBe('+₹2,500');
  expect(kg(1234.567)).toBe('1,234.57 kg');
});

test('the cheapest truck fits the quantity', () => {
  const kilograms = [0, 300, 3000, 3001, 10000, 10001, 25000, 40000];
  expect(kilograms.map(cheapestTruck)).toEqual(['small', 'small', 'small', 'medium', 'medium', 'large', 'large', 'large']);
});

test('the reason of the server is shown, or a fallback', () => {
  const reply = (detail) => ({ response: { data: { detail } } });
  expect(getErrorMessage(reply('Too many requests'), 'fallback')).toBe('Too many requests');
  expect(getErrorMessage(reply([{ msg: 'Value error, Enter a price' }]), 'fallback')).toBe('Enter a price');
  expect(getErrorMessage(new Error('Network Error'), 'fallback')).toBe('fallback');
});
