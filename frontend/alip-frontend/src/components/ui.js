import React, { useEffect, useId, useLayoutEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { AnimatePresence, animate, motion, useIsPresent } from 'framer-motion';
import { ArrowLeft, ChevronDown, ChevronLeft, ChevronRight, CircleAlert, CircleCheck, Info, TriangleAlert, X } from 'lucide-react';
import { usePreferences } from '../context/PreferencesContext';
import useLoad from './useLoad';
import './ui.css';

const cx = (...names) => names.filter(Boolean).join(' ');
const EASE = [0.2, 0.7, 0.3, 1];

/* ── Page and card ──────────────────────────────────────── */

export function Page({ title, intro, actions, back, narrow, children }) {
  useEffect(() => { document.title = `${title} · ALIP`; }, [title]);
  return (
    <div className={cx('page', narrow && 'page-narrow')}>
      <header className="page-head">
        <div>
          {back && <Link className="back-link" to={back.to}><ArrowLeft size={18} aria-hidden="true" /> {back.label}</Link>}
          <h1>{title}</h1>
          {intro && <p>{intro}</p>}
        </div>
        {actions && <div className="page-actions">{actions}</div>}
      </header>
      {children}
    </div>
  );
}

/** `index` is the place on the screen: cards appear one after the other. */
export function Card({ title, icon: Icon, action, index = 0, className, as: Tag = 'section', children, ...rest }) {
  return (
    <Tag className={cx('card rise', className)} style={{ '--i': index }} {...rest}>
      {(title || action) && (
        <div className="card-head">
          {title && <h2>{Icon && <Icon size={20} aria-hidden="true" />}{title}</h2>}
          {action}
        </div>
      )}
      {children}
    </Tag>
  );
}

export const CardLink = ({ to, children }) => (
  <Link className="card-link" to={to}>{children} <ChevronRight size={18} aria-hidden="true" /></Link>
);

export function Row({ to, icon: Icon, picture, tone, title, text, end, endText }) {
  const content = (
    <>
      {(Icon || picture) && <span className={cx('row-icon', tone && `tone-${tone}`)}>{Icon ? <Icon size={22} aria-hidden="true" /> : picture}</span>}
      <div className="row-main"><strong>{title}</strong>{text && <span>{text}</span>}</div>
      {end && <div className="row-end number">{end}{endText && <span>{endText}</span>}</div>}
      {to && <ChevronRight size={20} aria-hidden="true" />}
    </>
  );
  return to ? <Link className="row" to={to}>{content}</Link> : <div className="row">{content}</div>;
}

/* ── Small parts ────────────────────────────────────────── */

export const Badge = ({ tone, icon: Icon, children }) => (
  <span className={cx('badge', tone && `tone-${tone}`)}>{Icon && <Icon size={15} aria-hidden="true" />}{children}</span>
);

const NOTE_ICONS = { info: Info, plain: Info, warn: TriangleAlert, bad: CircleAlert, good: CircleCheck };

export function Note({ tone = 'info', title, icon, children, ...rest }) {
  const Icon = icon || NOTE_ICONS[tone];
  return (
    <div className={cx('note', `tone-${tone}`)} {...rest}>
      <Icon size={20} aria-hidden="true" />
      <div>{title && <strong>{title}</strong>}{children}</div>
    </div>
  );
}

export const More = ({ label, open, children }) => (
  <details className="more" open={open}>
    <summary>{label} <ChevronDown size={18} aria-hidden="true" /></summary>
    {children}
  </details>
);

/** The coloured mark slides to the chosen tab. */
export function Tabs({ label, value, onChange, items }) {
  const id = useId();
  return (
    <div className="tabs" role="group" aria-label={label}>
      {items.map(({ id: item, label: text, icon: Icon, count }) => (
        <button
          key={item} type="button" className="tab" aria-pressed={value === item}
          onClick={(event) => { event.currentTarget.scrollIntoView({ block: 'nearest', inline: 'nearest' }); onChange(item); }}
        >
          {value === item && <motion.span className="tab-mark" layoutId={id} transition={{ duration: 0.25, ease: EASE }} />}
          {Icon && <Icon size={18} aria-hidden="true" />}
          <span>{text}</span>
          {count > 0 && <span className="tab-count number">{count}</span>}
        </button>
      ))}
    </div>
  );
}

export const Field = ({ label, hint, error, children }) => (
  <label className="field">
    {label}
    {children}
    {error ? <small className="error" role="alert">{error}</small> : hint && <small>{hint}</small>}
  </label>
);

/** Large buttons of which one can be chosen. `picture` or `icon` helps people who read little. */
export function Choices({ label, value, onChange, items, required, disabled, className }) {
  const name = useId();
  return (
    <div className={cx('choices', className)} role="radiogroup" aria-label={label}>
      {items.map(({ id, label: text, hint, icon: Icon, picture }) => (
        <label key={id} className={cx('choice', value === id && 'choice-on', disabled && 'choice-off')}>
          <input type="radio" className="sr-only" name={name} checked={value === id} onChange={() => onChange(id)} required={required} disabled={disabled} />
          {Icon ? <Icon size={26} aria-hidden="true" /> : picture}
          {text}
          {hint && <small>{hint}</small>}
        </label>
      ))}
    </div>
  );
}

/** Buttons below a long list. Nothing is shown for a single page. */
export function Pager({ page, pages, onChange, back = 'Previous', next = 'Next' }) {
  if (pages <= 1) return null;
  const go = (to) => { window.scrollTo(0, 0); onChange(to); };
  return (
    <nav className="pages" aria-label="Pages">
      <button type="button" className="btn" disabled={page <= 1} onClick={() => go(page - 1)}><ChevronLeft size={18} aria-hidden="true" /> {back}</button>
      <span className="number">Page {page} of {pages}</span>
      <button type="button" className="btn" disabled={page >= pages} onClick={() => go(page + 1)}>{next} <ChevronRight size={18} aria-hidden="true" /></button>
    </nav>
  );
}

/* ── Waiting, empty, failed ─────────────────────────────── */
export const Skeleton = ({ lines = 3 }) => (
  <div className="skeleton" role="status">
    <span className="sr-only">Loading</span>
    {Array.from({ length: lines }, (_, i) => <span key={i} aria-hidden="true" />)}
  </div>
);

export const SkeletonCards = ({ count = 3, lines = 4, className = 'cards' }) => (
  <div className={className}>
    {Array.from({ length: count }, (_, i) => <div className="card" key={i}><Skeleton lines={lines} /></div>)}
  </div>
);

export const Empty = ({ icon: Icon, title, children }) => (
  <div className="empty">
    {Icon && <Icon size={40} strokeWidth={1.5} aria-hidden="true" />}
    <h2>{title}</h2>
    {children}
  </div>
);

export const Failed = ({ what, error, onRetry }) => (
  <Note tone="bad" title={`${what} could not be loaded`} role="alert">
    <p>{error}</p>
    {onRetry && <div className="actions"><button type="button" className="btn" onClick={onRetry}>Try again</button></div>}
  </Note>
);

/** The answer to a form. On a phone it is below the form, so the page moves there. While it loads, it is
    as high as the screen (in ui.css). Otherwise the page would be too short to move that far. */
export function AnswerArea({ waiting, className, children }) {
  const { still } = usePreferences();
  const area = useRef(null);
  const asked = useRef(false);
  if (waiting) asked.current = true;
  useEffect(() => {
    if (waiting && window.innerWidth < 900) area.current.scrollIntoView({ behavior: still ? 'auto' : 'smooth' });
  }, [waiting, still]);
  return (
    <div ref={area} className={cx('answer', waiting && 'answer-waiting', className)}>
      <p className="sr-only" role="status">{waiting ? 'Please wait' : asked.current && 'The answer is here'}</p>
      {children}
    </div>
  );
}

/** Shows the grey shapes, the error or the content of a `useLoad` result. */
export function Loaded({ from, what, lines, waiting, children }) {
  if (from.data) return children(from.data);
  if (from.error) return <Failed what={what} error={from.error} onRetry={from.reload} />;
  return waiting || <Skeleton lines={lines} />;
}

/** A large part that is loaded only when it is shown. `load` promises a component, which gets the other values.
    Without a connection only this part is missing, not the page. */
export function Later({ load, what, lines, ...values }) {
  const part = useLoad(async () => ({ data: await load() }));
  return <Loaded from={part} what={what} lines={lines}>{(Part) => <Part {...values} />}</Loaded>;
}

/* ── Movement ───────────────────────────────────────────── */

/** Counts up to the value once. Screen readers get the final value. */
export function CountUp({ value, format = (number) => Math.round(number).toLocaleString('en-IN') }) {
  const { still } = usePreferences();
  const [shown, setShown] = useState(still ? value : 0);
  const at = useRef(still ? value : 0);
  useEffect(() => {
    if (still) { at.current = value; setShown(value); return undefined; }
    const run = animate(at.current, value, {
      duration: 0.7, ease: 'easeOut', onUpdate: (number) => { at.current = number; setShown(number); },
    });
    return () => run.stop();
  }, [value, still]);
  return <><span className="number" aria-hidden="true">{format(shown)}</span><span className="sr-only">{format(value)}</span></>;
}

/** Grows once from the left. `share` is between 0 and 1. */
export const Bar = ({ share, color }) => (
  <span className="bar" aria-hidden="true">
    <span style={{ width: `${Math.min(Math.max(share, 0), 1) * 100}%`, ...(color && { background: color }) }} />
  </span>
);

/** Rows that close when they leave the list. Each child needs a key. */
export const LeavingList = ({ children, className }) => (
  <div className={className}>
    <AnimatePresence initial={false}>{children}</AnimatePresence>
  </div>
);
export function LeavingRow({ children, className }) {
  const here = useIsPresent();
  return (
    <motion.div className={className} exit={{ opacity: 0, height: 0 }} transition={{ duration: 0.25, ease: EASE }} style={{ overflow: here ? undefined : 'hidden' }}>
      {children}
    </motion.div>
  );
}

/** Draws itself once. */
export const Tick = () => (
  <svg className="tick" viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="32" r="32" /><path d="M20 33l8 8 16-17" /></svg>
);

/* ── Window in front of the page ────────────────────────── */

export function Dialog({ title, onClose, children }) {
  const id = useId();
  const box = useRef(null);
  // A layout effect closes it before it leaves the page. Only then the focus goes back to the button that opened it.
  useLayoutEffect(() => {
    const dialog = box.current;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  return (
    <dialog
      ref={box} className="dialog" aria-labelledby={id}
      onCancel={(event) => { event.preventDefault(); onClose(); }}
      onClick={(event) => { if (event.target === box.current) onClose(); }}  // beside the window
    >
      <div className="dialog-body">
        <div className="dialog-head">
          <h2 id={id}>{title}</h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Close"><X size={22} /></button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
