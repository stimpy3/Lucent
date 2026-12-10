import { Suspense } from 'react';
import { TicketsView } from '@/components/Tickets/TicketsView';

export default function TicketsPage() {
  // Suspense is required because the view reads its filters from the URL.
  return (
    <Suspense>
      <TicketsView />
    </Suspense>
  );
}
