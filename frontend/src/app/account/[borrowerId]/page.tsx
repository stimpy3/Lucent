import { notFound } from 'next/navigation';
import { AccountView } from '@/components/Account/AccountView';
import { BORROWERS } from '@/data/borrowers';

interface AccountPageProps {
  params: Promise<{ borrowerId: string }>;
}

export default async function AccountPage({ params }: AccountPageProps) {
  const { borrowerId } = await params;
  if (!Object.hasOwn(BORROWERS, borrowerId)) notFound();

  return <AccountView borrowerId={borrowerId} />;
}
