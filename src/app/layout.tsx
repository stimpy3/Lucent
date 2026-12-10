import type { Metadata } from 'next';
import { IBM_Plex_Mono, Manrope } from 'next/font/google';
import type { ReactNode } from 'react';
import { FollowUpDialog } from '@/components/FollowUpDialog/FollowUpDialog';
import { HandoffAlert } from '@/components/Handoff/HandoffAlert';
import { Header } from '@/components/layout/Header/Header';
import { SimulationClock } from '@/components/layout/SimulationClock';
import { Toast } from '@/components/ui/Toast/Toast';
import { BRAND } from '@/config';
import './globals.css';

const manrope = Manrope({ subsets: ['latin'], variable: '--font-manrope' });
const plexMono = IBM_Plex_Mono({ subsets: ['latin'], weight: ['400', '500'], variable: '--font-plex-mono' });

export const metadata: Metadata = {
  title: `${BRAND.name} ${BRAND.product}`,
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${manrope.variable} ${plexMono.variable}`}>
      <body>
        {/* Desktop-only layout, as in the design. */}
        <div className="flex h-screen min-w-305 flex-col">
          <Header />
          <main className="min-h-0 flex-1 px-4 pb-4">{children}</main>
        </div>
        <HandoffAlert />
        <FollowUpDialog />
        <Toast />
        <SimulationClock />
      </body>
    </html>
  );
}
