import React from 'react';

/** The same drawing as public/icon.svg, without the background. */
export default function Brand({ size = 34 }) {
  return (
    <span className="brand">
      <svg width={size} height={size} viewBox="60 60 392 424" aria-hidden="true">
        <path d="M256 268V372" stroke="currentColor" strokeWidth="24" strokeLinecap="round" />
        <path d="M256 268C256 168 318 108 416 104C416 214 354 268 256 268Z" fill="#f2b32a" />
        <path d="M256 318C256 236 200 186 108 182C108 272 164 318 256 318Z" fill="currentColor" />
        <path d="M72 414Q256 342 440 414M130 462Q256 412 382 462" fill="none" stroke="currentColor" strokeOpacity=".6" strokeWidth="20" strokeLinecap="round" />
      </svg>
      ALIP
    </span>
  );
}
