import "server-only";
import { cookies } from "next/headers";
import { identifyStaff, staffAccounts } from "@/lib/staff-session";

export const cookieName = "hackrift_staff";
export const cookieOptions = {
  path: "/paramedic",
  httpOnly: true,
  secure: process.env.NODE_ENV === "production",
  sameSite: "strict" as const,
};
export const accounts = () => staffAccounts(process.env.STAFF_ACCESS_CODES);
export const adminKey = () => process.env.ADMIN_TOKEN || "";

export async function currentStaff() {
  const cookie = (await cookies()).get(cookieName)?.value || "";
  return identifyStaff(cookie, accounts(), adminKey());
}

export async function staffApi(path: string, body?: object) {
  // Authenticate every read and write before attaching privileged backend headers.
  if (!(await currentStaff())) return new Response(null, { status: 401 });
  const base =
    process.env.BACKEND_URL ||
    (process.env.NODE_ENV !== "production" ? "http://127.0.0.1:8000" : "");
  const secret = process.env.BACKEND_SHARED_SECRET;
  if (!base || !secret) return new Response(null, { status: 503 });
  try {
    return await fetch(base.replace(/\/$/, "") + "/admin/" + path, {
      method: body ? "POST" : "GET",
      headers: {
        Authorization: "Bearer " + adminKey(),
        "X-Backend-Secret": secret,
        "Content-Type": "application/json",
      },
      body: body ? JSON.stringify(body) : undefined,
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(15000),
    });
  } catch {
    return new Response(null, { status: 503 });
  }
}

export const isSessionId = (value: string) =>
  /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(value);
