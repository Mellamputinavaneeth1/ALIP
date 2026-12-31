import React, { useEffect, useState } from 'react';
import { getServerInfo } from '../services/api';

/** Shown on every page while the server uses invented sample data. */
export default function DemoBar() {
  const [demo, setDemo] = useState(false);
  useEffect(() => {
    let active = true;
    getServerInfo().then(({ data }) => active && setDemo(Boolean(data.demo))).catch(() => {});
    return () => { active = false; };
  }, []);
  return demo ? <div role="note" className="demo-bar">Demo data: the people, listings and shipments here are invented.</div> : null;
}
