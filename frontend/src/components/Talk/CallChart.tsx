import { cn } from '@/lib/cn';
import type { Flow } from '@/components/Talk/CallFlow';

/** The decisions of a call (backend closing.py and latch.py), in a 680 × 300 drawing. */
const NODES = {
  greet: { x: 50, y: 24, w: 84, text: 'Greeting' },
  reply: { x: 170, y: 24, w: 96, text: 'Your reply' },
  stop: { x: 340, y: 24, w: 156, text: 'Distressed, or stop?', ask: true },
  calm: { x: 340, y: 98, w: 140, text: 'Calm or angry?', ask: true },
  said: { x: 340, y: 172, w: 156, text: 'What did you say?', ask: true },
  easier: { x: 150, y: 98, w: 100, text: 'Go easier' },
  ask: { x: 150, y: 172, w: 100, text: 'Ask again' },
  latest: { x: 525, y: 172, w: 104, text: 'Latest date' },
  readback: { x: 340, y: 232, w: 156, text: 'Shall I note it?', ask: true },
  agreed: { x: 340, y: 284, w: 104, text: 'Agreed: end' },
  bye: { x: 150, y: 232, w: 120, text: 'Not agreed: end' },
  person: { x: 620, y: 24, w: 104, text: 'To a person' },
};

type Node = keyof typeof NODES;

/** [from, to, line to draw, label, label x, label y] */
const EDGES: [Node, Node, string, string?, number?, number?][] = [
  ['greet', 'reply', 'M92 24H120'],
  ['reply', 'stop', 'M218 24H260'],
  ['stop', 'person', 'M418 24H566', 'yes', 492, 18],
  ['stop', 'calm', 'M340 40V80', 'no', 352, 64],
  ['calm', 'easier', 'M270 98H202', 'angry', 236, 92],
  ['calm', 'said', 'M340 114V154', 'calm', 354, 138],
  ['said', 'ask', 'M262 172H202', 'other', 232, 166],
  ['said', 'latest', 'M418 172H471', 'more time', 445, 166],
  ['said', 'readback', 'M340 188V216', 'a date', 364, 205],
  ['latest', 'readback', 'M505 186V232H418', 'yes', 455, 226],
  ['readback', 'agreed', 'M340 248V270', 'yes', 354, 263],
  ['ask', 'bye', 'M150 186V218', 'no', 162, 206],
  ['ask', 'agreed', 'M190 186V200H240V284H288', 'yes', 254, 262],
  ['latest', 'person', 'M577 172H620V40', 'no', 632, 110],
  ['easier', 'reply', 'M150 82V38'],
  ['ask', 'reply', 'M98 172H70V54H176V38'],
];

/** The boxes the last reply went through, ending where the call is now. */
function route(flow: Flow | null): Node[] {
  if (!flow) return ['greet'];
  const judged: Node[] = ['reply', 'stop', 'calm', 'said'];
  if (flow.line === 'final') return [...judged, 'ask'];
  if (flow.line === 'bye') return [...judged, 'ask', 'bye'];
  if (flow.line === 'confirm' && flow.path.includes('final_answer')) return [...judged, 'ask', 'agreed'];
  if (flow.handoff) {
    if (flow.path.at(-1) === 'refused') return [...judged, 'latest', 'person'];
    return ['reply', 'stop', 'person'];
  }
  if (flow.line === 'confirm') return [...judged, 'readback', 'agreed'];
  if (flow.line === 'thank') return judged; // thanked, not asked: no box beyond what they said
  if (flow.line === 'readback') return [...judged, 'readback'];
  if (flow.line === 'lastdate') return [...judged, 'latest'];
  if (['empathise', 'restructure'].includes(flow.line)) return ['reply', 'stop', 'calm', 'easier'];
  return [...judged, 'ask'];
}

export function CallChart({ flow }: { flow: Flow | null }) {
  const lit = route(flow);
  const at = lit.at(-1);
  const used = (from: Node, to: Node) => lit.some((n, i) => n === from && lit[i + 1] === to);

  return (
    <svg
      viewBox="0 0 680 300"
      className="h-64 w-full"
      role="img"
      aria-label={`Call flow, now at ${NODES[at!].text}`}
    >
      <defs>
        {['line', 'lit'].map((kind) => (
          <marker
            key={kind}
            id={`head-${kind}`}
            viewBox="0 0 8 8"
            refX="7"
            refY="4"
            markerWidth="5"
            markerHeight="5"
            orient="auto"
          >
            <path d="M0 0L8 4L0 8z" className={kind === 'lit' ? 'fill-accent-strong' : 'fill-muted'} />
          </marker>
        ))}
      </defs>
      {EDGES.map(([from, to, d, label, x, y]) => {
        const on = used(from, to);
        return (
          <g key={`${from}-${to}`}>
            <path
              d={d}
              fill="none"
              strokeWidth={on ? 2.5 : 1}
              className={on ? 'stroke-accent-strong' : 'stroke-muted'}
              markerEnd={`url(#head-${on ? 'lit' : 'line'})`}
            />
            {label && (
              <text x={x} y={y} textAnchor="middle" className="fill-muted text-[10px]">
                {label}
              </text>
            )}
          </g>
        );
      })}
      {(Object.keys(NODES) as Node[]).map((name) => {
        const node = NODES[name];
        const { x, y, w } = node;
        const stuck = Math.min(flow?.stuck ?? 0, 3);
        const text =
          name !== 'ask'
            ? node.text
            : flow?.line === 'final' || stuck === 3
              ? 'Last question'
              : stuck
                ? `Ask again ${stuck}/3`
                : node.text;
        const current = name === at;
        const paint = cn(
          current && name === 'person' && 'fill-alert-soft stroke-alert',
          current && name !== 'person' && 'fill-accent stroke-accent',
          !current && lit.includes(name) && 'fill-accent-soft stroke-accent-strong',
          !current && !lit.includes(name) && 'fill-surface stroke-line',
        );
        return (
          <g key={name} aria-current={current ? 'step' : undefined}>
            {'ask' in node ? (
              <polygon
                points={`${x - w / 2},${y} ${x - w / 2 + 18},${y - 16} ${x + w / 2 - 18},${y - 16} ${x + w / 2},${y} ${x + w / 2 - 18},${y + 16} ${x - w / 2 + 18},${y + 16}`}
                className={paint}
                strokeWidth={1.5}
              />
            ) : (
              <rect
                x={x - w / 2}
                y={y - 14}
                width={w}
                height={28}
                rx={7}
                className={paint}
                strokeWidth={1.5}
              />
            )}
            <text x={x} y={y + 4} textAnchor="middle" className="fill-ink text-[12px] font-semibold">
              {text}
            </text>
          </g>
        );
      })}
      {['3 of the last 5 seconds,', 'or crying, or bad audio'].map((line, i) => (
        <text key={line} x={492} y={36 + i * 11} textAnchor="middle" className="fill-muted text-[10px]">
          {line}
        </text>
      ))}
    </svg>
  );
}
