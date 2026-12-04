import type { Metadata } from "next";
import { SITE } from "@/lib/site";

/**
 * Open Graph and Twitter tags for one page.
 *
 * Next.js replaces (does not merge) the root layout's `openGraph` and
 * `twitter` objects when a page sets its own, and a page that sets neither
 * inherits the homepage's title and description. Every indexable page
 * therefore spreads this helper into its metadata so shares show that
 * page's own title, description and URL.
 */
export function socialMetadata({
  title,
  description,
  path,
  type = "website",
  publishedTime,
  modifiedTime,
}: {
  title: string;
  description: string;
  path: string;
  type?: "website" | "article";
  publishedTime?: string;
  modifiedTime?: string;
}): Pick<Metadata, "openGraph" | "twitter"> {
  const shareTitle = title.includes(SITE.name) ? title : `${title} | ${SITE.name}`;
  return {
    openGraph: {
      siteName: SITE.name,
      locale: SITE.locale,
      url: path,
      title: shareTitle,
      description,
      ...(type === "article"
        ? {
            type: "article" as const,
            ...(publishedTime ? { publishedTime } : {}),
            ...(modifiedTime ? { modifiedTime } : {}),
          }
        : { type: "website" as const }),
    },
    twitter: {
      card: "summary",
      title: shareTitle,
      description,
    },
  };
}
