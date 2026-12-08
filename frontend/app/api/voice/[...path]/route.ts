// Same-origin proxy (R3-04). The backend secret never reaches the browser.
// Patient routes only; R5 adds its dashboard routes when it builds them.
const ID = "[A-Za-z0-9_-]{1,64}";
const ALLOWED = [
  `sessions`,
  `sessions/${ID}`,
  `sessions/${ID}/(detect-language|confirm-language|answers|stop)`,
  `sessions/${ID}/answers/${ID}/(confirm|corrections)`,
  `sessions/${ID}/questions/${ID}/(decision|accounts)`,
  `sessions/${ID}/prompts/${ID}/audio`,
].map((pattern) => new RegExp(`^${pattern}$`));
const MAX_BYTES = 3_064_000;

const error = (code: string, status: number) =>
  Response.json({ error: code }, { status });

async function forward(
  request: Request,
  { params }: { params: Promise<{ path: string[] }> },
) {
  const path = (await params).path.join("/");
  if (!ALLOWED.some((pattern) => pattern.test(path))) {
    return error("not_found", 404);
  }
  if (Number(request.headers.get("content-length")) > MAX_BYTES) {
    return error("request_too_large", 413);
  }
  const body =
    request.method === "GET" ? undefined : await request.arrayBuffer();
  if (body && body.byteLength > MAX_BYTES) {
    return error("request_too_large", 413);
  }
  const headers = new Headers();
  for (const name of ["authorization", "content-type"]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  const secret = process.env.BACKEND_SHARED_SECRET;
  if (secret) headers.set("x-backend-secret", secret);
  const base = process.env.BACKEND_URL || "http://127.0.0.1:8000";
  try {
    const reply = await fetch(`${base}/${path}`, {
      method: request.method,
      headers,
      body,
      cache: "no-store",
      signal: AbortSignal.timeout(160_000),
    });
    return new Response(reply.body, {
      status: reply.status,
      headers: {
        "content-type": reply.headers.get("content-type") ?? "application/json",
        "cache-control": "no-store",
      },
    });
  } catch {
    return error("backend_unreachable", 503);
  }
}

export { forward as GET, forward as POST };
