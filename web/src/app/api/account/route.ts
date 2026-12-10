import { NextResponse } from "next/server";
import { flaskFetch } from "@/lib/api";
import { getToken } from "@/lib/session";

export async function DELETE(req: Request) {
  const token = await getToken();
  if (!token) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }
  const body = await req.text();
  try {
    const res = await flaskFetch("/api/account", {
      method: "DELETE",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body,
    });
    const data = await res.json().catch(() => ({}));
    const out = NextResponse.json(data, { status: res.status });
    if (res.ok) {
      out.cookies.set("oj_session", "", { httpOnly: true, path: "/", maxAge: 0 });
    }
    return out;
  } catch {
    return NextResponse.json({ error: "API unreachable" }, { status: 502 });
  }
}