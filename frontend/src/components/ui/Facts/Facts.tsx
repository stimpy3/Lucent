/** Names and values in two columns. An empty value shows as a dash. */
export function Facts({ facts }: { facts: [string, string | null | undefined][] }) {
  return (
    <dl className="grid grid-cols-[3.5rem_1fr] gap-x-2 gap-y-1.5 text-xs">
      {facts.map(([name, value]) => (
        <div key={name} className="contents">
          <dt className="text-muted">{name}</dt>
          {/* Keyed, because Chrome does not restyle the first letter when a dash turns into a word. */}
          <dd key={value} className="font-semibold first-letter:uppercase">
            {value || '–'}
          </dd>
        </div>
      ))}
    </dl>
  );
}
