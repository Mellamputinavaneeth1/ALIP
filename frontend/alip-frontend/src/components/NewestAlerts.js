import React from 'react';
import { Bell, CloudSun, ChartColumn, Store, Truck } from 'lucide-react';
import { Card, CardLink, Loaded, Row } from './ui';

export const ALERT_ICONS = { supply: ChartColumn, weather: CloudSun, listing: Store, shipment: Truck };
export const ALERT_TONES = { danger: 'bad', warning: 'warn' };

/** The three newest unread alerts, on both home pages. */
export default function NewestAlerts({ from, index }) {
  return (
    <Card title="Newest alerts" icon={Bell} index={index} action={<CardLink to="/notifications">All</CardLink>}>
      <Loaded from={from} what="Your alerts">
        {({ notifications }) => (notifications.length ? (
          <div className="rows">
            {notifications.slice(0, 3).map((note) => (
              <Row key={note.id} to={note.link || '/notifications'} icon={ALERT_ICONS[note.kind] || Bell} tone={ALERT_TONES[note.severity]} title={note.title} text={note.message} />
            ))}
          </div>
        ) : <p className="muted">Nothing new.</p>)}
      </Loaded>
    </Card>
  );
}
