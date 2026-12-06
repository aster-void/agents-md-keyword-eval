import { config } from "./config.ts";

export async function notifySlack(text: string): Promise<void> {
  if (!config.slackWebhookUrl) {
    console.log(`[slack disabled] ${text}`);
    return;
  }
  const res = await fetch(config.slackWebhookUrl, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ channel: config.slackChannel, text }),
  });
  if (!res.ok) console.error(`slack: ${res.status} ${await res.text()}`);
}
