'use client';

export default function DevApiDocPage({ isDark = false }: { isDark?: boolean }) {
  const base = process.env.NEXT_PUBLIC_API_URL?.replace('/api', '') ?? 'http://localhost:8000';
  const card = `rounded-2xl border p-6 ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`;
  const itemCard = `rounded-2xl border p-5 transition ${isDark ? 'bg-slate-900 border-slate-800 hover:border-indigo-700' : 'bg-white border-slate-200 hover:border-indigo-300'}`;
  const text = isDark ? 'text-slate-100' : 'text-slate-950';
  const subtext = isDark ? 'text-slate-400' : 'text-slate-500';

  const items = [
    { title: 'Swagger UI', desc: 'Interactive API docs', icon: '📖', href: `${base}/api/docs` },
    { title: 'OpenAPI JSON', desc: 'Raw schema', icon: '🗂️', href: `${base}/api/openapi.json` },
    { title: 'Django Admin', desc: 'Admin panel', icon: '⚙️', href: `${base}/admin` },
  ];

  return (
    <section className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-3">
        {items.map((item) => (
          <a
            key={item.title}
            href={item.href}
            target="_blank"
            rel="noopener noreferrer"
            className={itemCard}
          >
            <div className="text-2xl mb-3">{item.icon}</div>
            <p className={`font-semibold ${text}`}>{item.title}</p>
            <p className={`text-sm mt-1 ${subtext}`}>{item.desc}</p>
          </a>
        ))}
      </div>

      <div className={`rounded-2xl border overflow-hidden ${isDark ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'}`} style={{ height: '70vh' }}>
        <iframe src={`${base}/api/docs`} className="w-full h-full border-0" title="Swagger UI" />
      </div>
    </section>
  );
}
