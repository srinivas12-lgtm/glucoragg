import React from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowRight } from 'lucide-react';
import { BlueBlobCharacter } from '../components/Characters/BlueBlobCharacter';

export const SplashPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen w-full bg-[#F5F2E8] text-gluco-black flex flex-col justify-between relative overflow-hidden">
      <div className="max-w-5xl w-full mx-auto flex-1 grid grid-cols-1 md:grid-cols-12 gap-8 px-6 py-8 md:py-14 items-center">
        {/* Left / Top Brand Column */}
        <motion.div
          initial={{ opacity: 0, y: -16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45 }}
          className="md:col-span-6 flex flex-col justify-between space-y-6 z-10"
        >
          <div className="space-y-3">
            <h1 className="text-[76px] sm:text-[96px] lg:text-[116px] font-display tracking-tight text-gluco-black leading-[0.88] uppercase">
              GLUCO<span className="text-2xl sm:text-3xl font-body font-extrabold align-top ml-1">®</span>
            </h1>

            <p className="font-display tracking-wide text-xl sm:text-2xl text-gluco-black leading-[1.08] uppercase max-w-[240px]">
              PREDICT TODAY.<br />
              LIVE BRIGHTER<br />
              TOMORROW.
            </p>
          </div>

          {/* Tilted Neon Lime Sticker */}
          <div className="flex justify-end md:justify-start pr-2 md:pr-0">
            <div className="inline-block bg-gluco-lime text-gluco-black border-2 border-gluco-black px-4 py-2.5 -rotate-6 font-display text-sm sm:text-base uppercase leading-[1.05] tracking-wide select-none">
              SMALL<br />
              CHOICES<br />
              BIG<br />
              DAYS
            </div>
          </div>

          {/* Desktop CTA (shown md+, mobile CTA sits at bottom over blob like reference) */}
          <div className="hidden md:flex items-center gap-4 pt-4">
            <button
              onClick={() => navigate('/onboarding')}
              className="bg-gluco-black text-white px-4 py-3 rounded-2xl border-2 border-gluco-black flex items-center gap-4 hover:bg-zinc-800 transition-colors group"
            >
              <div className="w-10 h-10 rounded-xl bg-white/15 flex items-center justify-center group-hover:bg-gluco-lime group-hover:text-gluco-black transition-colors">
                <ArrowRight className="w-5 h-5 stroke-[2.8]" />
              </div>
              <span className="font-display tracking-wider text-xl uppercase pr-2">
                A SMARTER YOU
              </span>
            </button>

            <button
              onClick={() => navigate('/dashboard')}
              className="px-4 py-3 rounded-2xl border-2 border-gluco-black bg-white hover:bg-[#FAF8F2] font-bold text-xs uppercase tracking-wider transition-colors"
            >
              Open Dashboard
            </button>
          </div>
        </motion.div>

        {/* Right / Bottom Blue Blob Mascot */}
        <motion.div
          initial={{ scale: 0.9, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={{ delay: 0.15, type: 'spring', stiffness: 120 }}
          className="md:col-span-6 flex items-end md:items-center justify-center relative z-0 -mb-6 md:mb-0"
        >
          <div className="w-72 h-72 sm:w-80 sm:h-80 lg:w-[400px] lg:h-[400px]">
            <BlueBlobCharacter className="w-full h-full" />
          </div>
        </motion.div>
      </div>

      {/* Mobile Bottom Action Bar (matches reference) */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.3 }}
        className="md:hidden px-6 pb-8 pt-2 z-10"
      >
        <button
          onClick={() => navigate('/onboarding')}
          className="w-full bg-[#FAF8F2] text-gluco-black p-2 rounded-2xl border-2 border-gluco-black flex items-center justify-between"
        >
          <div className="w-12 h-11 rounded-xl bg-gluco-black text-white flex items-center justify-center">
            <ArrowRight className="w-5 h-5 stroke-[2.8]" />
          </div>
          <span className="font-display tracking-wider text-lg uppercase pr-5 text-gluco-black">
            A SMARTER YOU
          </span>
        </button>
      </motion.div>
    </div>
  );
};
