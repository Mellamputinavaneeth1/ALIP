import { useCallback, useEffect, useRef, useState } from 'react';
import { getErrorMessage } from '../services/api';

const START = { data: null, error: '', loading: true };

/**
 * Loads one thing for a screen: { data, error, loading, reload }.
 * With another `key` it starts again. With the key `null` nothing is loaded.
 * `reload(true)` keeps the present content if it fails.
 */
export default function useLoad(request, key = '') {
  const [state, setState] = useState({ ...START, loading: key !== null });
  const latest = useRef(0);
  const current = useRef(request);
  useEffect(() => { current.current = request; });

  const reload = useCallback(async (quiet) => {
    const number = ++latest.current;  // a slower, older reply is ignored
    try {
      const { data } = await current.current();
      if (number === latest.current) setState({ data, error: '', loading: false });
    } catch (error) {
      if (number === latest.current) {
        const message = getErrorMessage(error, 'Please check your connection.');
        setState((before) => (quiet === true && before.data ? before : { data: null, error: message, loading: false }));
      }
    }
  }, []);

  useEffect(() => {
    if (key === null) { setState({ ...START, loading: false }); return undefined; }
    setState(START);  // never show the old answer for the new question
    reload();
    return () => { latest.current += 1; };
  }, [key, reload]);

  return { ...state, reload };
}
