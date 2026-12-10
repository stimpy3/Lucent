import { notFound } from 'next/navigation';
import { AccountView } from '@/components/Account/AccountView';
import { isCustomerId } from '@/data/customers';

interface AccountPageProps {
  params: Promise<{ customerId: string }>;
}

export default async function AccountPage({ params }: AccountPageProps) {
  const { customerId } = await params;
  if (!isCustomerId(customerId)) notFound();

  return <AccountView customerId={customerId} />;
}
