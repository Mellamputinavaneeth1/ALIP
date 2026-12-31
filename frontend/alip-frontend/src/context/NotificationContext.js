import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import toast from 'react-hot-toast';
import { getUnreadNotifications } from '../services/api';
import { useAuth } from './AuthContext';

const CHECK_EVERY_MS = 30 * 1000;
const NOTHING = { unread: 0, newest: null, arrivals: 0 };  // arrivals: how often something new came in

const NotificationContext = createContext(NOTHING);

/** Checks for new notifications while someone is logged in and the tab is visible. */
export function NotificationProvider({ children }) {
  const { user } = useAuth();
  const userId = user?.user_id;
  const [state, setState] = useState(NOTHING);
  const current = useRef(null);   // the user whose replies we accept
  const newest = useRef(undefined);

  const check = useCallback(async () => {
    if (!userId) return;
    try {
      const { data } = await getUnreadNotifications();
      if (current.current !== userId) return;  // logged out or changed user meanwhile
      const isNew = newest.current !== undefined && data.newest && data.newest !== newest.current
        && (!newest.current || new Date(data.newest) > new Date(newest.current));
      const arrived = isNew && data.unread > 0;
      if (arrived) toast('You have a new alert', { icon: '🔔', id: 'new-notification' });
      newest.current = data.newest;
      setState((before) => ({ unread: data.unread, newest: data.newest, arrivals: before.arrivals + (arrived ? 1 : 0) }));
    } catch {
      // The next check tries again. An expired login is handled in api.js.
    }
  }, [userId]);

  useEffect(() => {
    current.current = userId;
    newest.current = undefined;
    setState(NOTHING);
    if (!userId) return undefined;

    let timer;
    const start = () => {
      clearInterval(timer);
      if (document.hidden) return;
      check();
      timer = setInterval(check, CHECK_EVERY_MS);
    };
    start();
    document.addEventListener('visibilitychange', start);
    return () => {
      current.current = null;
      clearInterval(timer);
      document.removeEventListener('visibilitychange', start);
    };
  }, [userId, check]);

  return (
    <NotificationContext.Provider value={{ ...state, check }}>{children}</NotificationContext.Provider>
  );
}

export const useNotifications = () => useContext(NotificationContext);

/** Runs `action` when an alert arrives while the page is open, so an offer or an answer appears by itself. */
export function useOnAlert(action) {
  const { arrivals } = useNotifications();
  const seen = useRef(arrivals);
  useEffect(() => {
    const isNew = arrivals > seen.current;
    seen.current = arrivals;
    if (isNew) action();
  }, [arrivals, action]);
}