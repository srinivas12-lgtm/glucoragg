import React from 'react';
import { Clock } from 'lucide-react';

export const LogPage: React.FC = () => {
  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-4xl sm:text-5xl font-display tracking-tight text-gluco-black uppercase leading-none">
          LOG
        </h1>
      </div>

      <div className="bg-[#FAF8F2] rounded-3xl p-8 sm:p-12 border-2 border-gluco-black text-center space-y-4">
        <div className="w-14 h-14 mx-auto rounded-2xl bg-gluco-lime border-2 border-gluco-black flex items-center justify-center">
          <Clock className="w-7 h-7 text-gluco-black stroke-[2.2]" />
        </div>
        <h2 className="font-display text-3xl sm:text-4xl uppercase text-gluco-black leading-none">
          COMING SOON
        </h2>
        <p className="text-sm font-medium text-gluco-black/70 max-w-md mx-auto">
          Meal, activity, and personal note logging is coming soon. Use Glucose Monitor to enter and track your glucose readings.
        </p>
      </div>
    </div>
  );
};
