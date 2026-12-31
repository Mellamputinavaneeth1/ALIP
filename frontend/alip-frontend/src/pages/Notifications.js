import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { Bell, Check, CheckCheck, MapPin } from 'lucide-react';
import { getErrorMessage, getNotifications, markAllNotificationsRead, markNotificationRead } from '../services/api';
import { ALERT_ICONS, ALERT_TONES } from '../components/NewestAlerts';
import { Badge, Card, Empty, LeavingList, LeavingRow, Loaded, Note, Page, Pager, Skeleton, Tabs } from '../components/ui';
import useLoad from '../components/useLoad';
import { useAuth } from '../context/AuthContext';
import { useNotifications, useOnAlert } from '../context/NotificationContext';
import './Alerts.css';

const SEVERITY = { danger: { label: 'Danger', tone: 'bad' }, warning: { label: 'Please note', tone: 'warn' } };

const time = (value) => new Date(value).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' });

/** "Today", "Yesterday" or the date. */
function dayName(value) {
  const date = new Date(value);
  const start = (moment) => new Date(moment.getFullYear(), moment.getMonth(), moment.getDate());
  const days = Math.round((start(new Date()) - start(date)) / (24 * 60 * 60 * 1000));
  if (days === 0) return 'Today';
  if (days === 1) return 'Yesterday';
  return date.toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
}

function Alert({ note, busy, onOpen, onRead }) {
  const Icon = ALERT_ICONS[note.kind] || Bell;
  const severity = SEVERITY[note.severity];
  return (
    <article className={note.is_read ? 'alert' : 'alert alert-new'}>
      <span className={`row-icon ${!note.ended && ALERT_TONES[note.severity] ? `tone-${ALERT_TONES[note.severity]}` : ''}`}><Icon size={22} aria-hidden="true" /></span>
      <div className="alert-text">
        <h3>{!note.is_read && <span className="sr-only">New: </span>}{note.title}</h3>
        <p>{note.message}</p>
        <p className="alert-foot">
          <span className="muted">{time(note.created_at)}</span>
          {note.ended ? <Badge icon={Check}>Over</Badge> : severity && <Badge tone={severity.tone}>{severity.label}</Badge>}
        </p>
      </div>
      <div className="alert-actions">
        {note.link && <button type="button" className="btn" onClick={onOpen}>Open</button>}
        {!note.is_read && <button type="button" className="btn" disabled={busy} onClick={onRead}>Mark as read</button>}
      </div>
    </article>
  );
}

export default function Notifications() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { check } = useNotifications();
  const [show, setShow] = useState({ tab: 'all', page: 1 });
  const [busy, setBusy] = useState(false);
  const from = useLoad(() => getNotifications({ unread_only: show.tab === 'unread', page: show.page }), `${show.tab}-${show.page}`);
  const { reload } = from;
  const isBroker = user.role === 'broker';
  useOnAlert(() => reload(true));

  const run = async (request) => {
    setBusy(true);
    try {
      await request;
    } catch (error) {
      toast.error(getErrorMessage(error, 'This did not work. Please try again.'));
    }
    await Promise.all([reload(true), check()]);
    setBusy(false);
  };

  const open = (note) => {
    // The page may close before this ends, so the count is updated afterwards
    if (!note.is_read) markNotificationRead(note.id).then(check, () => {});
    navigate(note.link);
  };

  const notes = from.data?.notifications || [];
  const readAll = from.data?.unread > 0 && show.page === 1 && notes.length > 0 && (
    <button type="button" className="btn" disabled={busy} onClick={() => run(markAllNotificationsRead(notes[0].created_at))}>
      <CheckCheck size={20} aria-hidden="true" /> Mark all as read
    </button>
  );

  return (
    <Page
      narrow title="Alerts" actions={readAll}
      intro={isBroker ? 'Answers from farmers, news about shipments and unusual supply.' : 'Offers from brokers, dangerous weather and unusual supply near you.'}
    >
      <div className="stack">
        <Tabs
          label="Alerts" value={show.tab} onChange={(tab) => setShow({ tab, page: 1 })}
          items={[{ id: 'all', label: 'All' }, { id: 'unread', label: 'Unread', count: from.data?.unread }]}
        />
        {!isBroker && !user.location && (
          <Note title="Where is your farm?" icon={MapPin}>
            <p>With your place in your profile you also get weather and supply alerts.</p>
            <div className="actions"><Link className="btn" to="/profile">Add my place</Link></div>
          </Note>
        )}
        <Loaded from={from} what="Your alerts" waiting={<Card><Skeleton lines={8} /></Card>}>
          {({ page, pages }) => (
            <>
              {notes.length === 0 ? (
                <Card><Empty icon={Bell} title={show.tab === 'unread' ? 'You have read everything' : 'No alerts yet'}><p>{show.tab === 'unread' ? 'New alerts appear here by themselves.' : 'ALIP tells you here when something needs you.'}</p></Empty></Card>
              ) : (
                <Card className="alerts">
                  <LeavingList>
                    {notes.map((note, i) => {
                      const day = dayName(note.created_at);
                      return (
                        <LeavingRow key={note.id}>
                          {(i === 0 || dayName(notes[i - 1].created_at) !== day) && <h2 className="alert-day">{day}</h2>}
                          <Alert note={note} busy={busy} onOpen={() => open(note)} onRead={() => run(markNotificationRead(note.id))} />
                        </LeavingRow>
                      );
                    })}
                  </LeavingList>
                </Card>
              )}
              <Pager page={page} pages={pages} onChange={(to) => setShow({ ...show, page: to })} back="Newer" next="Older" />
            </>
          )}
        </Loaded>
      </div>
    </Page>
  );
}
