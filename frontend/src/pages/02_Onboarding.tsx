import React from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowDownCircle, Activity, Zap, ArrowRight } from 'lucide-react';

import { useAuth } from '../store/AuthContext';

export const OnboardingPage: React.FC = () => {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();

  const features = [
    {
      title: 'Forecast',
      desc: 'See your next 60 minutes',
      badgeColor: 'bg-gluco-lime text-gluco-black',
      icon: ArrowDownCircle,
    },
    {
      title: 'Insights',
      desc: 'Find what affects you',
      badgeColor: 'bg-gluco-pink text-gluco-black',
      icon: Activity,
    },
    {
      title: 'Take Action',
      desc: 'Stay in your safe range',
      badgeColor: 'bg-gluco-blue text-white',
      icon: Zap,
    },
  ];

  return (
    <div className="min-h-screen w-full bg-[#F5F2E8] text-gluco-black flex flex-col">
      <div className="max-w-4xl w-full mx-auto flex-1 flex flex-col justify-between px-5 sm:px-8 py-6 sm:py-10">
        {/* Top Header Step & Skip */}
        <div className="flex items-center justify-between text-xs sm:text-sm font-bold text-gluco-black/75">
          <span className="font-mono">01 / 03</span>
          <button
            onClick={() => navigate(isAuthenticated ? '/dashboard' : '/login')}
            className="hover:text-gluco-black font-bold transition-colors"
          >
            Skip
          </button>
        </div>

        {/* Main Content: Single column on mobile, 2 columns on desktop */}
        <div className="my-auto py-6 grid grid-cols-1 md:grid-cols-12 gap-8 items-center">
          {/* Heading Block */}
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            className="md:col-span-5 space-y-3"
          >
            <h1 className="text-5xl sm:text-6xl font-display tracking-tight text-gluco-black leading-[0.95] uppercase">
              KNOW AHEAD,<br />
              <span className="text-gluco-blue">LIVE</span><br />
              FREER.
            </h1>
            <p className="text-sm font-medium text-gluco-black/75 leading-relaxed max-w-xs">
              Predict glucose trends, understand patterns, and make smarter decisions.
            </p>
          </motion.div>

          {/* Feature Cards */}
          <div className="md:col-span-7 space-y-3.5">
            {features.map((feat, index) => {
              const Icon = feat.icon;
              return (
                <motion.div
                  key={feat.title}
                  initial={{ opacity: 0, x: -12 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.1 * index }}
                  className="bg-[#FAF8F2] rounded-2xl p-4 border-2 border-gluco-black flex items-center gap-4"
                >
                  <div
                    className={`w-12 h-12 rounded-xl border-2 border-gluco-black flex items-center justify-center shrink-0 ${feat.badgeColor}`}
                  >
                    <Icon className="w-6 h-6 stroke-[2.2]" />
                  </div>
                  <div>
                    <h3 className="font-display tracking-wide text-xl text-gluco-black uppercase leading-tight">
                      {feat.title}
                    </h3>
                    <p className="text-xs sm:text-sm font-medium text-gluco-black/70">
                      {feat.desc}
                    </p>
                  </div>
                </motion.div>
              );
            })}
          </div>
        </div>

        {/* Next Button */}
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="md:max-w-sm md:ml-auto w-full"
        >
          <button
            onClick={() => navigate(isAuthenticated ? '/diabetes-type' : '/signup')}
            className="w-full bg-gluco-black text-white py-3.5 px-6 rounded-2xl border-2 border-gluco-black flex items-center justify-center gap-2 font-display text-lg tracking-wider uppercase hover:bg-zinc-800 transition-colors"
          >
            <span>Next</span>
            <ArrowRight className="w-5 h-5 stroke-[2.5]" />
          </button>
        </motion.div>
      </div>
    </div>
  );
};
