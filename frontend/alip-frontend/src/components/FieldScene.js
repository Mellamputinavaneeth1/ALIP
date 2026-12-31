import React from 'react';
import './FieldScene.css';

/*
 * A field under the present weather. Everything that moves is on the right side, so text can stand on the left.
 * The movement ends after five seconds and the picture then stands still.
 */

const FAR = { x: 560, y: 212 };          // the point where the rows of the field meet
const ROWS = [-520, -300, -110, 60, 215, 360, 500, 640, 790, 960, 1160, 1400];
const STEPS = [0.28, 0.5, 0.76, 1.08];   // plants along a row, from far to near

const PLANTS = ROWS.slice(0, -1).flatMap((x, row) => {
  const middle = (x + ROWS[row + 1]) / 2;
  return STEPS.map((step) => ({
    key: `${row}-${step}`, order: Math.abs(row - 6) + STEPS.indexOf(step) * 2,
    x: FAR.x + (middle - FAR.x) * step, y: FAR.y + 88 * step, size: step * 0.9,
  })).filter((plant) => plant.x > -30 && plant.x < 830);
});

const DROPS = Array.from({ length: 30 }, (_, i) => ({
  x: 548 + ((i * 83) % 236), y: 104 + ((i * 47) % 98), delay: ((i * 29) % 80) / 100,
}));
const STARS = [[560, 34], [598, 92], [640, 26], [742, 30], [780, 84], [650, 150], [520, 74], [768, 156]];

const kindOf = (group) => {
  if (group === 'Clear') return 'clear';
  if (group === 'Clouds') return 'clouds';
  if (group === 'Rain' || group === 'Drizzle' || group === 'Thunderstorm') return 'rain';
  return 'haze';
};

const Cloud = ({ x, y, size, className }) => (
  <g transform={`translate(${x} ${y}) scale(${size})`}>
    <path className={`fs-cloud ${className}`} d="M-62 22a22 22 0 0 1 4-43 34 34 0 0 1 64-10 26 26 0 0 1 42 16 19 19 0 0 1 8 37z" />
  </g>
);

export default function FieldScene({ weather = 'Clear', night = false, growing = false }) {
  const kind = kindOf(weather);
  const cloudy = kind !== 'clear';
  return (
    <svg
      className={`fs fs-${kind} ${night ? 'fs-night' : ''} ${growing ? 'fs-growing' : ''}`}
      viewBox="0 0 800 300" preserveAspectRatio="xMaxYMax slice" aria-hidden="true"
    >
      <rect className="fs-sky" width="800" height="300" />
      {night && STARS.map(([x, y]) => <circle key={x} className="fs-star" cx={x} cy={y} r="1.8" />)}

      {kind !== 'rain' && !night && (
        <g className="fs-orb">
          <g transform="translate(686 78)">
            <g className="fs-rays">
              {Array.from({ length: 12 }, (_, i) => <path key={i} d="M0 -46V-58" transform={`rotate(${i * 30})`} />)}
            </g>
            <circle className="fs-sun" r="34" />
          </g>
        </g>
      )}
      {kind !== 'rain' && night && <path className="fs-orb fs-moon" d="M700 46a34 34 0 1 0 22 52 28 28 0 1 1 -22 -52z" />}

      {cloudy && <Cloud x={634} y={96} size={1.15} className="fs-cloud-a" />}
      {cloudy && <Cloud x={742} y={62} size={0.9} className="fs-cloud-b" />}
      {kind === 'rain' && DROPS.map((drop) => (
        <path key={`${drop.x}-${drop.y}`} className="fs-drop" d={`M${drop.x} ${drop.y}l-4 15`} style={{ animationDelay: `${drop.delay}s` }} />
      ))}
      {weather === 'Thunderstorm' && <path className="fs-bolt" d="M690 104l-16 28h13l-8 24 24-32h-13l10-20z" />}
      {kind === 'haze' && [136, 156, 176].map((y, i) => <path key={y} className="fs-bank" d={`M${530 + i * 24} ${y}h210`} />)}

      <path className="fs-hills" d="M0 214V196Q90 174 190 188T390 184 590 192 800 176V214z" />
      <path className="fs-soil" d="M0 212H800V300H0z" />
      {ROWS.map((x) => <path key={x} className="fs-furrow" d={`M${FAR.x} ${FAR.y}L${x - 13} 300H${x + 13}z`} />)}
      {PLANTS.map(({ key, x, y, size, order }) => (
        <g key={key} transform={`translate(${x} ${y}) scale(${size})`}>
          <path className="fs-plant" style={{ animationDelay: `${order * 45}ms` }} d="M0 0V-9C0 -20 9 -26 21 -26 21 -14 12 -9 0 -9 0 -9 -11 -10 -18 -19 -7 -21 0 -15 0 -9" />
        </g>
      ))}
    </svg>
  );
}
