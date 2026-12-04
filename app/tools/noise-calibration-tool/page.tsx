import type { Metadata } from "next";
import ToolPageLayout from "@/components/ToolPageLayout";
import NoiseCalibration from "@/components/calculators/NoiseCalibration";
import { getTool } from "@/lib/tools";
import { socialMetadata } from "@/lib/seo";

const tool = getTool("noise-calibration-tool")!;

export const metadata: Metadata = {
  alternates: { canonical: "/tools/noise-calibration-tool/" },
  title: tool.name,
  description: tool.description,
  ...socialMetadata({
    title: tool.name,
    description: tool.description,
    path: "/tools/noise-calibration-tool/",
  }),
};

export default function Page() {
  return (
    <ToolPageLayout tool={tool}>
      <NoiseCalibration />
    </ToolPageLayout>
  );
}
