import Link from 'next/link';
import { buttonClasses } from '@/components/ui/Button/Button';

export default function NotFound() {
  return (
    <div className="grid h-full place-content-center justify-items-center gap-3">
      <h1 className="text-2xl font-extrabold">Nothing here</h1>
      <Link href="/" className={buttonClasses()}>
        Back to the start
      </Link>
    </div>
  );
}
