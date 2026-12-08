import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Clock, ArrowRight } from 'lucide-react';

export const ConnectDevicePage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen w-full bg-[#F5F2E8] text-gluco-black flex items-center justify-center px-5 py-10">
      <div className="max-w-2xl w-full space-y-5">
        <div className="flex items-center justify-between gap-4">
          <h1 className="text-4xl sm:text-5xl font-display tracking-tight text-gluco-black uppercase leading-none">
            CONNECT YOUR CGM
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
            Direct Dexcom, FreeStyle Libre, and xDrip CGM pairing is coming soon. In the meantime, use Glucose Monitor to enter readings or import your PDF report.
          </p>
          <div className="pt-2 flex flex-wrap items-center justify-center gap-3">
            <button
              onClick={() => navigate('/monitor')}
              className="px-5 py-3 rounded-2xl bg-gluco-black text-white font-display text-lg uppercase tracking-wide flex items-center gap-2 hover:bg-gluco-blue transition-colors"
            >
              <span>Open Glucose Monitor</span>
              <ArrowRight className="w-4 h-4" />
            </button>
            <button
              onClick={() => navigate('/dashboard')}
              className="px-5 py-3 rounded-2xl bg-white border-2 border-gluco-black text-gluco-black font-display text-lg uppercase tracking-wide hover:bg-gluco-cream transition-colors"
            >
              Go to Dashboard
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
