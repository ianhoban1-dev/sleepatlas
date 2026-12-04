import type { Metadata } from "next";
import ToolPageLayout from "@/components/ToolPageLayout";
import SleepDebtLogger from "@/components/calculators/SleepDebtLogger";
import { getTool } from "@/lib/tools";
import { socialMetadata } from "@/lib/seo";

const tool = getTool("sleep-debt-fatigue-logger")!;

export const metadata: Metadata = {
  alternates: { canonical: "/tools/sleep-debt-fatigue-logger/" },
  title: tool.name,
  description: tool.description,
  ...socialMetadata({
    title: tool.name,
    description: tool.description,
    path: "/tools/sleep-debt-fatigue-logger/",
  }),
};

export default function Page() {
  return (
    <ToolPageLayout tool={tool}>
      <SleepDebtLogger />
    </ToolPageLayout>
  );
}
