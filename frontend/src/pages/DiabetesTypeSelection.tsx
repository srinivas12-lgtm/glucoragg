import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Check } from 'lucide-react';
import { userApi } from '../api/services';

export type DiabetesTypeCode = 'type_1' | 'type_2' | 'other' | 'unknown';

interface DiabetesOption {
  value: DiabetesTypeCode;
  label: string;
  description: string;
  badgeColor: string;
}

const OPTIONS: DiabetesOption[] = [
  {
    value: 'type_1',
    label: 'Type 1 Diabetes',
    description: 'Autoimmune condition requiring daily insulin therapy and close CGM monitoring.',
    badgeColor: 'bg-gluco-lime text-gluco-black',
  },
  {
    value: 'type_2',
    label: 'Type 2 Diabetes',
    description: 'Metabolic insulin resistance managed with lifestyle, oral meds, or insulin.',
    badgeColor: 'bg-gluco-blue text-white',
  },
  {
    value: 'other',
    label: 'Other',
    description: 'Gestational diabetes, LADA, MODY, or another clinically diagnosed type.',
    badgeColor: 'bg-gluco-yellow text-gluco-black',
  },
  {
    value: 'unknown',
    label: 'Not sure',
    description: 'Still awaiting diagnosis or exploring glucose trends without a type assigned.',
    badgeColor: 'bg-gluco-blue-soft text-gluco-black',
  },
];

export const DiabetesTypeSelection: React.FC = () => {
  const navigate = useNavigate();
  const [selected, setSelected] = useState<DiabetesTypeCode | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleContinue = async () => {
    if (!selected) return;
    setIsSaving(true);
    setError(null);
    localStorage.setItem('gluco_diabetes_type', selected);
    try {
      await userApi.updateDiabetesType(selected);
      navigate('/dashboard');
    } catch (err: any) {
      const msg = err?.message || '';
      // If backend is unreachable / cold-starting, keep local selection and continue onboarding
      if (msg.toLowerCase().includes('failed to fetch') || msg.toLowerCase().includes('networkerror')) {
        navigate('/dashboard');
      } else {
        setError(msg || 'Unable to save selection. Please try again.');
      }
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="min-h-screen w-full bg-[#F5F2E8] text-gluco-black flex flex-col">
      <div className="max-w-4xl w-full mx-auto flex-1 flex flex-col justify-between px-5 sm:px-8 py-6 sm:py-10 space-y-6">
        {/* Top Step & Back */}
        <div className="flex items-center justify-between text-xs sm:text-sm font-bold text-gluco-black/75">
          <span className="font-mono">02 / 03</span>
          <button
            onClick={() => navigate('/onboarding')}
            className="hover:text-gluco-black font-bold transition-colors"
          >
            Back
          </button>
        </div>

        {/* Main Content */}
        <div className="my-auto space-y-6">
          <div className="space-y-2 max-w-2xl">
            <h1 className="text-4xl sm:text-5xl font-display tracking-tight text-gluco-black leading-[0.95] uppercase">
              Which type of diabetes have you been diagnosed with?
            </h1>
            <p className="text-sm font-medium text-gluco-black/70">
              Your selection determines which validated glucose forecasting models are routed for you. You can update this anytime in Profile.
            </p>
          </div>

          {error && (
            <div className="p-3 bg-gluco-pink-light border-2 border-gluco-black rounded-2xl text-xs font-bold text-gluco-black">
              {error}
            </div>
          )}

          {/* 4 Option Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
            {OPTIONS.map((opt) => {
              const isSelected = selected === opt.value;
              return (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => setSelected(opt.value)}
                  aria-pressed={isSelected}
                  className={`w-full text-left rounded-2xl p-4 sm:p-5 border-2 border-gluco-black transition-colors flex items-start justify-between gap-4 ${
                    isSelected
                      ? 'bg-gluco-lime'
                      : 'bg-[#FAF8F2] hover:bg-white'
                  }`}
                >
                  <div className="space-y-1.5">
                    <div className="inline-flex items-center gap-2">
                      <span
                        className={`px-2 py-0.5 rounded-md border border-gluco-black text-[10px] font-extrabold uppercase ${opt.badgeColor}`}
                      >
                        {opt.value.replace('_', ' ')}
                      </span>
                    </div>
                    <h2 className="font-display text-2xl text-gluco-black uppercase leading-tight">
                      {opt.label}
                    </h2>
                    <p className="text-xs sm:text-sm font-medium text-gluco-black/75 leading-snug">
                      {opt.description}
                    </p>
                  </div>

                  {/* Selection Indicator */}
                  <div
                    className={`w-7 h-7 rounded-full border-2 border-gluco-black flex items-center justify-center shrink-0 mt-1 ${
                      isSelected ? 'bg-gluco-black text-white' : 'bg-white'
                    }`}
                  >
                    {isSelected && <Check className="w-4 h-4 stroke-[3]" />}
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Continue Button */}
        <div className="md:max-w-sm md:ml-auto w-full">
          <button
            type="button"
            disabled={!selected || isSaving}
            onClick={handleContinue}
            className={`w-full py-3.5 px-6 rounded-2xl border-2 border-gluco-black flex items-center justify-center gap-2 font-display text-lg tracking-wider uppercase transition-colors ${
              selected && !isSaving
                ? 'bg-gluco-black text-white hover:bg-zinc-800'
                : 'bg-gluco-gray text-gluco-black/45 cursor-not-allowed'
            }`}
          >
            <span>{isSaving ? 'Saving...' : 'Continue'}</span>
            <ArrowRight className="w-5 h-5 stroke-[2.5]" />
          </button>
        </div>
      </div>
    </div>
  );
};
