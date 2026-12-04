import type { Metadata } from "next";
import ToolPageLayout from "@/components/ToolPageLayout";
import ChronotypeMatcher from "@/components/calculators/ChronotypeMatcher";
import { getTool } from "@/lib/tools";
import { socialMetadata } from "@/lib/seo";

const tool = getTool("chronotype-rota-matcher")!;

export const metadata: Metadata = {
  alternates: { canonical: "/tools/chronotype-rota-matcher/" },
  title: tool.name,
  description: tool.description,
  ...socialMetadata({
    title: tool.name,
    description: tool.description,
    path: "/tools/chronotype-rota-matcher/",
  }),
};

export default function Page() {
  return (
    <ToolPageLayout tool={tool}>
      <ChronotypeMatcher />
    </ToolPageLayout>
  );
}
