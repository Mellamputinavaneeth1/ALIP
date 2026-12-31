import React from 'react';
import { Bell } from 'lucide-react';
import { useNotifications } from '../context/NotificationContext';

/** Swings once each time something new arrives. */
export default function NotificationBell() {
  const { arrivals } = useNotifications();
  return <Bell key={arrivals} size={24} aria-hidden="true" className={arrivals ? 'bell bell-rings' : 'bell'} />;
}
