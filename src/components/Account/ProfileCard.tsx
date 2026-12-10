import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import type { Customer } from '@/types';

export function ProfileCard({ customer }: { customer: Customer }) {
  const fields = [
    ['Phone', customer.phone],
    ['Email', customer.email],
    ['Location', customer.city],
    ['Contact pref.', customer.contact],
    ['Verification', 'Voice ID enrolled · OTP to mobile'],
  ];

  return (
    <Card>
      <CardHeader icon="user" title="Profile" />
      <CardBody className="gap-0">
        {fields.map(([label, value]) => (
          <div
            key={label}
            className="grid grid-cols-[6.25rem_minmax(0,1fr)] gap-2 border-t border-track py-2 text-body"
          >
            <span className="text-muted">{label}</span>
            <span className="font-semibold">{value}</span>
          </div>
        ))}
      </CardBody>
    </Card>
  );
}
