'use client';

import { useEffect, useState } from 'react';
import api from '@/lib/axios';

interface TokenInfo {
  token_preview: string;
  user_id: string;
  username: string;
  email: string;
  is_developer: boolean;
}

export default function DashboardTokensPage({ isDark = false }: { isDark?: boolean }) {
  const [tokens, setTokens] = useState<TokenInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [feedback, setFeedback] = useState('');
  const [feedbackType, setFeedbackType] = useState<'ok' | 'err'>('ok');

  const fetchTokens = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.get('/dev/tokens');
      setTokens(res.data);
    } catch {
      setError('Gagal memuat tokens.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTokens();
  }, []);

  const showFeedback = (msg: string, type: 'ok' | 'err' = 'ok') => {
    setFeedback(msg);
    setFeedbackType(type);
    setTimeout(() => setFeedback(''), 5000);
  };

  const revokeUserTokens = async (userId: string) => {
    try {
      const res = await api.delete(`/dev/tokens/${userId}`);
      showFeedback(res.data);
      fetchTokens();
    } catch {
      showFeedback('Gagal revoke token.', 'err');
    }
  };

  const revokeAllTokens = async () => {
    if (!confirm('Revoke semua token kecuali milik kamu?')) return;

    try {
      const res = await api.delete('/dev/tokens');
      showFeedback(res.data);
      fetchTokens();
    } catch {
      showFeedback('Gagal revoke semua token.', 'err');
    }
  };

  const card = `rounded-[2rem] border p-6 shadow-xl ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`;
  const text = isDark ? 'text-slate-100' : 'text-slate-950';
  const subtext = isDark ? 'text-slate-400' : 'text-slate-500';
  const sectionCard = `rounded-[2rem] border p-6 shadow-sm ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`;

  return (
    <section className="space-y-6">
      {(feedback || error) && (
        <div className={`rounded-2xl border px-5 py-4 text-sm font-medium ${
          feedback ? (feedbackType === 'ok' ? 'bg-emerald-900/30 border-emerald-700 text-emerald-200' : 'bg-rose-900/30 border-rose-700 text-rose-200') : 'bg-rose-900/30 border-rose-700 text-rose-200'
        }`}>
          {feedback || error}
        </div>
      )}

      <div className={`flex flex-col gap-3 sm:flex-row sm:items-center ${ isDark ? '' : '' }`}>
        <button
          onClick={revokeAllTokens}
          className="inline-flex items-center justify-center rounded-full bg-rose-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-rose-700"
        >
          Revoke Semua
        </button>
        <button
          onClick={fetchTokens}
          className={`inline-flex items-center justify-center rounded-full border px-4 py-2 text-sm font-semibold transition ${isDark ? 'border-slate-700 bg-slate-800 text-slate-100 hover:bg-slate-700' : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-100'}`}
        >
          Refresh
        </button>
      </div>

      <div className={sectionCard}>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className={`text-sm uppercase tracking-[0.2em] ${isDark ? 'text-slate-500' : 'text-slate-400'}`}>Daftar token</p>
            <p className={`mt-1 text-sm ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
              Semua sesi aktif terdaftar di sini, dengan opsi revoke per user.
            </p>
          </div>
          <span className={`inline-flex rounded-full px-3 py-1 text-xs font-semibold ${isDark ? 'bg-slate-800 text-slate-300' : 'bg-slate-100 text-slate-700'}`}>
            {tokens.length} aktif
          </span>
        </div>

        <div className="mt-6 overflow-x-auto">
          {loading ? (
            <div className={`rounded-[2rem] border p-10 text-center ${isDark ? 'bg-slate-900 border-slate-800 text-slate-400' : 'border-slate-200 text-slate-500'}`}>
              Memuat token...
            </div>
          ) : tokens.length === 0 ? (
            <div className={`rounded-[2rem] border p-10 text-center ${isDark ? 'bg-slate-900 border-slate-800 text-slate-400' : 'border-slate-200 text-slate-500'}`}>
              Tidak ada sesi aktif.
            </div>
          ) : (
            <table className={`min-w-full text-sm shadow-sm ring-1 rounded-2xl overflow-hidden ${isDark ? 'text-slate-200 ring-slate-800 bg-slate-900 border border-slate-800' : 'text-slate-700 ring-slate-200 bg-white'} `}>
              <thead className={`text-xs uppercase tracking-wider ${isDark ? 'bg-slate-800 text-slate-400' : 'bg-slate-100 text-slate-500'}`}>
                <tr>
                  <th className="px-5 py-4 text-left">User</th>
                  <th className="px-5 py-4 text-left">Email</th>
                  <th className="px-5 py-4 text-left">Token Preview</th>
                  <th className="px-5 py-4 text-left">Role</th>
                  <th className="px-5 py-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody className={`divide-y ${isDark ? 'divide-slate-800 bg-slate-900' : 'divide-slate-200 bg-white'}`}>
                {tokens.map((token) => (
                  <tr key={token.token_preview} className={isDark ? 'hover:bg-slate-800/70' : 'hover:bg-slate-50'}>
                    <td className="px-5 py-4 font-medium">{token.username}</td>
                    <td className={`px-5 py-4 text-xs ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>{token.email}</td>
                    <td className={`px-5 py-4 text-xs break-words max-w-[18rem] ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
                      <code>{token.token_preview}</code>
                    </td>
                    <td className="px-5 py-4">
                      {token.is_developer ? (
                        <span className={`inline-flex rounded-full px-3 py-1 text-xs font-semibold ${isDark ? 'bg-indigo-900/40 text-indigo-200' : 'bg-indigo-100 text-indigo-700'}`}>
                          Developer
                        </span>
                      ) : (
                        <span className={`inline-flex rounded-full px-3 py-1 text-xs font-semibold ${isDark ? 'bg-slate-800 text-slate-300' : 'bg-slate-100 text-slate-700'}`}>
                          User
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-4 text-right">
                      <button
                        onClick={() => revokeUserTokens(token.user_id)}
                        className="rounded-full bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-rose-700"
                      >
                        Revoke
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </section>
  );
}
