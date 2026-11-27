import { MainLayout } from '../components/layout/MainLayout';
import { QualityCard } from '../components/QualityCard';

export default function HomePage() {
  return (
    <MainLayout>
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-4">
          Ölçüt
        </h1>
        <p className="text-lg text-gray-600 mb-8">
          Web tabanlı istatistiksel süreç kontrolü (SPC) ve kalite analizi platformu
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <QualityCard title="Güven Kartı" description="İşlem kontrol kartı oluşturun" />
          <QualityCard title="Tanı Raporu" description="Standart istatistiksel analizler" />
          <QualityCard title="Kalite Panosu" description="Gerçek zamanlı kalite göstergeleri" />
        </div>
      </div>
    </MainLayout>
  );
}