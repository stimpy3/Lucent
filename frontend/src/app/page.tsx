import { redirect } from 'next/navigation';

/** Until the Chats page exists. */
export default function RootPage() {
  redirect('/talk');
}
