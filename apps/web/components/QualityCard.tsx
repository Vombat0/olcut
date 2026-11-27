import { ReactNode } from 'react';

interface QualityCardProps {
  title: string;
  description: string;
  icon?: ReactNode;
}

export function QualityCard({ title, description, icon }: QualityCardProps) {
  return (
    <div className="bg-white rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow">
      <div className="flex items-start justify-between">
        <h3 className="text-lg font-semibold text-gray-900">{title}</h3>
        {icon && <div className="text-primary text-2xl">{icon}</div>}
      </div>
      <p className="text-gray-600 mt-2">{description}</p>
      <button className="mt-4 w-full bg-primary text-white py-2 px-4 rounded hover:bg-blue-700 transition-colors">
        Eriş
      </button>
    </div>
  );
}