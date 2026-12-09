import { createHash, createHmac, timingSafeEqual } from "node:crypto";

export const staffSessionSeconds = 4 * 60 * 60;

function equal(left: string, right: string) {
  const digest = (value: string) => createHash("sha256").update(value).digest();
  return timingSafeEqual(digest(left), digest(right));
}

export function staffAccounts(config?: string): Map<string, string> {
  try {
    const parsed: unknown = JSON.parse(config || "");
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed))
      return new Map();
    const accounts = new Map<string, string>();
    const codes = new Set<string>();
    for (const [name, code] of Object.entries(parsed)) {
      if (
        !name.trim() ||
        name.length > 80 ||
        typeof code !== "string" ||
        code.length < 32 ||
        code.length > 256 ||
        codes.has(code)
      )
        return new Map();
      accounts.set(name, code);
      codes.add(code);
    }
    return accounts;
  } catch {
    return new Map();
  }
}

function signature(payload: string, name: string, code: string, key: string) {
  return createHmac("sha256", key)
    .update(JSON.stringify(["paramedic", name, code, payload]))
    .digest("base64url");
}

export function signInStaff(
  input: string,
  accounts: Map<string, string>,
  key: string,
  now = Date.now(),
) {
  if (!key || !input || input.length > 256) return null;
  for (const [name, code] of accounts) {
    if (!equal(input, code)) continue;
    const payload = Buffer.from(
      JSON.stringify([name, now + staffSessionSeconds * 1000]),
    ).toString("base64url");
    return payload + "." + signature(payload, name, code, key);
  }
  return null;
}

export function identifyStaff(
  cookie: string,
  accounts: Map<string, string>,
  key: string,
  now = Date.now(),
): string | null {
  if (!key || !cookie || cookie.length > 1500) return null;
  try {
    const [payload, sig, extra] = cookie.split(".");
    if (!sig || extra !== undefined) return null;
    const [name, expiry] = JSON.parse(
      Buffer.from(payload, "base64url").toString("utf8"),
    );
    const code = accounts.get(name);
    if (!code || !Number.isSafeInteger(expiry) || expiry <= now) return null;
    return equal(sig, signature(payload, name, code, key)) ? name : null;
  } catch {
    return null;
  }
}
