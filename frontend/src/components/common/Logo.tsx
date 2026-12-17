import React from 'react';

export const PocketProofLogo: React.FC<{ className?: string }> = ({ className = 'w-9 h-9' }) => (
  <svg
    viewBox="0 0 44 44"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
    aria-label="PocketProof logo"
  >
    <rect x="2" y="2" width="40" height="40" rx="11" fill="#4F46E5" />
    {/* Document outline */}
    <path
      d="M14 10.5C14 9.67 14.67 9 15.5 9H24.2L30 14.8V32.5C30 33.33 29.33 34 28.5 34H15.5C14.67 34 14 33.33 14 32.5V10.5Z"
      fill="white"
      fillOpacity="0.96"
    />
    <path d="M24 9V14.5C24 14.78 24.22 15 24.5 15H30" fill="#C7D2FE" />
    {/* Subtle verification check */}
    <path
      d="M17.5 17.5L19.5 19.5L23.2 15.8"
      stroke="#059669"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    {/* Search magnifier symbol */}
    <circle cx="22.5" cy="24.5" r="4.5" stroke="#3730A3" strokeWidth="2.1" fill="#EEF2FF" />
    <path d="M25.8 27.8L28.8 30.8" stroke="#3730A3" strokeWidth="2.2" strokeLinecap="round" />
  </svg>
);
