import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

const API_BASE = process.env.API_BASE ?? "http://127.0.0.1:5700";

export async function middleware(request: NextRequest) {
  const match = /^\/jobs\/(\d+)\/?$/.exec(request.nextUrl.pathname);
  if (!match) return NextResponse.next();

  const id = match[1];
  try {
    const res = await fetch(`${API_BASE}/api/jobs/${id}`, {
      headers: { Accept: "application/json" },
      next: { revalidate: 0 },
    });
    if (res.status === 410) {
      const html = `<!DOCTYPE html><html lang="en-AU"><head><meta charset="utf-8"><title>Job closed — OpenJobs</title><meta name="robots" content="noindex"></head><body><h1>This job has closed</h1><p><a href="/">Browse active roles</a></p></body></html>`;
      return new NextResponse(html, {
        status: 410,
        headers: { "Content-Type": "text/html; charset=utf-8" },
      });
    }
  } catch {
    /* API unavailable — let the page handle errors */
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/jobs/:id(\\d+)"],
};