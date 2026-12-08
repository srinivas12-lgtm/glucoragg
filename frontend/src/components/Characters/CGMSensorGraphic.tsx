import React from 'react';

export const CGMSensorGraphic: React.FC<{ className?: string }> = ({ className = '' }) => {
  return (
    <div className={`relative flex items-center justify-center p-6 ${className}`}>
      <svg
        viewBox="0 0 280 140"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="w-full max-w-[260px] h-auto"
      >
        {/* Sensor Patch (Oval with center circle) */}
        <g transform="translate(15, 20)">
          {/* Shadow */}
          <rect x="3" y="3" width="56" height="96" rx="28" fill="#E0DCD0" />
          {/* Main sensor oval body */}
          <rect
            x="0"
            y="0"
            width="56"
            height="96"
            rx="28"
            fill="#FAF8F2"
            stroke="#0F0F11"
            strokeWidth="3"
          />
          {/* Sensor transmitter dot */}
          <circle cx="28" cy="48" r="5" fill="#0F0F11" />
        </g>

        {/* Radio wave transmission dots */}
        <g transform="translate(90, 68)">
          <circle cx="0" cy="0" r="3" fill="#0F0F11" />
          <circle cx="18" cy="-4" r="3" fill="#0F0F11" />
          <circle cx="36" cy="-2" r="3" fill="#0F0F11" />
          <circle cx="54" cy="0" r="3" fill="#0F0F11" />
          <path
            d="M 5 -12 Q 27 -20 49 -12"
            stroke="#0F0F11"
            strokeWidth="2"
            strokeDasharray="3 3"
            fill="none"
          />
        </g>

        {/* Smartphone Receiver with Bluetooth Symbol */}
        <g transform="translate(180, 20)">
          {/* Shadow */}
          <rect x="3" y="3" width="60" height="96" rx="14" fill="#E0DCD0" />
          {/* Phone body */}
          <rect
            x="0"
            y="0"
            width="60"
            height="96"
            rx="14"
            fill="#FAF8F2"
            stroke="#0F0F11"
            strokeWidth="3"
          />
          {/* Bluetooth icon */}
          <path
            d="M 28 32 L 28 64 L 38 54 L 20 40 L 38 40 L 28 48"
            stroke="#0F0F11"
            strokeWidth="2.8"
            strokeLinecap="round"
            strokeLinejoin="round"
            fill="none"
          />
        </g>
      </svg>
    </div>
  );
};
