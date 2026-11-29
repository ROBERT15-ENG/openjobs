import { getAdsTxtExtraLines, getAdsTxtPublisherId } from "@/lib/ads-config";

export const dynamic = "force-dynamic";

export async function GET() {
  const pubId = getAdsTxtPublisherId();
  if (!pubId) {
    return new Response("Not configured\n", { status: 404 });
  }

  const lines = [
    `google.com, ${pubId}, DIRECT, f08c47fec0942fa0`,
    ...getAdsTxtExtraLines(),
    "",
  ];

  return new Response(lines.join("\n"), {
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "public, max-age=3600",
    },
  });
}