/**
 * Cloudflare Worker: Transactional Email Sender for IBO-TS
 *
 * Uses native Cloudflare `send_email` binding (`cloudflare:email`).
 * Requires EMAIL_API_TOKEN secret configured in Worker environment.
 */
import { EmailMessage } from "cloudflare:email";

function buildMimeMessage({ to, from, fromName, subject, text, html }) {
  const boundary = "----=_Part_" + Date.now().toString(36) + "_" + Math.random().toString(36).slice(2, 10);
  const senderHeader = fromName ? `"${fromName}" <${from}>` : from;

  let body = "";
  body += `From: ${senderHeader}\r\n`;
  body += `To: ${to}\r\n`;
  body += `Subject: =?UTF-8?B?${btoa(unescape(encodeURIComponent(subject)))}?=\r\n`;
  body += `MIME-Version: 1.0\r\n`;
  body += `Content-Type: multipart/alternative; boundary="${boundary}"\r\n\r\n`;

  if (text) {
    body += `--${boundary}\r\n`;
    body += `Content-Type: text/plain; charset=UTF-8\r\n`;
    body += `Content-Transfer-Encoding: base64\r\n\r\n`;
    body += btoa(unescape(encodeURIComponent(text))) + "\r\n\r\n";
  }

  if (html) {
    body += `--${boundary}\r\n`;
    body += `Content-Type: text/html; charset=UTF-8\r\n`;
    body += `Content-Transfer-Encoding: base64\r\n\r\n`;
    body += btoa(unescape(encodeURIComponent(html))) + "\r\n\r\n";
  }

  body += `--${boundary}--\r\n`;
  return body;
}

export default {
  async fetch(request, env) {
    if (request.method !== "POST") {
      return new Response(JSON.stringify({ error: "Method not allowed" }), {
        status: 405,
        headers: { "Content-Type": "application/json" },
      });
    }

    // Security check: Bearer token authentication
    const authHeader = request.headers.get("Authorization");
    const expectedToken = env.EMAIL_API_TOKEN;
    if (!expectedToken || authHeader !== `Bearer ${expectedToken}`) {
      return new Response(JSON.stringify({ success: false, error: "Unauthorized" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    }

    try {
      const payload = await request.json();
      const {
        to,
        subject,
        text,
        html,
        from = env.DEFAULT_FROM || "noreply@ibo-ts.com",
        fromName = env.DEFAULT_FROM_NAME || "IBO-TS",
      } = payload;

      if (!to || !subject || (!text && !html)) {
        return new Response(JSON.stringify({ success: false, error: "Missing required fields" }), {
          status: 400,
          headers: { "Content-Type": "application/json" },
        });
      }

      if (!env.SEB) {
        return new Response(JSON.stringify({ success: false, error: "Send Email binding (SEB) is not bound" }), {
          status: 500,
          headers: { "Content-Type": "application/json" },
        });
      }

      const mimeRaw = buildMimeMessage({ to, from, fromName, subject, text, html });
      const email = new EmailMessage(from, to, mimeRaw);

      await env.SEB.send(email);

      return new Response(JSON.stringify({ success: true, to, subject }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    } catch (err) {
      return new Response(JSON.stringify({ success: false, error: err.message || String(err) }), {
        status: 500,
        headers: { "Content-Type": "application/json" },
      });
    }
  },
};

