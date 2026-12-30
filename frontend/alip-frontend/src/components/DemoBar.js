import React, { useEffect, useState } from 'react';
import { getServerInfo } from '../services/api';

const STYLE = {
  position: 'fixed', left: 0, right: 0, bottom: 0, zIndex: 900, padding: '6px 12px', pointerEvents: 'none',
  textAlign: 'center', fontSize: 13, fontWeight: 600, color: '#3b2600', background: '#ffd166',
};

/** Shown on every page while the server uses invented sample data. */
export default function DemoBar() {
  const [demo, setDemo] = useState(false);
  useEffect(() => {
    getServerInfo().then(({ data }) => setDemo(Boolean(data.demo))).catch(() => {});
  }, []);
  useEffect(() => {
    document.body.style.paddingBottom = demo ? '36px' : '';  // keeps the end of the page visible
  }, [demo]);
  return demo ? <div role="note" style={STYLE}>Demo data: the people, listings and shipments here are invented.</div> : null;
}
