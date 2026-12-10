import { redirect } from 'next/navigation';
import { START_PATH } from '@/config';

export default function RootPage() {
  redirect(START_PATH);
}
