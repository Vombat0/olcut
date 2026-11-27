import { join } from 'path';

export default {
  content: [
    './app/**/*.{js,ts,jsx,tsx}',
    './pages/**/*.{js,ts,jsx,tsx}',
    './components/**/*.{js,ts,jsx,tsx}',
    './src/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        primary: '#3B82F6',
        secondary: '#64748B',
        success: '#22C55E',
        warning: '#F59E0B',
        danger: '#EF4444',
        quality: '#10B981',
      },
    },
  },
  plugins: [],
};