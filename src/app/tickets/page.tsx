import { Suspense } from 'react';
import { PromisesView } from '@/components/Promises/PromisesView';

export default function PromisesPage() {
  // Suspense is required because the view reads its filters from the URL.
  return (
    <Suspense>
      <PromisesView />
    </Suspense>
  );
}
