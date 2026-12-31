import React from 'react';
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { usePreferences } from '../context/PreferencesContext';
import { pricePerKg } from './Market';

/* Every chart of the app. The chart library is large, so a page loads this file with <Later>, when a chart is shown. */

const AXIS = { tick: { fill: 'var(--ink-2)', fontSize: 13 }, axisLine: false, tickLine: false };
const GRID = { vertical: false, stroke: 'var(--line)' };

function ChartTip({ active, payload, unit = '', format = (value) => `${value} ${unit}` }) {
  if (!active || !payload?.length) return null;
  return <div className="chart-tip"><strong className="number">{format(payload[0].value)}</strong><span>{payload[0].payload.name}</span></div>;
}

function useGrowing() {
  const { still } = usePreferences();
  return { isAnimationActive: !still, animationDuration: 500 };
}

/** The price today and on the next days. `points`: { name, number, price } */
export function PriceChart({ points }) {
  const growing = useGrowing();
  return (
    <ResponsiveContainer width="100%" height={200}>
      <AreaChart data={points} margin={{ top: 12, right: 12, left: -14, bottom: 0 }}>
        <CartesianGrid {...GRID} />
        <XAxis dataKey="number" {...AXIS} tickFormatter={(number) => (number ? `+${number}` : 'Today')} />
        <YAxis {...AXIS} domain={[0, 'auto']} />
        <Tooltip content={<ChartTip format={pricePerKg} />} cursor={{ stroke: 'var(--line-strong)' }} />
        <Area type="linear" dataKey="price" stroke="var(--mark)" strokeWidth={2} fill="var(--mark)" fillOpacity={0.12} activeDot={{ r: 5 }} {...growing} />
      </AreaChart>
    </ResponsiveContainer>
  );
}

/** Temperature and rain in steps of 3 hours. `points`: { name, day, temp, rain } */
export function WeatherCharts({ points }) {
  const growing = useGrowing();
  const ticks = points.filter((point, i) => i === 0 || point.day !== points[i - 1].day).map((point) => point.name);  // one label a day
  const shared = [
    <CartesianGrid key="grid" {...GRID} />,
    <XAxis key="x" dataKey="name" ticks={ticks} interval={0} {...AXIS} tickFormatter={(name) => name.split(',')[0]} />,
  ];
  const size = { data: points, margin: { top: 10, right: 12, left: -14, bottom: 0 } };
  return (
    <>
      <h2 className="wa-chart-title">Temperature in °C</h2>
      <ResponsiveContainer width="100%" height={190}>
        <LineChart {...size}>
          {shared}
          <YAxis {...AXIS} domain={['dataMin - 2', 'dataMax + 2']} allowDecimals={false} tickFormatter={Math.round} />
          <Tooltip content={<ChartTip unit="°C" />} cursor={{ stroke: '#84928a' }} />
          <Line dataKey="temp" type="linear" stroke="#c2500a" strokeWidth={2} dot={false} activeDot={{ r: 5 }} {...growing} />
        </LineChart>
      </ResponsiveContainer>
      <h2 className="wa-chart-title">Rain in mm for every 3 hours</h2>
      {points.some((point) => point.rain > 0) ? (
        <ResponsiveContainer width="100%" height={170}>
          <BarChart {...size}>
            {shared}
            <YAxis {...AXIS} domain={[0, (most) => Math.max(2, Math.ceil(most))]} allowDecimals={false} />
            <Tooltip content={<ChartTip unit="mm" />} cursor={{ fill: '#f1f4ef' }} />
            <Bar dataKey="rain" fill="#2a6fbf" maxBarSize={20} radius={[4, 4, 0, 0]} {...growing} />
          </BarChart>
        </ResponsiveContainer>
      ) : <p>No rain is expected until {points[points.length - 1].name}.</p>}
    </>
  );
}
