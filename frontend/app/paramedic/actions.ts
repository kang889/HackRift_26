"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { signInStaff, staffSessionSeconds } from "@/lib/staff-session";
import {
  accounts,
  adminKey,
  cookieName,
  cookieOptions,
  currentStaff,
  isSessionId,
  staffApi,
} from "./server";

export async function login(form: FormData) {
  const configured = accounts();
  if (!configured.size || !adminKey()) redirect("/paramedic?notice=config");
  const token = signInStaff(
    String(form.get("code") || ""),
    configured,
    adminKey(),
  );
  if (!token) redirect("/paramedic?notice=denied");
  (await cookies()).set(cookieName, token, {
    ...cookieOptions,
    maxAge: staffSessionSeconds,
  });
  redirect("/paramedic");
}

export async function logout() {
  (await cookies()).set(cookieName, "", { ...cookieOptions, maxAge: 0 });
  redirect("/paramedic");
}

export async function verify(form: FormData) {
  const reviewer = await currentStaff();
  if (!reviewer) redirect("/paramedic?notice=expired");
  const session = String(form.get("session") || "");
  const question = String(form.get("question") || "");
  const status = form.get("status");
  const note = String(form.get("note") || "").trim();
  const version = String(form.get("version") || "");
  if (!isSessionId(session) || !/^[a-z0-9_]{1,80}$/.test(question))
    redirect("/paramedic?notice=invalid");
  const detail = "/paramedic?session=" + session;
  if (
    (status !== "verified" && status !== "needs_correction") ||
    !/^[a-f0-9]{64}$/.test(version) ||
    note.length > 1000
  )
    redirect(detail + "&notice=invalid");
  if (status === "needs_correction" && !note)
    redirect(detail + "&notice=note#decision-" + question);
  const response = await staffApi(
    "sessions/" + session + "/answers/" + question + "/verification",
    {
      status,
      reviewer,
      note,
      expected_review_version: version,
    },
  );
  const notice = response.ok
    ? "saved"
    : response.status === 409
      ? "changed"
      : "failed";
  redirect(detail + "&notice=" + notice + "#decision-" + question);
}
