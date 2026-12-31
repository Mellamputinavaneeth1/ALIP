import {
  CircleCheck, CircleX, Cloud, CloudDrizzle, CloudFog, CloudLightning, CloudRain, CloudSun, Droplets, Moon,
  Snowflake, Sprout, SprayCan, Sun, Tractor, TriangleAlert, Wheat,
} from 'lucide-react';

/* Words, signs and times that the weather page and the farmer's home page share */

const INDIA = { timeZone: 'Asia/Kolkata' };

export const formatTime = (iso) => new Date(iso).toLocaleTimeString('en-IN', { ...INDIA, hour: 'numeric', minute: '2-digit' });
export const formatDay = (iso) => new Date(iso).toLocaleDateString('en-IN', { ...INDIA, weekday: 'short', day: 'numeric', month: 'short' });
export const hourInIndia = () => Number(new Intl.DateTimeFormat('en-GB', { ...INDIA, hour: 'numeric', hour12: false }).format(new Date())) % 24;
export const isNightHour = (hour) => hour < 6 || hour >= 18;

export function greeting() {
  const hour = hourInIndia();
  if (hour < 12) return 'Good morning';
  return hour < 17 ? 'Good afternoon' : 'Good evening';
}
export const todayInIndia = () => new Date().toLocaleDateString('en-IN', { ...INDIA, weekday: 'long', day: 'numeric', month: 'long' });

export const formatWindow = (time) => (
  time.available ? `${formatDay(time.start)}, ${formatTime(time.start)} to ${formatTime(time.end)}` : 'None in the next 48 hours'
);

const ICONS = { Clear: Sun, Clouds: Cloud, Rain: CloudRain, Drizzle: CloudDrizzle, Thunderstorm: CloudLightning, Snow: Snowflake };

export const weatherIcon = (group, night = false) => {
  if (group === 'Clear' && night) return Moon;
  if (group === 'Clouds' && !night) return CloudSun;
  return ICONS[group] || CloudFog;
};

/** Is this work possible? Always a word and a sign, never only a colour. */
export const ANSWERS = {
  safe: { label: 'Good now', short: 'Yes', icon: CircleCheck, tone: 'good' },
  warning: { label: 'Take care', short: 'Careful', icon: TriangleAlert, tone: 'warn' },
  unsafe: { label: 'Not now', short: 'No', icon: CircleX, tone: 'bad' },
};

export const WORK = {
  spraying: { label: 'Spraying', icon: SprayCan },
  irrigation: { label: 'Watering', icon: Droplets },
  harvesting: { label: 'Harvesting', icon: Wheat },
  fertilizer: { label: 'Fertilizer', icon: Sprout },
  field_work: { label: 'Field work', icon: Tractor },
};
