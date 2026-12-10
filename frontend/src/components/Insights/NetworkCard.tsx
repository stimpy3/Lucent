import { Card, CardBody, CardHeader } from '@/components/ui/Card/Card';
import { StateTag } from '@/components/ui/StateTag/StateTag';
import type { DeskCall } from '@/types/desk';
import { EmotionNetwork } from './EmotionNetwork';

/** A picture of how voice measures lead to states. Illustrative only. */
export function NetworkCard({ call }: { call: DeskCall }) {
  const last = call.records.findLast((r) => r.speech);

  return (
    <Card>
      <CardHeader icon="activity" title="Voice to state" subtitle="Illustration" />
      <CardBody>
        <EmotionNetwork
          p={last?.p ?? [0.34, 0.33, 0.33]}
          arousal={last?.arousal ?? 0}
          tick={call.records.length}
        />
        <div className="flex flex-wrap items-center gap-1.5 text-2xs text-muted">
          Added by rules on top:
          <StateTag state="stressed" />
          <StateTag state="resigned" />
        </div>
        <p className="text-2xs text-muted">
          Voice measures only. This picture is not the model&apos;s live weights.
        </p>
      </CardBody>
    </Card>
  );
}
