import type { ReactNode } from 'react';

/** Label and value rows. */
export function FieldList({ fields }: { fields: [string, ReactNode][] }) {
  return (
    <dl>
      {fields.map(([label, value]) => (
        <div
          key={label}
          className="grid grid-cols-[7.5rem_minmax(0,1fr)] gap-2 border-t border-track py-2 text-body"
        >
          <dt className="text-muted">{label}</dt>
          <dd className="font-semibold">{value}</dd>
        </div>
      ))}
    </dl>
  );
}
