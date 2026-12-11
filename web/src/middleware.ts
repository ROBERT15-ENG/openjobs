import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { classifyUserAgent } from "./lib/bot-filter";

const ALLOWLIST_IPS = (process.env.SCRAPE_ALLOWLIST_IPS || "")
  .split(",")
  .map((s) => s.trim())
  .filter(Boolean);

function clientIp(request: NextRequest): string {
  const xff = request.headers.get("x-forwarded-for");
  if (xff) return xff.split(",")[0].trim();
  return request.headers.get("x-real-ip") || "0.0.0.0";
}

export function middleware(request: NextRequest) {
  const ip = clientIp(request);
  if (ALLOWLIST_IPS.includes(ip)) {
    return NextResponse.next();
  }
  const ua = request.headers.get("user-agent") || "";
  if (classifyUserAgent(ua) === "block") {
    return new NextResponse("Forbidden", { status: 403 });
  }
  const res = NextResponse.next();
  res.headers.set("tdm-reservation", "1");
  return res;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};