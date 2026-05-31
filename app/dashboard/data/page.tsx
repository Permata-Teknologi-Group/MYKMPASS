'use client';

import { useEffect, useState, useRef } from 'react';
import api from '@/lib/axios';
import axios from 'axios';

// ─────────────────────────────────────────
// Types
// ─────────────────────────────────────────

interface KelompokUmur {
  balita: number; anak: number; remaja: number;
  dewasa_muda: number; dewasa: number; lansia: number;
}

interface StatPerLingkungan {
  lingkungan_id: string; lingkungan_nama: string;
  total_umat: number; total_pria: number; total_wanita: number;
  total_kk: number; total_baptis: number; total_komuni: number;
  total_penguatan: number; kelompok_umur: KelompokUmur;
}

interface StatGlobal {
  total_lingkungan: number; total_umat: number;
  total_pria: number; total_wanita: number; total_kk: number;
  total_baptis: number; total_komuni: number; total_penguatan: number;
  kelompok_umur: KelompokUmur; per_lingkungan: StatPerLingkungan[];
}

interface Lingkungan { id: string; nama: string; keterangan: string | null; created_at: string; updated_at: string; }
interface KK { id: string; nama: string; lingkungan_id: string; alamat: string | null; no_telepon: string | null; }
interface Umat {
  id: string; nama_lengkap: string; jenis_kelamin: string; tanggal_lahir: string;
  kelompok_umur: string; lingkungan_id: string; kepala_keluarga_id: string | null;
  no_telepon: string | null; sudah_baptis: boolean; tanggal_baptis: string | null;
  sudah_komuni: boolean; tanggal_komuni: string | null;
  sudah_penguatan: boolean; tanggal_penguatan: string | null;
  created_at: string; updated_at: string;
}

// ─────────────────────────────────────────
// Constants
// ─────────────────────────────────────────

const KELOMPOK_UMUR_LABEL: Record<string, string> = {
  balita: 'Balita (0–5)', anak: 'Anak (6–12)', remaja: 'Remaja (13–17)',
  dewasa_muda: 'Dewasa Muda (18–35)', dewasa: 'Dewasa (36–59)', lansia: 'Lansia (60+)',
};

const KELOMPOK_UMUR_COLOR: Record<string, { light: string; dark: string }> = {
  balita:      { light: 'bg-pink-100 text-pink-700',    dark: 'bg-pink-900/30 text-pink-300' },
  anak:        { light: 'bg-purple-100 text-purple-700', dark: 'bg-purple-900/30 text-purple-300' },
  remaja:      { light: 'bg-blue-100 text-blue-700',    dark: 'bg-blue-900/30 text-blue-300' },
  dewasa_muda: { light: 'bg-teal-100 text-teal-700',    dark: 'bg-teal-900/30 text-teal-300' },
  dewasa:      { light: 'bg-green-100 text-green-700',  dark: 'bg-green-900/30 text-green-300' },
  lansia:      { light: 'bg-amber-100 text-amber-700',  dark: 'bg-amber-900/30 text-amber-300' },
};

type Tab = 'statistik' | 'lingkungan' | 'kk' | 'umat';

const EMPTY_LINGKUNGAN = { nama: '', keterangan: '' };
const EMPTY_KK = { nama: '', lingkungan_id: '', alamat: '', no_telepon: '' };
const EMPTY_UMAT = {
  nama_lengkap: '', jenis_kelamin: 'pria', tanggal_lahir: '',
  lingkungan_id: '', kepala_keluarga_id: '', no_telepon: '',
  sudah_baptis: false, tanggal_baptis: '',
  sudah_komuni: false, tanggal_komuni: '',
  sudah_penguatan: false, tanggal_penguatan: '',
};

// ─────────────────────────────────────────
// Sub-components
// ─────────────────────────────────────────

function StatCard({ label, value, sub, isDark, highlight = false }: {
  label: string; value: number; sub?: string; isDark: boolean; highlight?: boolean;
}) {
  return (
    <div className={`rounded-3xl p-5 ${highlight ? 'bg-blue-600 text-white' : isDark ? 'bg-slate-800 text-slate-100' : 'bg-slate-50 text-slate-900'}`}>
      <p className={`text-xs uppercase tracking-wider ${highlight ? 'text-blue-200' : isDark ? 'text-slate-400' : 'text-slate-500'}`}>{label}</p>
      <p className="mt-2 text-3xl font-bold">{value.toLocaleString('id-ID')}</p>
      {sub && <p className={`mt-1 text-xs ${highlight ? 'text-blue-200' : isDark ? 'text-slate-400' : 'text-slate-500'}`}>{sub}</p>}
    </div>
  );
}

// ─────────────────────────────────────────
// Main Component
// ─────────────────────────────────────────

export default function DashboardDataPage({ isDark = false }: { isDark?: boolean }) {
  const [tab, setTab] = useState<Tab>('statistik');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // ── Data ──
  const [stat, setStat] = useState<StatGlobal | null>(null);
  const [lingkunganList, setLingkunganList] = useState<Lingkungan[]>([]);
  const [kkList, setKkList] = useState<KK[]>([]);
  const [umatList, setUmatList] = useState<Umat[]>([]);
  const [loadingStat, setLoadingStat] = useState(false);
  const [loadingLingkungan, setLoadingLingkungan] = useState(false);
  const [loadingKK, setLoadingKK] = useState(false);
  const [loadingUmat, setLoadingUmat] = useState(false);

  // ── Modal state ──
  const [modalLingkungan, setModalLingkungan] = useState(false);
  const [editLingkungan, setEditLingkungan] = useState<Lingkungan | null>(null);
  const [formLingkungan, setFormLingkungan] = useState(EMPTY_LINGKUNGAN);
  const [savingLingkungan, setSavingLingkungan] = useState(false);
  const [deleteLingkunganId, setDeleteLingkunganId] = useState<string | null>(null);

  const [modalKK, setModalKK] = useState(false);
  const [editKK, setEditKK] = useState<KK | null>(null);
  const [formKK, setFormKK] = useState(EMPTY_KK);
  const [savingKK, setSavingKK] = useState(false);
  const [deleteKKId, setDeleteKKId] = useState<string | null>(null);

  const [modalUmat, setModalUmat] = useState(false);
  const [editUmat, setEditUmat] = useState<Umat | null>(null);
  const [formUmat, setFormUmat] = useState(EMPTY_UMAT);
  const [savingUmat, setSavingUmat] = useState(false);
  const [deleteUmatId, setDeleteUmatId] = useState<string | null>(null);

  // ── Filter umat ──
  const [filterLingkungan, setFilterLingkungan] = useState('');
  const [filterJK, setFilterJK] = useState('');
  const [filterKelompok, setFilterKelompok] = useState('');
  const [searchUmat, setSearchUmat] = useState('');

  // ── Feedback ──
  const showFeedback = (msg: string, isError = false) => {
    if (isError) setError(msg); else setSuccess(msg);
    setTimeout(() => { setError(''); setSuccess(''); }, 4000);
  };

  // ─────────────────────────────────────────
  // Fetch
  // ─────────────────────────────────────────

  const fetchStat = async () => {
    setLoadingStat(true);
    try { const r = await api.get('/statistik'); setStat(r.data); }
    catch { showFeedback('Gagal memuat statistik.', true); }
    finally { setLoadingStat(false); }
  };

  const fetchLingkungan = async () => {
    setLoadingLingkungan(true);
    try { const r = await api.get('/lingkungan'); setLingkunganList(r.data); }
    catch { showFeedback('Gagal memuat lingkungan.', true); }
    finally { setLoadingLingkungan(false); }
  };

  const fetchKK = async (lingkunganId = '') => {
    setLoadingKK(true);
    try {
      const r = await api.get('/kk', { params: lingkunganId ? { lingkungan_id: lingkunganId } : {} });
      setKkList(r.data);
    } catch { showFeedback('Gagal memuat KK.', true); }
    finally { setLoadingKK(false); }
  };

  const fetchUmat = async () => {
    setLoadingUmat(true);
    try {
      const params: Record<string, string> = {};
      if (filterLingkungan) params.lingkungan_id = filterLingkungan;
      if (filterJK) params.jenis_kelamin = filterJK;
      if (filterKelompok) params.kelompok_umur = filterKelompok;
      const r = await api.get('/umat', { params });
      setUmatList(r.data);
    } catch { showFeedback('Gagal memuat data umat.', true); }
    finally { setLoadingUmat(false); }
  };

  useEffect(() => { fetchStat(); fetchLingkungan(); }, []);
  useEffect(() => { if (tab === 'kk') fetchKK(); }, [tab]);
  useEffect(() => { if (tab === 'umat') fetchUmat(); }, [tab, filterLingkungan, filterJK, filterKelompok]);

  // ─────────────────────────────────────────
  // Lingkungan CRUD
  // ─────────────────────────────────────────

  const openCreateLingkungan = () => { setEditLingkungan(null); setFormLingkungan(EMPTY_LINGKUNGAN); setModalLingkungan(true); };
  const openEditLingkungan = (l: Lingkungan) => { setEditLingkungan(l); setFormLingkungan({ nama: l.nama, keterangan: l.keterangan ?? '' }); setModalLingkungan(true); };

  const saveLingkungan = async () => {
    if (!formLingkungan.nama) return;
    setSavingLingkungan(true);
    try {
      if (editLingkungan) { await api.put(`/lingkungan/${editLingkungan.id}`, formLingkungan); }
      else { await api.post('/lingkungan', formLingkungan); }
      setModalLingkungan(false);
      fetchLingkungan();
      fetchStat();
      showFeedback(editLingkungan ? 'Lingkungan diperbarui.' : 'Lingkungan ditambahkan.');
    } catch (err) {
      if (axios.isAxiosError(err)) showFeedback(err.response?.data?.detail ?? 'Gagal menyimpan.', true);
    } finally { setSavingLingkungan(false); }
  };

  const deleteLingkungan = async (id: string) => {
    try { await api.delete(`/lingkungan/${id}`); setDeleteLingkunganId(null); fetchLingkungan(); fetchStat(); showFeedback('Lingkungan dihapus.'); }
    catch { showFeedback('Gagal menghapus lingkungan.', true); }
  };

  // ─────────────────────────────────────────
  // KK CRUD
  // ─────────────────────────────────────────

  const openCreateKK = () => { setEditKK(null); setFormKK(EMPTY_KK); setModalKK(true); };
  const openEditKK = (k: KK) => { setEditKK(k); setFormKK({ nama: k.nama, lingkungan_id: k.lingkungan_id, alamat: k.alamat ?? '', no_telepon: k.no_telepon ?? '' }); setModalKK(true); };

  const saveKK = async () => {
    if (!formKK.nama || !formKK.lingkungan_id) return;
    setSavingKK(true);
    try {
      const payload = { ...formKK, alamat: formKK.alamat || null, no_telepon: formKK.no_telepon || null };
      if (editKK) { await api.put(`/kk/${editKK.id}`, payload); }
      else { await api.post('/kk', payload); }
      setModalKK(false); fetchKK(); fetchStat();
      showFeedback(editKK ? 'KK diperbarui.' : 'KK ditambahkan.');
    } catch (err) {
      if (axios.isAxiosError(err)) showFeedback(err.response?.data?.detail ?? 'Gagal menyimpan.', true);
    } finally { setSavingKK(false); }
  };

  const deleteKK = async (id: string) => {
    try { await api.delete(`/kk/${id}`); setDeleteKKId(null); fetchKK(); fetchStat(); showFeedback('KK dihapus.'); }
    catch { showFeedback('Gagal menghapus KK.', true); }
  };

  // ─────────────────────────────────────────
  // Umat CRUD
  // ─────────────────────────────────────────

  const openCreateUmat = () => { setEditUmat(null); setFormUmat(EMPTY_UMAT); setModalUmat(true); };
  const openEditUmat = (u: Umat) => {
    setEditUmat(u);
    setFormUmat({
      nama_lengkap: u.nama_lengkap, jenis_kelamin: u.jenis_kelamin,
      tanggal_lahir: u.tanggal_lahir, lingkungan_id: u.lingkungan_id,
      kepala_keluarga_id: u.kepala_keluarga_id ?? '', no_telepon: u.no_telepon ?? '',
      sudah_baptis: u.sudah_baptis, tanggal_baptis: u.tanggal_baptis ?? '',
      sudah_komuni: u.sudah_komuni, tanggal_komuni: u.tanggal_komuni ?? '',
      sudah_penguatan: u.sudah_penguatan, tanggal_penguatan: u.tanggal_penguatan ?? '',
    });
    setModalUmat(true);
  };

  const saveUmat = async () => {
    if (!formUmat.nama_lengkap || !formUmat.tanggal_lahir || !formUmat.lingkungan_id) return;
    setSavingUmat(true);
    try {
      const payload = {
        ...formUmat,
        kepala_keluarga_id: formUmat.kepala_keluarga_id || null,
        no_telepon: formUmat.no_telepon || null,
        tanggal_baptis: formUmat.tanggal_baptis || null,
        tanggal_komuni: formUmat.tanggal_komuni || null,
        tanggal_penguatan: formUmat.tanggal_penguatan || null,
      };
      if (editUmat) { await api.put(`/umat/${editUmat.id}`, payload); }
      else { await api.post('/umat', payload); }
      setModalUmat(false); fetchUmat(); fetchStat();
      showFeedback(editUmat ? 'Data umat diperbarui.' : 'Umat ditambahkan.');
    } catch (err) {
      if (axios.isAxiosError(err)) showFeedback(err.response?.data?.detail ?? 'Gagal menyimpan.', true);
    } finally { setSavingUmat(false); }
  };

  const deleteUmat = async (id: string) => {
    try { await api.delete(`/umat/${id}`); setDeleteUmatId(null); fetchUmat(); fetchStat(); showFeedback('Data umat dihapus.'); }
    catch { showFeedback('Gagal menghapus data umat.', true); }
  };

  // ─────────────────────────────────────────
  // Styles
  // ─────────────────────────────────────────

  const text = isDark ? 'text-slate-100' : 'text-slate-950';
  const subtext = isDark ? 'text-slate-400' : 'text-slate-500';
  const card = `rounded-[2rem] border p-6 shadow-xl ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`;
  const innerCard = `rounded-3xl p-4 ${isDark ? 'bg-slate-800' : 'bg-slate-50'}`;
  const inputCls = `w-full px-4 py-2 rounded-xl border outline-none transition focus:ring-2 focus:ring-blue-500 ${isDark ? 'bg-slate-800 border-slate-700 text-slate-100 placeholder-slate-500' : 'bg-white border-slate-300 text-slate-900 placeholder-slate-400'}`;
  const modalBg = `rounded-[2rem] border shadow-2xl ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`;
  const btnSecondary = `rounded-full px-4 py-2 text-sm font-semibold transition ${isDark ? 'bg-slate-800 text-slate-200 hover:bg-slate-700' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'}`;

  const tabs: { key: Tab; label: string }[] = [
    { key: 'statistik', label: '📊 Statistik' },
    { key: 'lingkungan', label: '🏘️ Lingkungan' },
    { key: 'kk', label: '🏠 Kepala Keluarga' },
    { key: 'umat', label: '👥 Umat' },
  ];

  const filteredUmat = umatList.filter(u =>
    u.nama_lengkap.toLowerCase().includes(searchUmat.toLowerCase())
  );

  const kkForSelectedLingkungan = formUmat.lingkungan_id
    ? kkList.filter(k => k.lingkungan_id === formUmat.lingkungan_id)
    : kkList;

  // Tambah state ini di dalam komponen
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<{
    created: number; skipped: number; errors: string[]; total_errors: number;
  } | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Tambah fungsi ini
  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setUploadResult(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await api.post('/umat/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setUploadResult(res.data);
      fetchUmat();
      fetchStat();
    } catch (err) {
      if (axios.isAxiosError(err)) {
        showFeedback(err.response?.data?.detail ?? 'Upload gagal.', true);
      }
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const downloadTemplate = () => {
    const baseUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, '') ?? 'http://localhost:8000/api';
    window.open(`${baseUrl}/umat/template`, '_blank');
  };

  return (
    <section className="space-y-6">

      {/* Header */}
      <div className={card}>
        <p className={`text-sm uppercase tracking-[0.25em] ${subtext}`}>Data insights</p>
        <h2 className={`mt-3 text-xl font-semibold ${text}`}>Data Umat</h2>
      </div>

      {/* Feedback */}
      {error && <div className="rounded-2xl bg-rose-100 border border-rose-300 text-rose-700 px-5 py-3 text-sm">{error}</div>}
      {success && <div className="rounded-2xl bg-green-100 border border-green-300 text-green-700 px-5 py-3 text-sm">{success}</div>}

      {/* Tabs */}
      <div className={`flex gap-2 flex-wrap rounded-[2rem] border p-2 ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`}>
        {tabs.map((t) => (
          <button key={t.key} onClick={() => setTab(t.key)}
            className={`rounded-full px-5 py-2 text-sm font-semibold transition ${tab === t.key ? 'bg-blue-600 text-white shadow' : isDark ? 'text-slate-300 hover:bg-slate-800' : 'text-slate-600 hover:bg-slate-100'}`}>
            {t.label}
          </button>
        ))}
      </div>

      {/* ══════════════ STATISTIK ══════════════ */}
      {tab === 'statistik' && (
        <div className="space-y-6">
          {loadingStat ? (
            <div className={`${card} text-center ${subtext}`}>Memuat statistik...</div>
          ) : stat ? (
            <>
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <StatCard label="Total Umat" value={stat.total_umat} isDark={isDark} highlight />
                <StatCard label="Total KK" value={stat.total_kk} isDark={isDark} />
                <StatCard label="Lingkungan" value={stat.total_lingkungan} isDark={isDark} />
                <StatCard label="Total Pria" value={stat.total_pria} sub={`${stat.total_umat > 0 ? Math.round((stat.total_pria / stat.total_umat) * 100) : 0}% dari total`} isDark={isDark} />
              </div>

              {/* Gender */}
              <div className={card}>
                <p className={`text-sm font-semibold mb-4 ${text}`}>Distribusi Jenis Kelamin</p>
                <div className="h-5 rounded-full overflow-hidden flex mb-3">
                  <div className="bg-blue-500 h-full transition-all" style={{ width: `${stat.total_umat > 0 ? (stat.total_pria / stat.total_umat) * 100 : 0}%` }} />
                  <div className="bg-pink-500 h-full transition-all flex-1" />
                </div>
                <div className="flex gap-6 text-sm">
                  <div className="flex items-center gap-2"><span className="h-3 w-3 rounded-full bg-blue-500" /><span className={subtext}>Pria</span><span className={`font-semibold ${text}`}>{stat.total_pria.toLocaleString('id-ID')}</span></div>
                  <div className="flex items-center gap-2"><span className="h-3 w-3 rounded-full bg-pink-500" /><span className={subtext}>Wanita</span><span className={`font-semibold ${text}`}>{stat.total_wanita.toLocaleString('id-ID')}</span></div>
                </div>
              </div>

              {/* Sakramen */}
              <div className={card}>
                <p className={`text-sm font-semibold mb-4 ${text}`}>Sakramen</p>
                <div className="grid gap-4 sm:grid-cols-3">
                  {[
                    { label: 'Baptis', value: stat.total_baptis, color: 'bg-indigo-500' },
                    { label: 'Komuni', value: stat.total_komuni, color: 'bg-teal-500' },
                    { label: 'Penguatan', value: stat.total_penguatan, color: 'bg-amber-500' },
                  ].map((s) => {
                    const pct = stat.total_umat > 0 ? Math.round((s.value / stat.total_umat) * 100) : 0;
                    return (
                      <div key={s.label} className={innerCard}>
                        <p className={`text-xs uppercase tracking-wider ${subtext}`}>{s.label}</p>
                        <p className={`mt-2 text-2xl font-bold ${text}`}>{s.value.toLocaleString('id-ID')}</p>
                        <div className={`mt-3 h-1.5 rounded-full ${isDark ? 'bg-slate-700' : 'bg-slate-200'}`}>
                          <div className={`h-1.5 rounded-full ${s.color}`} style={{ width: `${pct}%` }} />
                        </div>
                        <p className={`mt-1 text-xs ${subtext}`}>{pct}% dari total umat</p>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Kelompok umur */}
              <div className={card}>
                <p className={`text-sm font-semibold mb-4 ${text}`}>Kelompok Umur</p>
                <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
                  {Object.entries(stat.kelompok_umur).map(([key, val]) => (
                    <div key={key} className={`rounded-2xl p-3 flex items-center justify-between ${isDark ? KELOMPOK_UMUR_COLOR[key].dark : KELOMPOK_UMUR_COLOR[key].light}`}>
                      <span className="text-xs font-medium">{KELOMPOK_UMUR_LABEL[key]}</span>
                      <span className="text-sm font-bold">{val.toLocaleString('id-ID')}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Per lingkungan tabel */}
              <div className={card}>
                <p className={`text-sm font-semibold mb-4 ${text}`}>Ringkasan per Lingkungan</p>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className={`text-xs uppercase tracking-wider border-b ${isDark ? 'border-slate-800 text-slate-400' : 'border-slate-200 text-slate-500'}`}>
                        <th className="text-left pb-3 pr-4">Lingkungan</th>
                        <th className="text-right pb-3 pr-4">Umat</th>
                        <th className="text-right pb-3 pr-4">KK</th>
                        <th className="text-right pb-3 pr-4">Pria</th>
                        <th className="text-right pb-3 pr-4">Wanita</th>
                        <th className="text-right pb-3 pr-4">Baptis</th>
                        <th className="text-right pb-3 pr-4">Komuni</th>
                        <th className="text-right pb-3">Penguatan</th>
                      </tr>
                    </thead>
                    <tbody className={`divide-y ${isDark ? 'divide-slate-800' : 'divide-slate-100'}`}>
                      {stat.per_lingkungan.map((l) => (
                        <tr key={l.lingkungan_id}>
                          <td className={`py-3 pr-4 font-medium ${text}`}>{l.lingkungan_nama}</td>
                          <td className={`py-3 pr-4 text-right font-semibold ${text}`}>{l.total_umat.toLocaleString('id-ID')}</td>
                          <td className={`py-3 pr-4 text-right ${subtext}`}>{l.total_kk}</td>
                          <td className={`py-3 pr-4 text-right ${subtext}`}>{l.total_pria}</td>
                          <td className={`py-3 pr-4 text-right ${subtext}`}>{l.total_wanita}</td>
                          <td className="py-3 pr-4 text-right"><span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${isDark ? 'bg-indigo-900/30 text-indigo-300' : 'bg-indigo-100 text-indigo-700'}`}>{l.total_baptis}</span></td>
                          <td className="py-3 pr-4 text-right"><span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${isDark ? 'bg-teal-900/30 text-teal-300' : 'bg-teal-100 text-teal-700'}`}>{l.total_komuni}</span></td>
                          <td className="py-3 text-right"><span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${isDark ? 'bg-amber-900/30 text-amber-300' : 'bg-amber-100 text-amber-700'}`}>{l.total_penguatan}</span></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          ) : null}
        </div>
      )}

      {/* ══════════════ LINGKUNGAN ══════════════ */}
      {tab === 'lingkungan' && (
        <div className="space-y-4">
          <div className="flex justify-end">
            <button onClick={openCreateLingkungan} className="rounded-full bg-blue-600 hover:bg-blue-700 text-white px-5 py-2.5 text-sm font-semibold transition">
              + Tambah Lingkungan
            </button>
          </div>
          {loadingLingkungan ? (
            <div className={`${card} text-center ${subtext}`}>Memuat...</div>
          ) : lingkunganList.length === 0 ? (
            <div className={`${card} text-center ${subtext}`}>Belum ada lingkungan.</div>
          ) : (
            lingkunganList.map((l) => (
              <div key={l.id} className={`rounded-[2rem] border p-5 shadow-sm ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`}>
                <div className="flex items-center justify-between gap-4">
                  <div>
                    <p className={`font-semibold ${text}`}>{l.nama}</p>
                    {l.keterangan && <p className={`text-sm mt-1 ${subtext}`}>{l.keterangan}</p>}
                  </div>
                  <div className="flex gap-2">
                    <button onClick={() => openEditLingkungan(l)} className={btnSecondary}>Edit</button>
                    <button onClick={() => setDeleteLingkunganId(l.id)} className="rounded-full px-4 py-2 text-sm font-semibold bg-rose-100 text-rose-700 hover:bg-rose-200 transition">Hapus</button>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* ══════════════ KK ══════════════ */}
      {tab === 'kk' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between gap-4 flex-wrap">
            <select className={`${inputCls} max-w-xs`} value={filterLingkungan} onChange={(e) => { setFilterLingkungan(e.target.value); fetchKK(e.target.value); }}>
              <option value="">Semua Lingkungan</option>
              {lingkunganList.map((l) => <option key={l.id} value={l.id}>{l.nama}</option>)}
            </select>
            <button onClick={openCreateKK} className="rounded-full bg-blue-600 hover:bg-blue-700 text-white px-5 py-2.5 text-sm font-semibold transition">
              + Tambah KK
            </button>
          </div>
          {loadingKK ? (
            <div className={`${card} text-center ${subtext}`}>Memuat...</div>
          ) : kkList.length === 0 ? (
            <div className={`${card} text-center ${subtext}`}>Belum ada data KK.</div>
          ) : (
            <div className="grid gap-3 md:grid-cols-2">
              {kkList.map((k) => {
                const namaLingkungan = lingkunganList.find(l => l.id === k.lingkungan_id)?.nama ?? '—';
                return (
                  <div key={k.id} className={`rounded-[2rem] border p-5 shadow-sm ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`}>
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className={`font-semibold ${text}`}>{k.nama}</p>
                        <p className={`text-xs mt-1 ${subtext}`}>{namaLingkungan}</p>
                        {k.alamat && <p className={`text-xs mt-0.5 ${subtext}`}>{k.alamat}</p>}
                        {k.no_telepon && <p className={`text-xs mt-0.5 ${subtext}`}>{k.no_telepon}</p>}
                      </div>
                      <div className="flex gap-2 flex-shrink-0">
                        <button onClick={() => openEditKK(k)} className={btnSecondary}>Edit</button>
                        <button onClick={() => setDeleteKKId(k.id)} className="rounded-full px-3 py-1.5 text-xs font-semibold bg-rose-100 text-rose-700 hover:bg-rose-200 transition">Hapus</button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* ══════════════ UMAT ══════════════ */}
      {tab === 'umat' && (
        <div className="space-y-4">
          {/* Filter bar */}
          <div className="flex flex-wrap gap-3 items-center">
            <input className={`${inputCls} max-w-xs`} placeholder="Cari nama..." value={searchUmat} onChange={(e) => setSearchUmat(e.target.value)} />
            <select className={`${inputCls} max-w-[160px]`} value={filterLingkungan} onChange={(e) => setFilterLingkungan(e.target.value)}>
              <option value="">Semua Lingkungan</option>
              {lingkunganList.map((l) => <option key={l.id} value={l.id}>{l.nama}</option>)}
            </select>
            <select className={`${inputCls} max-w-[140px]`} value={filterJK} onChange={(e) => setFilterJK(e.target.value)}>
              <option value="">Semua JK</option>
              <option value="pria">Pria</option>
              <option value="wanita">Wanita</option>
            </select>
            <select className={`${inputCls} max-w-[160px]`} value={filterKelompok} onChange={(e) => setFilterKelompok(e.target.value)}>
              <option value="">Semua Umur</option>
              {Object.entries(KELOMPOK_UMUR_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
            <button onClick={openCreateUmat} className="rounded-full bg-blue-600 hover:bg-blue-700 text-white px-5 py-2.5 text-sm font-semibold transition ml-auto">
              + Tambah Umat
            </button>
          </div>

          {/* Upload bar */}
          <div className={`rounded-[2rem] border p-5 ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`}>
            <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
              <div>
                <p className={`text-sm font-semibold ${text}`}>Upload Data Umat</p>
                <p className={`text-xs mt-0.5 ${subtext}`}>Format: .csv atau .xlsx · Maks 5MB</p>
              </div>
              <div className="flex gap-2">
                <button
                  onClick={downloadTemplate}
                  className={`rounded-full px-4 py-2 text-xs font-semibold transition ${isDark ? 'bg-slate-800 text-slate-200 hover:bg-slate-700' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'}`}
                >
                  📥 Download Template
                </button>
                <button
                  onClick={() => fileInputRef.current?.click()}
                  disabled={uploading}
                  className="rounded-full bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white px-4 py-2 text-xs font-semibold transition"
                >
                  {uploading ? 'Mengupload...' : '📤 Upload File'}
                </button>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".csv,.xlsx,.xls"
                  className="hidden"
                  onChange={handleUpload}
                />
              </div>
            </div>

            {/* Format info */}
            <div className={`rounded-2xl p-3 text-xs ${isDark ? 'bg-slate-800 text-slate-400' : 'bg-slate-50 text-slate-500'}`}>
              <p className="font-semibold mb-1">Kolom yang diperlukan:</p>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-x-4 gap-y-0.5">
                {[
                  { col: 'nama_lengkap', req: true },
                  { col: 'jenis_kelamin', req: true, note: 'pria/wanita' },
                  { col: 'tanggal_lahir', req: true, note: 'YYYY-MM-DD' },
                  { col: 'lingkungan', req: true },
                  { col: 'kepala_keluarga', req: false },
                  { col: 'no_telepon', req: false },
                  { col: 'sudah_baptis', req: false, note: 'ya/tidak' },
                  { col: 'tanggal_baptis', req: false },
                  { col: 'sudah_komuni', req: false, note: 'ya/tidak' },
                  { col: 'tanggal_komuni', req: false },
                  { col: 'sudah_penguatan', req: false, note: 'ya/tidak' },
                  { col: 'tanggal_penguatan', req: false },
                ].map((c) => (
                  <div key={c.col} className="flex items-center gap-1">
                    <span className={c.req ? 'text-rose-400' : isDark ? 'text-slate-500' : 'text-slate-400'}>
                      {c.req ? '●' : '○'}
                    </span>
                    <code className={isDark ? 'text-slate-300' : 'text-slate-600'}>{c.col}</code>
                    {c.note && <span className="opacity-60">({c.note})</span>}
                  </div>
                ))}
              </div>
              <p className="mt-2 opacity-60">● wajib &nbsp; ○ opsional</p>
            </div>

            {/* Upload result */}
            {uploadResult && (
              <div className="mt-3 space-y-2">
                <div className="flex gap-3 text-sm">
                  <span className="text-green-600 font-semibold">✓ {uploadResult.created} berhasil diimpor</span>
                  {uploadResult.skipped > 0 && (
                    <span className="text-amber-600 font-semibold">⚠ {uploadResult.skipped} dilewati</span>
                  )}
                </div>
                {uploadResult.errors.length > 0 && (
                  <div className={`rounded-2xl p-3 text-xs space-y-1 ${isDark ? 'bg-rose-900/20 border border-rose-800 text-rose-300' : 'bg-rose-50 border border-rose-200 text-rose-700'}`}>
                    <p className="font-semibold">Error ({uploadResult.total_errors} total):</p>
                    {uploadResult.errors.map((e, i) => <p key={i}>• {e}</p>)}
                    {uploadResult.total_errors > 20 && (
                      <p className="opacity-70">...dan {uploadResult.total_errors - 20} error lainnya.</p>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>

          <p className={`text-sm ${subtext}`}>{filteredUmat.length} data ditemukan</p>

          {loadingUmat ? (
            <div className={`${card} text-center ${subtext}`}>Memuat...</div>
          ) : filteredUmat.length === 0 ? (
            <div className={`${card} text-center ${subtext}`}>Tidak ada data umat.</div>
          ) : (
            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
              {filteredUmat.map((u) => {
                const namaLingkungan = lingkunganList.find(l => l.id === u.lingkungan_id)?.nama ?? '—';
                return (
                  <div key={u.id} className={`rounded-[2rem] border p-5 shadow-sm ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`}>
                    <div className="flex items-start justify-between gap-2 mb-3">
                      <div>
                        <p className={`font-semibold ${text}`}>{u.nama_lengkap}</p>
                        <p className={`text-xs mt-0.5 ${subtext}`}>{namaLingkungan}</p>
                      </div>
                      <div className="flex gap-1.5 flex-shrink-0">
                        <button onClick={() => openEditUmat(u)} className={`rounded-full px-3 py-1 text-xs font-semibold transition ${isDark ? 'bg-slate-800 text-slate-200 hover:bg-slate-700' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'}`}>Edit</button>
                        <button onClick={() => setDeleteUmatId(u.id)} className="rounded-full px-3 py-1 text-xs font-semibold bg-rose-100 text-rose-700 hover:bg-rose-200 transition">Hapus</button>
                      </div>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${u.jenis_kelamin === 'pria' ? (isDark ? 'bg-blue-900/30 text-blue-300' : 'bg-blue-100 text-blue-700') : (isDark ? 'bg-pink-900/30 text-pink-300' : 'bg-pink-100 text-pink-700')}`}>
                        {u.jenis_kelamin === 'pria' ? '♂' : '♀'} {u.jenis_kelamin}
                      </span>
                      <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${isDark ? KELOMPOK_UMUR_COLOR[u.kelompok_umur]?.dark : KELOMPOK_UMUR_COLOR[u.kelompok_umur]?.light}`}>
                        {KELOMPOK_UMUR_LABEL[u.kelompok_umur]}
                      </span>
                      {u.sudah_baptis && <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${isDark ? 'bg-indigo-900/30 text-indigo-300' : 'bg-indigo-100 text-indigo-700'}`}>Baptis</span>}
                      {u.sudah_komuni && <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${isDark ? 'bg-teal-900/30 text-teal-300' : 'bg-teal-100 text-teal-700'}`}>Komuni</span>}
                      {u.sudah_penguatan && <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${isDark ? 'bg-amber-900/30 text-amber-300' : 'bg-amber-100 text-amber-700'}`}>Penguatan</span>}
                    </div>
                    <p className={`text-xs mt-2 ${subtext}`}>{new Date(u.tanggal_lahir).toLocaleDateString('id-ID', { day: 'numeric', month: 'long', year: 'numeric' })}</p>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* ══════════════ MODAL LINGKUNGAN ══════════════ */}
      {modalLingkungan && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4">
          <div className={`w-full max-w-md ${modalBg} p-8`}>
            <h2 className={`text-xl font-semibold mb-6 ${text}`}>{editLingkungan ? 'Edit Lingkungan' : 'Tambah Lingkungan'}</h2>
            <div className="space-y-4">
              <div><label className={`block text-sm font-medium mb-1 ${subtext}`}>Nama Lingkungan</label>
                <input className={inputCls} placeholder="Nama lingkungan" value={formLingkungan.nama} onChange={(e) => setFormLingkungan({ ...formLingkungan, nama: e.target.value })} /></div>
              <div><label className={`block text-sm font-medium mb-1 ${subtext}`}>Keterangan</label>
                <textarea className={`${inputCls} resize-none`} rows={3} placeholder="Keterangan (opsional)" value={formLingkungan.keterangan} onChange={(e) => setFormLingkungan({ ...formLingkungan, keterangan: e.target.value })} /></div>
            </div>
            <div className="mt-6 flex justify-end gap-3">
              <button onClick={() => setModalLingkungan(false)} className={btnSecondary}>Batal</button>
              <button onClick={saveLingkungan} disabled={savingLingkungan || !formLingkungan.nama} className="rounded-full bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white px-5 py-2 text-sm font-semibold transition">
                {savingLingkungan ? 'Menyimpan...' : 'Simpan'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ══════════════ MODAL KK ══════════════ */}
      {modalKK && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4">
          <div className={`w-full max-w-md ${modalBg} p-8`}>
            <h2 className={`text-xl font-semibold mb-6 ${text}`}>{editKK ? 'Edit Kepala Keluarga' : 'Tambah Kepala Keluarga'}</h2>
            <div className="space-y-4">
              <div><label className={`block text-sm font-medium mb-1 ${subtext}`}>Nama</label>
                <input className={inputCls} placeholder="Nama KK" value={formKK.nama} onChange={(e) => setFormKK({ ...formKK, nama: e.target.value })} /></div>
              <div><label className={`block text-sm font-medium mb-1 ${subtext}`}>Lingkungan</label>
                <select className={inputCls} value={formKK.lingkungan_id} onChange={(e) => setFormKK({ ...formKK, lingkungan_id: e.target.value })}>
                  <option value="">— Pilih lingkungan —</option>
                  {lingkunganList.map((l) => <option key={l.id} value={l.id}>{l.nama}</option>)}
                </select></div>
              <div><label className={`block text-sm font-medium mb-1 ${subtext}`}>Alamat</label>
                <input className={inputCls} placeholder="Alamat (opsional)" value={formKK.alamat} onChange={(e) => setFormKK({ ...formKK, alamat: e.target.value })} /></div>
              <div><label className={`block text-sm font-medium mb-1 ${subtext}`}>No. Telepon</label>
                <input className={inputCls} placeholder="No. telepon (opsional)" value={formKK.no_telepon} onChange={(e) => setFormKK({ ...formKK, no_telepon: e.target.value })} /></div>
            </div>
            <div className="mt-6 flex justify-end gap-3">
              <button onClick={() => setModalKK(false)} className={btnSecondary}>Batal</button>
              <button onClick={saveKK} disabled={savingKK || !formKK.nama || !formKK.lingkungan_id} className="rounded-full bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white px-5 py-2 text-sm font-semibold transition">
                {savingKK ? 'Menyimpan...' : 'Simpan'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ══════════════ MODAL UMAT ══════════════ */}
      {modalUmat && (
        <div className="fixed inset-0 z-50 flex items-start justify-center bg-black/50 px-4 py-8 overflow-y-auto">
          <div className={`w-full max-w-lg ${modalBg} p-8`}>
            <h2 className={`text-xl font-semibold mb-6 ${text}`}>{editUmat ? 'Edit Data Umat' : 'Tambah Umat'}</h2>
            <div className="space-y-4">
              <div><label className={`block text-sm font-medium mb-1 ${subtext}`}>Nama Lengkap</label>
                <input className={inputCls} placeholder="Nama lengkap" value={formUmat.nama_lengkap} onChange={(e) => setFormUmat({ ...formUmat, nama_lengkap: e.target.value })} /></div>

              <div className="grid grid-cols-2 gap-4">
                <div><label className={`block text-sm font-medium mb-1 ${subtext}`}>Jenis Kelamin</label>
                  <select className={inputCls} value={formUmat.jenis_kelamin} onChange={(e) => setFormUmat({ ...formUmat, jenis_kelamin: e.target.value })}>
                    <option value="pria">Pria</option>
                    <option value="wanita">Wanita</option>
                  </select></div>
                <div><label className={`block text-sm font-medium mb-1 ${subtext}`}>Tanggal Lahir</label>
                  <input type="date" className={inputCls} value={formUmat.tanggal_lahir} onChange={(e) => setFormUmat({ ...formUmat, tanggal_lahir: e.target.value })} /></div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div><label className={`block text-sm font-medium mb-1 ${subtext}`}>Lingkungan</label>
                  <select className={inputCls} value={formUmat.lingkungan_id} onChange={(e) => setFormUmat({ ...formUmat, lingkungan_id: e.target.value, kepala_keluarga_id: '' })}>
                    <option value="">— Pilih lingkungan —</option>
                    {lingkunganList.map((l) => <option key={l.id} value={l.id}>{l.nama}</option>)}
                  </select></div>
                <div><label className={`block text-sm font-medium mb-1 ${subtext}`}>Kepala Keluarga</label>
                  <select className={inputCls} value={formUmat.kepala_keluarga_id} onChange={(e) => setFormUmat({ ...formUmat, kepala_keluarga_id: e.target.value })}>
                    <option value="">— Pilih KK —</option>
                    {kkForSelectedLingkungan.map((k) => <option key={k.id} value={k.id}>{k.nama}</option>)}
                  </select></div>
              </div>

              <div><label className={`block text-sm font-medium mb-1 ${subtext}`}>No. Telepon</label>
                <input className={inputCls} placeholder="No. telepon (opsional)" value={formUmat.no_telepon} onChange={(e) => setFormUmat({ ...formUmat, no_telepon: e.target.value })} /></div>

              {/* Sakramen */}
              <div className={`rounded-2xl p-4 space-y-3 ${isDark ? 'bg-slate-800' : 'bg-slate-50'}`}>
                <p className={`text-sm font-semibold ${text}`}>Sakramen</p>
                {[
                  { key: 'baptis', label: 'Baptis', checkedKey: 'sudah_baptis' as const, dateKey: 'tanggal_baptis' as const },
                  { key: 'komuni', label: 'Komuni', checkedKey: 'sudah_komuni' as const, dateKey: 'tanggal_komuni' as const },
                  { key: 'penguatan', label: 'Penguatan', checkedKey: 'sudah_penguatan' as const, dateKey: 'tanggal_penguatan' as const },
                ].map((s) => (
                  <div key={s.key}>
                    <div className="flex items-center gap-3 mb-2">
                      <button type="button" onClick={() => setFormUmat({ ...formUmat, [s.checkedKey]: !formUmat[s.checkedKey] })}
                        className={`relative inline-flex h-5 w-9 rounded-full transition ${formUmat[s.checkedKey] ? 'bg-blue-600' : isDark ? 'bg-slate-700' : 'bg-slate-300'}`}>
                        <span className={`inline-block h-3 w-3 rounded-full bg-white shadow transform transition mt-1 ${formUmat[s.checkedKey] ? 'translate-x-5' : 'translate-x-1'}`} />
                      </button>
                      <label className={`text-sm ${subtext}`}>{s.label}</label>
                    </div>
                    {formUmat[s.checkedKey] && (
                      <input type="date" className={inputCls} value={formUmat[s.dateKey]} onChange={(e) => setFormUmat({ ...formUmat, [s.dateKey]: e.target.value })} />
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div className="mt-6 flex justify-end gap-3">
              <button onClick={() => setModalUmat(false)} className={btnSecondary}>Batal</button>
              <button onClick={saveUmat} disabled={savingUmat || !formUmat.nama_lengkap || !formUmat.tanggal_lahir || !formUmat.lingkungan_id}
                className="rounded-full bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white px-5 py-2 text-sm font-semibold transition">
                {savingUmat ? 'Menyimpan...' : 'Simpan'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ══════════════ CONFIRM DELETE ══════════════ */}
      {(deleteLingkunganId || deleteKKId || deleteUmatId) && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4">
          <div className={`w-full max-w-sm ${modalBg} p-8`}>
            <h2 className={`text-lg font-semibold mb-3 ${text}`}>Hapus data ini?</h2>
            <p className={`text-sm mb-6 ${subtext}`}>Tindakan ini tidak bisa dibatalkan.</p>
            <div className="flex justify-end gap-3">
              <button onClick={() => { setDeleteLingkunganId(null); setDeleteKKId(null); setDeleteUmatId(null); }} className={btnSecondary}>Batal</button>
              <button onClick={() => {
                if (deleteLingkunganId) deleteLingkungan(deleteLingkunganId);
                if (deleteKKId) deleteKK(deleteKKId);
                if (deleteUmatId) deleteUmat(deleteUmatId);
              }} className="rounded-full bg-rose-600 hover:bg-rose-700 text-white px-5 py-2 text-sm font-semibold transition">
                Hapus
              </button>
            </div>
          </div>
        </div>
      )}

    </section>
  );
}