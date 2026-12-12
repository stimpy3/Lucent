import type { Metadata } from 'next';
import { IBM_Plex_Mono, Manrope } from 'next/font/google';
import type { ReactNode } from 'react';
import { TopBar } from '@/components/layout/TopBar';
import { BRAND } from '@/config';
import './globals.css';

const manrope = Manrope({ subsets: ['latin'], variable: '--font-manrope' });
const plexMono = IBM_Plex_Mono({ subsets: ['latin'], weight: ['400', '500'], variable: '--font-plex-mono' });

export const metadata: Metadata = {
  title: BRAND,
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${manrope.variable} ${plexMono.variable}`}>
      <body>
        <div className="flex h-screen flex-col">
          <TopBar />
          <main className="min-h-0 flex-1 px-4 pb-4">{children}</main>
        </div>
      </body>
    </html>
  );
}
