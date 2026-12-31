import React from 'react';
import { Link } from 'react-router-dom';
import { CircleCheck, Handshake, ListTodo, PackageCheck, ShoppingBasket, Star, TrendingUp, Truck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useOnAlert } from '../context/NotificationContext';
import { getMarketSummary, getMyRequests, getMyShipments, getMyStock, getNotifications } from '../services/api';
import { CropPicture, count, cropName, day, kg, pricePerKg, useMarketLists } from '../components/Market';
import NewestAlerts from '../components/NewestAlerts';
import Road from '../components/Road';
import { Bar, Card, CardLink, CountUp, Empty, Failed, Loaded, Page, Row, Skeleton } from '../components/ui';
import useLoad from '../components/useLoad';
import { greeting, todayInIndia } from '../components/weather';
import './Home.css';

const sum = (numbers) => numbers.reduce((total, number) => total + number, 0);

function Figure({ to, label, from, value, format, note }) {
  return (
    <Link className="figure" to={to}>
      <span>{label}</span>
      <strong>{from.data ? <CountUp value={value(from.data)} format={format} /> : '…'}</strong>
      <small>{from.data ? note(from.data) : from.error ? 'Could not be loaded' : 'Loading'}</small>
    </Link>
  );
}

const waiting = ({ listings }) => listings.filter((listing) => listing.my_interest?.status === 'pending');
const onTheWay = ({ shipments }) => shipments.filter((shipment) => shipment.status === 'in_transit');
const wholeKg = (value) => kg(Math.round(value));

function Figures({ summary, requests, stock, shipments }) {
  return (
    <nav className="card figures rise" aria-label="Your business now">
      <Figure
        to="/listings" label="Farmers offer" from={summary} format={wholeKg}
        value={(data) => sum(Object.values(data.regional_summary).flatMap((crops) => Object.values(crops)))}
        note={(data) => `${count(data.total_listings, 'listing')} in ${count(data.regions_active, 'region')}`}
      />
      <Figure
        to="/listings?view=requests" label="You wait for" from={requests} value={(data) => waiting(data).length}
        note={(data) => (waiting(data).length === 1 ? 'answer from a farmer' : 'answers from farmers')}
      />
      <Figure
        to="/demand" label="Ready to send" from={stock} format={wholeKg} value={(data) => sum(data.stock.map((item) => item.remaining_kg))}
        note={(data) => (data.stock.length ? `bought in ${count(data.stock.length, 'deal')}` : 'nothing in stock')}
      />
      <Figure
        to="/shipments" label="On the way" from={shipments} value={(data) => onTheWay(data).length}
        note={(data) => (onTheWay(data).length ? `${onTheWay(data).length === 1 ? 'shipment' : 'shipments'}, ${kg(sum(onTheWay(data).map((shipment) => shipment.quantity_kg)))}` : 'no truck at the moment')}
      />
    </nav>
  );
}

/** Everything that waits for this broker, the most urgent first. */
function tasksFrom(shipments, stock) {
  const tasks = { deliver: [], accept: [], send: [], sell: [], rate: [] };
  shipments.forEach((shipment) => {
    const { actions, partner } = shipment;
    const goods = `${kg(shipment.quantity_kg)} of ${shipment.crop_label}`;
    if (actions.includes('deliver')) {
      tasks.deliver.push({ icon: PackageCheck, title: `Has ${goods} arrived?`, text: `${partner ? `${partner.name} sent it` : `Sent to ${shipment.destination_region}`} on ${day(shipment.sent_at)}. Please confirm.` });
    }
    if (actions.includes('accept')) {
      tasks.accept.push({
        icon: Handshake, title: `${partner.name} asks if you can take ${goods}`,
        text: `From ${shipment.source_region}${shipment.price_per_kg ? ` at ${pricePerKg(shipment.price_per_kg)}` : ''}. The truck leaves only after you accept.`,
      });
    }
    if (actions.includes('send')) {
      tasks.send.push({ icon: Truck, title: `Send ${goods} to ${shipment.destination_region}`, text: partner ? `${partner.name} has accepted it.` : 'For your own buyer.' });
    }
    if (shipment.can_rate) tasks.rate.push({ icon: Star, title: `How was the deal with ${partner.name}?`, text: `${goods}, ${shipment.source_region} to ${shipment.destination_region}` });
  });
  stock.forEach((item) => tasks.sell.push({
    icon: TrendingUp, to: `/demand?listing=${item.listing_id}`, title: `Find a market for ${kg(item.remaining_kg)} of ${item.crop_label}`, text: `In ${item.region}, bought from ${item.farmer_name}`,
  }));
  return Object.values(tasks).flat().map((task) => ({ to: '/shipments', ...task }));
}

function NeedsYou({ shipments, stock }) {
  const failed = [shipments, stock].find((from) => from.error);
  if (failed) return <Failed what="Your tasks" error={failed.error} onRetry={() => { shipments.reload(); stock.reload(); }} />;
  if (!shipments.data || !stock.data) return <Card index={1}><Skeleton lines={4} /></Card>;
  const tasks = tasksFrom(shipments.data.shipments, stock.data.stock);
  if (!tasks.length) {
    return (
      <Card index={1}>
        <Empty icon={CircleCheck} title="Nothing waits for you">
          <p>Look for a crop to buy, or check where supply is high.</p>
          <Link className="btn btn-main" to="/listings"><ShoppingBasket size={20} aria-hidden="true" /> See what farmers offer</Link>
        </Empty>
      </Card>
    );
  }
  return (
    <Card title={`${count(tasks.length, 'thing')} ${tasks.length === 1 ? 'needs' : 'need'} you`} icon={ListTodo} className="needs-you" index={1}>
      <div className="rows">{tasks.slice(0, 8).map((task) => <Row key={task.title + task.text} tone="warn" {...task} />)}</div>
      {tasks.length > 8 && <p className="muted">And {tasks.length - 8} more under Markets and Shipments.</p>}
    </Card>
  );
}

function Trucks({ shipments }) {
  const moving = shipments.data ? onTheWay(shipments.data) : [];
  if (!moving.length) return null;
  return (
    <Card title="Trucks on the way" icon={Truck} index={2} action={<CardLink to="/shipments">All</CardLink>}>
      {moving.slice(0, 3).map((shipment) => (
        <div className="travelling" key={shipment.id}>
          <p className="strong">{kg(shipment.quantity_kg)} of {shipment.crop_label}</p>
          <p className="muted">
            {shipment.source_region} to {shipment.destination_region}
            {shipment.partner && `, ${shipment.role === 'sender' ? 'for' : 'from'} ${shipment.partner.name}`}
          </p>
          <Road shipment={shipment} />
        </div>
      ))}
    </Card>
  );
}

/** The open listings of all regions, added up for each crop. */
function Supply({ from }) {
  const { labels } = useMarketLists();
  return (
    <Card title="Supply by crop" icon={ShoppingBasket} index={2} action={<CardLink to="/supply">All</CardLink>}>
      <Loaded from={from} what="The supply" lines={5}>
        {({ regional_summary: regions }) => {
          const crops = {};
          Object.values(regions).forEach((region) => Object.entries(region).forEach(([crop, amount]) => {
            crops[crop] = { amount: (crops[crop]?.amount || 0) + amount, regions: (crops[crop]?.regions || 0) + 1 };
          }));
          const rows = Object.entries(crops).sort(([, a], [, b]) => b.amount - a.amount).slice(0, 6);
          if (!rows.length) return <p className="muted">No farmer has an open listing at the moment.</p>;
          return (
            <ul className="supply-list">
              {rows.map(([crop, { amount, regions: places }]) => (
                <li key={crop}>
                  <Link to={`/supply?crop=${crop}`}>
                    <CropPicture crop={crop} />
                    <strong>{cropName(crop, labels)}</strong>
                    <span className="number">{kg(amount)}</span>
                    <Bar share={amount / rows[0][1].amount} />
                    <small>{count(places, 'region')}</small>
                  </Link>
                </li>
              ))}
            </ul>
          );
        }}
      </Loaded>
    </Card>
  );
}

export default function BrokerDashboard() {
  const { user } = useAuth();
  const summary = useLoad(getMarketSummary);
  const requests = useLoad(getMyRequests);
  const stock = useLoad(getMyStock);
  const shipments = useLoad(getMyShipments);
  const alerts = useLoad(() => getNotifications({ unread_only: true, page: 1 }));
  useOnAlert(() => [requests, stock, shipments, alerts].forEach((from) => from.reload(true)));

  return (
    <Page title={`${greeting()}, ${user.full_name}`} intro={todayInIndia()}>
      <Figures {...{ summary, requests, stock, shipments }} />
      <div className="columns">
        <div className="stack">
          <NeedsYou shipments={shipments} stock={stock} />
          <Trucks shipments={shipments} />
          <NewestAlerts from={alerts} index={3} />
        </div>
        <Supply from={summary} />
      </div>
    </Page>
  );
}
