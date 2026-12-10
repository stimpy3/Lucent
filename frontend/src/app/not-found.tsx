import Link from 'next/link';
import { buttonClasses } from '@/components/ui/Button/Button';
import { START_PATH } from '@/config';

export default function NotFound() {
  return (
    <div className="grid h-full place-content-center justify-items-center gap-3">
      <h1 className="text-2xl font-extrabold">Nothing here</h1>
      <p className="text-body text-muted">That page or customer doesn&apos;t exist.</p>
      <Link href={START_PATH} className={buttonClasses()}>
        Back to the live console
      </Link>
    </div>
  );
}
