import { ReactNode } from 'react';

export const metadata = {
  title: 'Ölçüt',
  description: 'Web tabanlı istatistiksel süreç kontrolü (SPC) ve kalite analizi platformu',
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="tr">
      <head />
      <body className="min-h-screen flex flex-col bg-gray-50">
        <header className="bg-primary text-white px-4 py-3 shadow-md">
          <div className="container mx-auto flex justify-between items-center">
            <h1 className="text-xl font-bold">Ölçüt</h1>
            <nav>
              <ul className="flex space-x-4">
                <li><a href="/" className="hover:underline">Ana Sayfa</a></li>
                <li><a href="/worksheet" className="hover:underline">Worksheet</a></li>
                <li><a href="/analyses" className="hover:underline">Analizler</a></li>
              </ul>
            </nav>
          </div>
        </header>
        <main className="flex-grow">
          {children}
        </main>
        <footer className="bg-gray-100 text-gray-600 px-4 py-3 text-center text-sm">
          © {new Date().getFullYear()} Ölçüt - Kalite Mühendisliği Platformu
        </footer>
      </body>
    </html>
  );
}