import { Tag } from '@/components/ui/Tag/Tag';
import type { Issue } from '@/types';

export function IssueList({ issues }: { issues: Issue[] }) {
  return issues.map((issue) => (
    <div key={issue.id} className="flex flex-col gap-0.75 border-t border-track py-2.25">
      <div className="flex items-center gap-2 text-2xs text-muted">
        <span className="font-mono">{issue.id}</span>
        <span>{issue.date}</span>
        <span className="ml-auto">
          <Tag tone={issue.status === 'Open' ? 'outline' : 'neutral'}>{issue.status}</Tag>
        </span>
      </div>
      <span className="text-body font-semibold">{issue.name}</span>
    </div>
  ));
}
