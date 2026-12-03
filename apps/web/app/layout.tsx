import { ReactNode } from 'react';
import './globals.css';
import { HfStaticClientWrapper } from '@/components/HfStaticClientWrapper';

export const metadata = {
  title: 'Ölçüt',
  description: 'Web tabanlı istatistiksel süreç kontrolü (SPC) ve kalite analizi platformu',
};

export default async function RootLayout({
  children,
}: {
  children: ReactNode;
}) {
  let connected = false;
  try {
    // Sunucu bileşeninde göreli URL çalışmaz; compute servisine doğrudan gidilir.
    const computeUrl = process.env.COMPUTE_API_URL || 'http://localhost:8000';
    const res = await fetch(`${computeUrl}/api/health`, { cache: 'no-store' });
    if (res.ok) {
      const data = await res.json();
      connected = data.status === 'ok';
    }
  } catch {
    connected = false;
  }

  const statusText = connected ? 'bağlı' : 'bağlı değil';
  const isHfStatic = process.env.NEXT_PUBLIC_HF_STATIC === '1';

  return (
    <html lang="tr">
      <head />
      <body className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
        {isHfStatic && <HfStaticClientWrapper />}
        <Header connected={connected} statusText={statusText} isHfStatic={isHfStatic} />
        <main className="flex-grow">{children}</main>
        <footer className="bg-slate-100 text-slate-600 px-4 py-3 text-center text-sm print:hidden">
          © {new Date().getFullYear()} Ölçüt - Kalite Mühendisliği Platformu
        </footer>
      </body>
    </html>
  );
}

function Header({
  connected,
  statusText,
  isHfStatic,
}: {
  connected: boolean;
  statusText: string;
  isHfStatic: boolean;
}) {
  return (
    <header className="bg-slate-900 text-white px-4 py-3 shadow-md print:hidden">
      <div className="container mx-auto flex justify-between items-center">
        <div className="flex items-center gap-2">
          <h1 className="text-xl font-bold">Ölçüt</h1>
          <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${
            connected ? 'bg-green-600 text-white' : 'bg-red-600 text-white'
          }`} aria-live="polite">
            {isHfStatic ? 'Tarayıcı-içi motor' : `Hesaplama servisi: ${statusText}`}
          </span>
        </div>
        <nav aria-label="ana navigasyon">
          <ul className="flex space-x-4">
            <li>
              <a href="/" className="hover:underline hover:text-slate-300">
                Ana Sayfa
              </a>
            </li>
          </ul>
        </nav>
      </div>
    </header>
  );
}