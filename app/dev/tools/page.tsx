'use client';

import { useState } from 'react';
import api from '@/lib/axios';

export default function DashboardToolsPage({ isDark = false }: { isDark?: boolean }) {
  const [feedback, setFeedback] = useState('');
  const [feedbackType, setFeedbackType] = useState<'ok' | 'err'>('ok');

  const showFeedback = (msg: string, type: 'ok' | 'err' = 'ok') => {
    setFeedback(msg);
    setFeedbackType(type);
    setTimeout(() => setFeedback(''), 5000);
  };

  const exportData = (model: string) => {
    const base = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000/api';
    window.open(`${base}/dev/export/${model}`, '_blank');
  };

  const seedData = async () => {
    try {
      const res = await api.post('/dev/seed');
      showFeedback(res.data, 'ok');
    } catch {
      showFeedback('Gagal seed data.', 'err');
    }
  };

  const truncate = async (model: string) => {
    if (!confirm(`Hapus SEMUA data "${model}"? Ini tidak bisa dibatalkan.`)) return;
    try {
      const res = await api.delete(`/dev/truncate/${model}`);
      showFeedback(res.data, 'ok');
    } catch {
      showFeedback('Gagal menghapus data.', 'err');
    }
  };

  const card = `rounded-2xl border p-6 shadow-xl ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`;
  const dangerCard = `rounded-2xl border p-6 ${isDark ? 'bg-slate-950 border-slate-800' : 'bg-white border-slate-200'}`;
  const text = isDark ? 'text-slate-100' : 'text-slate-950';
  const subtext = isDark ? 'text-slate-400' : 'text-slate-500';
  const actionButton = `rounded-xl border p-4 text-left transition group ${isDark ? 'border-slate-700 bg-slate-800 hover:border-indigo-600 hover:bg-slate-800/90' : 'border-slate-300 bg-slate-100 hover:border-indigo-600 hover:bg-indigo-50'}`;
  const primaryButton = `rounded-full px-5 py-2 text-sm font-semibold transition ${isDark ? 'bg-indigo-600 hover:bg-indigo-500 text-white' : 'bg-indigo-600 hover:bg-indigo-700 text-white'}`;
  const dangerButton = `rounded-xl border p-3 text-left transition ${isDark ? 'border-rose-900 bg-rose-900/10 hover:border-rose-700 hover:bg-rose-900/20 text-rose-200' : 'border-rose-300 bg-rose-50 hover:bg-rose-100 text-rose-700'}`;

  return (
    <section className="space-y-6">
      {feedback && (
        <div className={`rounded-2xl px-5 py-3 text-sm font-medium ${feedbackType === 'ok' ? (isDark ? 'bg-emerald-900/30 border border-emerald-700 text-emerald-200' : 'bg-emerald-100 border border-emerald-200 text-emerald-700') : (isDark ? 'bg-rose-900/30 border border-rose-700 text-rose-200' : 'bg-rose-100 border border-rose-300 text-rose-700')}`}>
          {feedback}
        </div>
      )}

      <div className="grid gap-6">
        <div className={card}>
          <p className={`text-sm font-semibold ${subtext} mb-4`}>Export Data</p>
          <div className="grid gap-3 sm:grid-cols-3">
            {['users', 'umat', 'lingkungan'].map((model) => (
              <button key={model} onClick={() => exportData(model)} className={actionButton}>
                <p className={`text-sm font-semibold ${isDark ? 'text-slate-200 group-hover:text-indigo-300' : 'text-slate-950 group-hover:text-indigo-600'}`}>📥 Export {model}</p>
                <p className={`text-xs ${subtext} mt-1`}>Download sebagai CSV</p>
              </button>
            ))}
          </div>
        </div>

        <div className={card}>
          <p className={`text-sm font-semibold ${subtext} mb-2`}>Seed Data</p>
          <p className={`text-xs ${subtext} mb-4`}>Buat data dummy untuk testing (lingkungan + umat).</p>
          <button onClick={seedData} className={primaryButton}>
            🌱 Run Seed
          </button>
        </div>

        <div className={dangerCard}>
          <p className={`text-sm font-semibold ${isDark ? 'text-rose-400' : 'text-rose-600'} mb-2`}>⚠️ Danger Zone</p>
          <p className={`text-xs ${subtext} mb-4`}>Hapus semua data dari model tertentu. Tidak bisa dibatalkan.</p>
          <div className="grid gap-3 sm:grid-cols-3">
            {['umat', 'lingkungan', 'kk', 'announcements', 'articles', 'forms'].map((model) => (
              <button key={model} onClick={() => truncate(model)} className={dangerButton}>
                <p className="text-xs font-semibold">🗑️ Truncate {model}</p>
              </button>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
