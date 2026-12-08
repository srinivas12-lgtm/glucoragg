import React from 'react';
import { Smile } from 'lucide-react';

interface StickerProps {
  text: string;
  variant?: 'lime' | 'blue' | 'yellow' | 'pink' | 'white';
  rotation?: string;
  className?: string;
  withSmile?: boolean;
}

export const StickerBadge: React.FC<StickerProps> = ({
  text,
  variant = 'lime',
  rotation = '-rotate-3',
  className = '',
  withSmile = false,
}) => {
  const bgColors = {
    lime: 'bg-gluco-lime text-gluco-black',
    blue: 'bg-gluco-blue text-white',
    yellow: 'bg-gluco-yellow text-gluco-black',
    pink: 'bg-gluco-pink text-white',
    white: 'bg-white text-gluco-black',
  };

  return (
    <div
      className={`inline-flex items-center gap-1.5 px-3 py-1.5 border-2 border-gluco-black shadow-brutal-sm rounded-xl font-display uppercase tracking-wide text-xs sm:text-sm font-black transform ${rotation} select-none transition-transform hover:scale-105 ${bgColors[variant]} ${className}`}
    >
      <span>{text}</span>
      {withSmile && <Smile className="w-4 h-4 stroke-[2.5]" />}
    </div>
  );
};
