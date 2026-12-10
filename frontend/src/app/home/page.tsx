import { CallsByStateCard } from '@/components/Home/CallsByStateCard';
import { Greeting } from '@/components/Home/Greeting';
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
        <div className="col-span-4">
          <StaffCard />
        </div>
        <div className="col-span-12">
          <CallsByStateCard />
        </div>
      </div>
    </div>
  );
}
