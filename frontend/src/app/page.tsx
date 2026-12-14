import { redirect } from 'next/navigation';

/** The app opens on Chats. */
export default function Page() {
  redirect('/chats');
}
