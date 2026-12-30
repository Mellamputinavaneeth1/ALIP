import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import {
  getErrorMessage, getNotifications, markAllNotificationsRead, markNotificationRead,
} from '../services/api';
import { MarketPage } from '../components/Market';
import { useAuth } from '../context/AuthContext';
import { useNotifications } from '../context/NotificationContext';

const ICONS = { supply: '🗺️', weather: '🌦️', listing: '📦', shipment: '🚚' };
const SEVERITY = { danger: '⚠️ Danger', warning: '❗ Please note' };

const time = (value) => new Date(value).toLocaleString('en-IN', {
  day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit',
});

export default function Notifications() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { newest, check } = useNotifications();
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [failed, setFailed] = useState(false);
  const latest = useRef(0);
  const isBroker = user?.role === 'broker';

  const load = useCallback(async () => {
    const number = ++latest.current;  // ignore an older, slower reply
    try {
      const { data } = await getNotifications({ unread_only: unreadOnly, page });
      if (number === latest.current) { setResult(data); setFailed(false); }
    } catch (error) {
      if (number === latest.current) {
        setFailed(true);
        toast.error(getErrorMessage(error, 'Could not load your notifications'));
      }
    }
  }, [unreadOnly, page]);

  // `newest` changes when the regular check finds something new
  useEffect(() => { load(); }, [load, newest]);

  const run = async (request) => {
    try {
      await request;
    } catch (error) {
      toast.error(getErrorMessage(error, 'This did not work. Please try again.'));
    }
    await Promise.all([load(), check()]);
  };

  const open = (note) => {
    // The page may close before this ends, so the count is updated afterwards
    if (!note.is_read) markNotificationRead(note.id).then(check, () => {});
    navigate(note.link);
  };

  const show = (onlyUnread) => { setResult(null); setPage(1); setUnreadOnly(onlyUnread); };
  const notes = result?.notifications || [];

  return (
    <MarketPage title="🔔 Notifications" back={isBroker ? '/broker' : '/farmer'} broker={isBroker}>
      <div className="mk-tabs">
        <button type="button" className="mk-btn" aria-pressed={!unreadOnly} onClick={() => show(false)}>All</button>
        <button type="button" className="mk-btn" aria-pressed={unreadOnly} onClick={() => show(true)}>
          Unread{result ? ` (${result.unread})` : ''}
        </button>
        {result?.unread > 0 && page === 1 && notes.length > 0 && (
          <button type="button" className="mk-btn" onClick={() => run(markAllNotificationsRead(notes[0].created_at))}>
            ✓ Mark all as read
          </button>
        )}
      </div>

      {!isBroker && !user?.location && (
        <p className="mk-note">
          ℹ️ Add your place in your profile to receive weather and supply alerts for it.{' '}
          <button type="button" className="mk-btn" onClick={() => navigate('/profile')}>Open profile</button>
        </p>
      )}

      {!result && <p>{failed ? 'Your notifications could not be loaded.' : 'Loading...'}</p>}
      {result && notes.length === 0 && (
        <div className="mk-card mk-empty">
          <h2>{unreadOnly ? 'Nothing unread' : 'No notifications yet'}</h2>
          <p>
            {isBroker
              ? 'You will be told about answers from farmers and unusual supply in a region.'
              : 'You will be told about offers from brokers, dangerous weather and unusual supply in your region.'}
          </p>
        </div>
      )}

      {notes.map((note) => (
        <article key={note.id} className={note.is_read ? 'mk-card mk-notice' : 'mk-card mk-notice mk-notice-new'}>
          <div className="mk-card-top">
            <h3>{ICONS[note.kind] || '🔔'} {note.title}</h3>
            {note.ended
              ? <span className="mk-badge">✓ Ended</span>
              : SEVERITY[note.severity] && <span className={`mk-badge mk-badge-${note.severity}`}>{SEVERITY[note.severity]}</span>}
          </div>
          <p>{note.message}</p>
          <p className="mk-muted">
            {!note.is_read && <strong>New · </strong>}{time(note.created_at)}
          </p>
          <div className="mk-actions">
            {note.link && (
              <button type="button" className={isBroker ? 'mk-btn mk-btn-broker' : 'mk-btn mk-btn-main'} onClick={() => open(note)}>Open</button>
            )}
            {!note.is_read && (
              <button type="button" className="mk-btn" onClick={() => run(markNotificationRead(note.id))}>Mark as read</button>
            )}
          </div>
        </article>
      ))}

      {result?.pages > 1 && (
        <div className="mk-actions" style={{ justifyContent: 'center', alignItems: 'center' }}>
          <button type="button" className="mk-btn" disabled={result.page <= 1} onClick={() => setPage(result.page - 1)}>← Newer</button>
          <span>Page {result.page} of {result.pages}</span>
          <button type="button" className="mk-btn" disabled={result.page >= result.pages} onClick={() => setPage(result.page + 1)}>Older →</button>
        </div>
      )}
    </MarketPage>
  );
}
