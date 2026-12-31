import React, { Suspense, useEffect, useRef } from 'react';
import { Link, Navigate, Outlet, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Camera, ChartColumn, CloudSun, House, LogOut, ShoppingBasket, Sprout, Store, TrendingUp, Truck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useNotifications } from '../context/NotificationContext';
import Brand from './Brand';
import DemoBar from './DemoBar';
import NotificationBell from './NotificationBell';
import { Note, SkeletonCards } from './ui';
import './AppShell.css';

const MENUS = {
  farmer: [
    { to: '/farmer', label: 'Home', icon: House },
    { to: '/weather', label: 'Weather', icon: CloudSun },
    { to: '/disease', label: 'Check leaf', icon: Camera, main: true },
    { to: '/my-listings', label: 'Sell', icon: Store, also: '/listing' },
    { to: '/crop', label: 'Crops', icon: Sprout },
  ],
  broker: [
    { to: '/broker', label: 'Home', icon: House },
    { to: '/listings', label: 'Buy', icon: ShoppingBasket },
    { to: '/demand', label: 'Markets', icon: TrendingUp },
    { to: '/shipments', label: 'Shipments', icon: Truck },
    { to: '/supply', label: 'Supply', icon: ChartColumn },
  ],
};

export const homeOf = (user) => (user.role === 'broker' ? '/broker' : '/farmer');

function Menu({ items, place, className }) {
  const { pathname } = useLocation();
  return (
    <nav className={className} aria-label="Main menu">
      {items.map(({ to, label, icon: Icon, also, main }) => {
        const here = pathname === to || pathname === also;
        return (
          <Link key={to} to={to} aria-current={here ? 'page' : undefined} className={main ? 'menu-item menu-main' : 'menu-item'}>
            {here && <motion.span className="menu-mark" layoutId={`menu-${place}`} transition={{ duration: 0.25, ease: [0.2, 0.7, 0.3, 1] }} />}
            <span className="menu-icon"><Icon size={24} aria-hidden="true" /></span>
            <span className="menu-label">{label}</span>
          </Link>
        );
      })}
    </nav>
  );
}

const Person = ({ user }) => <span className="person" aria-hidden="true">{(user.full_name || '?').charAt(0).toUpperCase()}</span>;

/** A page that does not load (weak connection) or fails must not leave an empty screen. */
export class PageGuard extends React.Component {
  state = { failed: false };

  static getDerivedStateFromError() { return { failed: true }; }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div className="page">
        <Note tone="bad" title="This page could not be opened" role="alert">
          <p>Please check your connection and load the page again.</p>
          <div className="actions"><button type="button" className="btn" onClick={() => window.location.reload()}>Load again</button></div>
        </Note>
      </div>
    );
  }
}

/** Top bar, menu and page for everybody who is logged in. */
export default function AppShell() {
  const { user, logout, leftByChoice } = useAuth();
  const { unread } = useNotifications();
  const { pathname, search } = useLocation();
  const main = useRef(null);
  const shown = useRef(pathname);
  const role = user?.role;

  useEffect(() => {
    if (role) document.documentElement.dataset.role = role;
    return () => { delete document.documentElement.dataset.role; };
  }, [role]);

  // A new page starts at the top, also for screen readers
  useEffect(() => {
    window.scrollTo(0, 0);
    if (shown.current !== pathname) main.current?.focus({ preventScroll: true });
    shown.current = pathname;
  }, [pathname]);

  // After the login this page opens again. Not after "Log out": the next person starts at home.
  if (!user) return <Navigate to="/login" replace state={leftByChoice || pathname.startsWith('//') ? null : { next: pathname + search }} />;
  const items = MENUS[role] || [];

  return (
    <div className="shell">
      <a className="skip" href="#content" onClick={(event) => { event.preventDefault(); main.current.focus(); }}>Skip the menu</a>

      <aside className="side">
        <Link to={homeOf(user)} className="side-brand"><Brand /></Link>
        <Menu items={items} place="side" className="side-menu" />
        <div className="side-foot">
          <Link to="/notifications" className="menu-item" aria-current={pathname === '/notifications' ? 'page' : undefined}>
            <span className="menu-icon"><NotificationBell /></span>
            <span className="menu-label">Alerts</span>
            {unread > 0 && <span className="menu-count number"><span className="sr-only">new: </span>{unread > 99 ? '99+' : unread}</span>}
          </Link>
          <Link to="/profile" className="menu-item" aria-current={pathname === '/profile' ? 'page' : undefined}>
            <Person user={user} />
            <span className="menu-label">{user.full_name}</span>
          </Link>
          <button type="button" className="menu-item" onClick={logout}>
            <span className="menu-icon"><LogOut size={24} aria-hidden="true" /></span>
            <span className="menu-label">Log out</span>
          </button>
        </div>
      </aside>

      <header className="top">
        <Link to={homeOf(user)} className="top-brand"><Brand /></Link>
        <Link to="/notifications" className="top-button" aria-label={unread ? `Alerts, ${unread} new` : 'Alerts'}>
          <NotificationBell />
          {unread > 0 && <span className="top-count number">{unread > 99 ? '99+' : unread}</span>}
        </Link>
        <Link to="/profile" className="top-button" aria-label="Profile"><Person user={user} /></Link>
      </header>

      <div className="shell-content">
        <DemoBar />
        <main id="content" ref={main} tabIndex={-1} key={pathname} className="page-enter">
          <PageGuard>
            <Suspense fallback={<div className="page"><SkeletonCards count={3} /></div>}><Outlet /></Suspense>
          </PageGuard>
        </main>
      </div>

      <Menu items={items} place="bottom" className="bottom" />
    </div>
  );
}

/** Pages for one role. Somebody with the other role goes to their own home page. */
export function OnlyFor({ role }) {
  const { user } = useAuth();
  return user.role === role ? <Outlet /> : <Navigate to={homeOf(user)} replace />;
}
