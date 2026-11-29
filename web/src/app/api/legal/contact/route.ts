import { NextResponse } from "next/server";
import { flaskFetch } from "@/lib/api";

export async function GET() {
  try {
    const res = await flaskFetch("/api/legal/contact");
    const data = await res.json().catch(() => ({}));
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json({ error: "API unreachable" }, { status: 502 });
  }
}