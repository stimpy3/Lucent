import { Greeting } from '@/components/Home/Greeting';
import { HandoffReasonsCard } from '@/components/Home/HandoffReasonsCard';
import { HandoffsByHourCard } from '@/components/Home/HandoffsByHourCard';
import { KpiGrid } from '@/components/Home/KpiGrid';
import { LiveCallsCard } from '@/components/Home/LiveCallsCard';
import { StaffCard } from '@/components/Home/StaffCard';

export default function HomePage() {
  return (
    <div className="h-full overflow-auto">
      <div className="mx-auto grid max-w-350 grid-cols-12 gap-3 pb-6">
        <div className="col-span-6">
          <Greeting />
        </div>
        <div className="col-span-6">
          <KpiGrid />
        </div>
        <div className="col-span-8">
          <LiveCallsCard />
        </div>
        <div className="col-span-4 flex flex-col gap-3">
          <StaffCard />
          <HandoffsByHourCard />
        </div>
        <div className="col-span-12">
          <HandoffReasonsCard />
        </div>
      </div>
    </div>
  );
}
