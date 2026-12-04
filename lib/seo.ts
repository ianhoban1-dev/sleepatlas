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
  image,
}: {
  title: string;
  description: string;
  path: string;
  type?: "website" | "article";
  publishedTime?: string;
  modifiedTime?: string;
  /** 1200x630 share image under /public, with its alt text. */
  image?: { src: string; alt: string };
}): Pick<Metadata, "openGraph" | "twitter"> {
  const images = image
    ? [{ url: image.src, width: 1200, height: 630, alt: image.alt }]
    : undefined;
  const shareTitle = title.includes(SITE.name) ? title : `${title} | ${SITE.name}`;
  return {
    openGraph: {
      siteName: SITE.name,
      locale: SITE.locale,
      url: path,
      title: shareTitle,
      description,
      ...(images ? { images } : {}),
      ...(type === "article"
        ? {
            type: "article" as const,
            ...(publishedTime ? { publishedTime } : {}),
            ...(modifiedTime ? { modifiedTime } : {}),
          }
        : { type: "website" as const }),
    },
    twitter: {
      card: images ? "summary_large_image" : "summary",
      title: shareTitle,
      description,
      ...(images ? { images } : {}),
    },
  };
}
