import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useNotifications } from '../context/NotificationContext';

const badge = {
  marginLeft: 6, padding: '1px 7px', borderRadius: 10,
  background: '#c62828', color: 'white', fontSize: 12, fontWeight: 700,
};

export default function NotificationBell({ style }) {
  const navigate = useNavigate();
  const { unread } = useNotifications();
  return (
    <button
      type="button" style={style} onClick={() => navigate('/notifications')}
      aria-label={unread ? `Notifications, ${unread} unread` : 'Notifications'}
    >
      🔔{unread > 0 && <span style={badge}>{unread > 99 ? '99+' : unread}</span>}
    </button>
  );
}
