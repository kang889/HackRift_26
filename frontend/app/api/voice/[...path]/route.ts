// Same-origin proxy (R3-04). The backend secret never reaches the browser.
// Patient routes only; R5 adds its dashboard routes when it builds them.
const ID = "[A-Za-z0-9_-]{1,64}";
const ALLOWED = [
  `sessions`,
  `sessions/${ID}`,
  `sessions/${ID}/review`,
  `sessions/${ID}/(detect-language|confirm-language|respondent|pain|answers|bedside|stop)`,
  `sessions/${ID}/answers/${ID}/(confirm|corrections)`,
  `sessions/${ID}/questions/${ID}/(decision|accounts|text)`,
  `sessions/${ID}/prompts/${ID}/audio`,
].map((pattern) => new RegExp(`^${pattern}$`));
const MAX_BYTES = 3_064_000;
const READ_ONLY = [
  new RegExp(`^sessions/${ID}$`),
  new RegExp(`^sessions/${ID}/review$`),
  new RegExp(`^sessions/${ID}/prompts/${ID}/audio$`),
];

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
  const method = READ_ONLY.some((pattern) => pattern.test(path))
    ? "GET"
    : "POST";
  if (request.method !== method) return error("method_not_allowed", 405);
  const length = request.headers.get("content-length");
  if (length && !/^\d+$/.test(length))
    return error("invalid_content_length", 400);
  if (Number(length) > MAX_BYTES) {
    return error("request_too_large", 413);
  }
  let body: ArrayBuffer | undefined;
  if (request.method !== "GET" && request.body) {
    const reader = request.body.getReader();
    const chunks: Uint8Array[] = [];
    let size = 0;
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        size += value.byteLength;
        if (size > MAX_BYTES) {
          await reader.cancel();
          return error("request_too_large", 413);
        }
        chunks.push(value);
      }
    } catch {
      return error("invalid_body", 400);
    } finally {
      reader.releaseLock();
    }
    const joined = new Uint8Array(size);
    let offset = 0;
    for (const chunk of chunks) {
      joined.set(chunk, offset);
      offset += chunk.byteLength;
    }
    body = joined.buffer;
  }
  const headers = new Headers();
  for (const name of ["authorization", "content-type"]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  const secret = process.env.BACKEND_SHARED_SECRET;
  if (
    process.env.NODE_ENV === "production" &&
    (!secret || !process.env.BACKEND_URL)
  ) {
    return error("backend_not_configured", 503);
  }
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
