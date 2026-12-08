import React from 'react';

interface Props {
  className?: string;
  variant?: 'large' | 'avatar';
}

export const BlueBlobCharacter: React.FC<Props> = ({ className = '', variant = 'large' }) => {
  if (variant === 'avatar') {
    return (
      <div className={`relative inline-block ${className}`}>
        {/* Tilted Blue Square character with rounded corners and pill eyes */}
        <div className="w-20 h-20 bg-gluco-blue rounded-3xl border-2 border-gluco-black transform -rotate-6 shadow-brutal flex items-center justify-center relative overflow-hidden transition-transform hover:rotate-0 duration-300">
          {/* Eyes */}
          <div className="flex gap-2.5 items-center">
            <div className="w-2.5 h-6 bg-gluco-black rounded-full" />
            <div className="w-2.5 h-6 bg-gluco-black rounded-full" />
          </div>
          {/* Highlight sheen */}
          <div className="absolute top-1 left-2 w-14 h-4 bg-white/15 rounded-full blur-[1px]" />
        </div>
      </div>
    );
  }

  return (
    <div className={`relative ${className}`}>
      {/* Organic blob SVG with electric blue fill and black pill eyes */}
      <svg
        viewBox="0 0 320 280"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="w-full h-full drop-shadow-[0_8px_16px_rgba(43,89,255,0.2)]"
      >
        {/* Smooth asymmetrical blob */}
        <path
          d="M30 180 C10 80, 80 15, 180 20 C270 25, 310 110, 290 200 C275 265, 190 275, 120 265 C60 255, 45 230, 30 180 Z"
          fill="#2F54EB"
          stroke="#0F0F11"
          strokeWidth="3.5"
        />
        {/* Left Pill Eye */}
        <rect
          x="120"
          y="105"
          width="18"
          height="46"
          rx="9"
          fill="#0F0F11"
          transform="rotate(6 120 105)"
        />
        {/* Right Pill Eye */}
        <rect
          x="160"
          y="112"
          width="18"
          height="46"
          rx="9"
          fill="#0F0F11"
          transform="rotate(6 160 112)"
        />
        {/* Soft highlight */}
        <ellipse cx="140" cy="50" rx="60" ry="18" fill="white" fillOpacity="0.15" />
      </svg>
    </div>
  );
};
