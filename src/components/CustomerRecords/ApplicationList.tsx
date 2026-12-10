import { Tag } from '@/components/ui/Tag/Tag';
import type { Application } from '@/types';

export function ApplicationList({ applications }: { applications: Application[] }) {
  return applications.map((application) => (
    <div key={application.name} className="flex items-center gap-2 border-t border-track py-2.25 text-body">
      <span className="flex-1 font-semibold">{application.name}</span>
      <span className="text-2xs whitespace-nowrap text-muted">{application.date}</span>
      <Tag>{application.status}</Tag>
    </div>
  ));
}
