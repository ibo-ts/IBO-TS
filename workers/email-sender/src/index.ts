/**
 * IBO-TS — Cloudflare-native transactional email sender.
 *
 * No third-party SMTP/email provider is used. The Worker receives a JSON
 * payload from the FastAPI backend and emits a raw RFC-5322 message through
 * Cloudflare's `send_email` binding (`cloudflare:email` EmailMessage).
 *
 * POST /send
 * Headers: Authorization: Bearer <EMAIL_API_TOKEN>, Content-Type: application/json
 * Body: { to, subject, text, html, from?, fromName? }
 */

import { EmailMessage } from "cloudflare:email";

interface SendEmailBinding {
  send(message: EmailMessage): Promise<void>;
}

interface Env {
  SEB: SendEmailBinding;
  EMAIL_API_TOKEN: string;
  ALLOWED_SENDER?: string;
}

interface MailPayload {
  to: string;
  subject: string;
  text: string;
  html: string;
  from?: string;
  fromName?: string;
}

const BOUNDARY = "ibo-ts-transactional-boundary";

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json; charset=utf-8" },
  });
}

/** Constant-time-ish comparison of two shared strings. */
function equalSecret(a: string, b: string): boolean {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

function toBase64Utf8(text: string): string {
  const bytes = new TextEncoder().encode(text);
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary);
}

function encodeHeader(text: string): string {
  return `=?UTF-8?B?${toBase64Utf8(text)}?=`;
}

/** Builds a multipart/alternative MIME message with UTF-8 parts. */
function buildMime(payload: MailPayload, from: string, fromName: string): string {
  const crlf = "\r\n";
  const lines: string[] = [];
  lines.push(`From: ${encodeHeader(fromName)} <${from}>`);
  lines.push(`To: ${payload.to}`);
  lines.push(`Subject: ${encodeHeader(payload.subject)}`);
  lines.push("MIME-Version: 1.0");
  lines.push(`Content-Type: multipart/alternative; boundary="${BOUNDARY}"`);
  lines.push("Auto-Submitted: auto-generated");
  lines.push(`Date: ${new Date().toUTCString()}`);
  lines.push("", "");
  lines.push(`--${BOUNDARY}`);
  lines.push("Content-Type: text/plain; charset=UTF-8");
  lines.push("Content-Transfer-Encoding: base64");
  lines.push("", toBase64Utf8(payload.text));
  lines.push(`--${BOUNDARY}`);
  lines.push("Content-Type: text/html; charset=UTF-8");
  lines.push("Content-Transfer-Encoding: base64");
  lines.push("", toBase64Utf8(payload.html));
  lines.push(`--${BOUNDARY}--`, "");
  return lines.join(crlf);
}

function isValidEmail(value: unknown): value is string {
  return typeof value === "string"
    && value.length <= 254
    && /^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$/.test(value);
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    if (request.method !== "POST") return json({ success: false, error: "method_not_allowed" }, 405);

    const auth = request.headers.get("authorization") || "";
    const token = auth.startsWith("Bearer ") ? auth.slice(7).trim() : "";
    const expected = env.EMAIL_API_TOKEN || "";
    if (!expected || !equalSecret(token, expected)) {
      return json({ success: false, error: "unauthorized" }, 401);
    }

    let payload: MailPayload;
    try {
      payload = await request.json<MailPayload>();
    } catch {
      return json({ success: false, error: "invalid_json" }, 400);
    }

    if (!isValidEmail(payload?.to)) return json({ success: false, error: "invalid_recipient" }, 400);
    if (typeof payload.subject !== "string" || !payload.subject.trim()) {
      return json({ success: false, error: "invalid_subject" }, 400);
    }
    if (typeof payload.text !== "string" || typeof payload.html !== "string") {
      return json({ success: false, error: "invalid_body" }, 400);
    }

    const from = payload.from && isValidEmail(payload.from) ? payload.from : (env.ALLOWED_SENDER || "noreply@ibo-ts.com");
    const fromName = payload.fromName || "IBO-TS";

    try {
      const raw = buildMime(payload, from, fromName);
      await env.SEB.send(new EmailMessage(from, payload.to, raw));
      return json({ success: true });
    } catch (error) {
      return json({ success: false, error: String(error) }, 502);
    }
  },
};
