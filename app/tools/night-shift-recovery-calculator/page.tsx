import type { Metadata } from "next";
import ToolPageLayout from "@/components/ToolPageLayout";
import NightShiftRecovery from "@/components/calculators/NightShiftRecovery";
import { getTool } from "@/lib/tools";
import { socialMetadata } from "@/lib/seo";

const tool = getTool("night-shift-recovery-calculator")!;

export const metadata: Metadata = {
  alternates: { canonical: "/tools/night-shift-recovery-calculator/" },
  title: tool.name,
  description: tool.description,
  ...socialMetadata({
    title: tool.name,
    description: tool.description,
    path: "/tools/night-shift-recovery-calculator/",
  }),
};

export default function Page() {
  return (
    <ToolPageLayout tool={tool}>
      <NightShiftRecovery />
    </ToolPageLayout>
  );
}
