import React from 'react';

interface Props {
  className?: string;
  state?: 'stable' | 'rising' | 'falling';
}

export const MarshmallowCharacter: React.FC<Props> = ({ className = '', state = 'stable' }) => {
  return (
    <div className={`relative inline-block ${className}`}>
      <svg
        viewBox="0 0 160 110"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="w-full h-full"
      >
        {/* Soft shadow */}
        <ellipse cx="80" cy="98" rx="65" ry="8" fill="#E2DDD0" />
        
        {/* Pill/Marshmallow Body leaning back comfortably */}
        <rect
          x="35"
          y="25"
          width="82"
          height="66"
          rx="32"
          fill="#FAF8F2"
          stroke="#0F0F11"
          strokeWidth="3"
        />

        {/* Happy closed curve eyes */}
        <path
          d="M60 48 Q 66 42 72 48"
          stroke="#0F0F11"
          strokeWidth="3"
          strokeLinecap="round"
          fill="none"
        />
        <path
          d="M84 48 Q 90 42 96 48"
          stroke="#0F0F11"
          strokeWidth="3"
          strokeLinecap="round"
          fill="none"
        />

        {/* Cheerful small smile */}
        <path
          d="M74 58 Q 78 63 82 58"
          stroke="#0F0F11"
          strokeWidth="2.5"
          strokeLinecap="round"
          fill="none"
        />

        {/* Blush cheeks */}
        <circle cx="56" cy="54" r="4" fill="#FFC0CB" />
        <circle cx="100" cy="54" r="4" fill="#FFC0CB" />

        {/* Resting left arm */}
        <path
          d="M36 58 Q 20 68 25 76 Q 30 78 40 70"
          stroke="#0F0F11"
          strokeWidth="2.8"
          strokeLinecap="round"
          fill="#FAF8F2"
        />

        {/* Resting right arm / leg propped up */}
        <path
          d="M115 62 Q 135 68 132 80 Q 124 82 110 74"
          stroke="#0F0F11"
          strokeWidth="2.8"
          strokeLinecap="round"
          fill="#FAF8F2"
        />

        {/* Feet relaxing forward */}
        <ellipse cx="62" cy="90" rx="9" ry="6" fill="#FAF8F2" stroke="#0F0F11" strokeWidth="2.5" />
        <ellipse cx="88" cy="90" rx="9" ry="6" fill="#FAF8F2" stroke="#0F0F11" strokeWidth="2.5" />
      </svg>
    </div>
  );
};
