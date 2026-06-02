'use client';

import { useEffect, useState } from 'react';
import api from '@/lib/axios';

interface TableInfo {
  size: string;
  row_count: number;
}

interface DbHealth {
  status: string;
  vendor: string;
  tables: Record<string, TableInfo>;
}

export default function DashboardFormsPage({ isDark = false }: { isDark?: boolean }) {
  const [dbHealth, setDbHealth] = useState<DbHealth | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchDbHealth = async () => {
    setLoading(true);
    setError('');

    try {
      const res = await api.get('/dev/db-health');
      setDbHealth(res.data);
    } catch {
      setError('Gagal memuat database health.');
      setDbHealth(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDbHealth();
  }, []);

  const card = `rounded-[2rem] border p-6 shadow-xl ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`;
  const text = isDark ? 'text-slate-100' : 'text-slate-950';
  const subtext = isDark ? 'text-slate-400' : 'text-slate-500';
  const tableBg = isDark ? 'bg-slate-950 border-slate-800' : 'bg-white border-slate-200';

  return (
    <section className="space-y-6">
      <div className={`flex flex-col gap-3 sm:flex-row sm:items-center`}>
        <button
          onClick={fetchDbHealth}
          className={`rounded-full px-4 py-2 text-sm font-semibold transition ${isDark ? 'bg-slate-800 border border-slate-700 text-slate-100 hover:bg-slate-700' : 'bg-white border border-slate-300 text-slate-900 hover:bg-slate-100'}`}
        >
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-2xl bg-rose-100 border border-rose-300 text-rose-700 px-5 py-3 text-sm">
          {error}
        </div>
      )}

      {loading && (
        <div className={`rounded-[2rem] border p-10 text-center ${isDark ? 'border-slate-800 text-slate-400' : 'border-slate-200 text-slate-500'}`}>
          Memuat database health...
        </div>
      )}

      {!loading && dbHealth && (
        <div className="grid gap-6">
          <div className={card}>
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className={`text-sm uppercase tracking-[0.25em] ${subtext}`}>Status</p>
                <p className={`mt-2 text-2xl font-semibold ${text}`}>{dbHealth.status}</p>
              </div>
              <div className="text-right">
                <p className={`text-sm uppercase tracking-[0.25em] ${subtext}`}>Vendor</p>
                <p className={`mt-2 text-lg font-semibold ${text}`}>{dbHealth.vendor}</p>
              </div>
            </div>
          </div>

          <div className={`rounded-[2rem] border overflow-x-auto ${tableBg}`}>
            <table className="min-w-full text-sm">
              <thead className="border-b border-slate-800">
                <tr className="text-xs text-gray-400 uppercase tracking-wider">
                  <th className="text-left p-4">Table</th>
                  <th className="text-right p-4">Rows</th>
                  <th className="text-right p-4">Size</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {Object.entries(dbHealth.tables).map(([name, info]) => (
                  <tr key={name} className="hover:bg-slate-800/40">
                    <td className="p-4 font-mono text-blue-300">{name}</td>
                    <td className="p-4 text-right text-blue-400">{info.row_count.toLocaleString('id-ID')}</td>
                    <td className="p-4 text-right text-blue-400">{info.size}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}

