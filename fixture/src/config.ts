const env = process.env;

export const config = {
  dbPath: env.BIHIN_DB || "./data/db.json",
  slackWebhookUrl: env.SLACK_WEBHOOK_URL || "",
  slackChannel: env.SLACK_CHANNEL || "#機材",
  remindHour: Number(env.REMIND_HOUR) || 9,
  // 1人が同時に借りられる数
  maxActiveLoans: Number(env.MAX_ACTIVE_LOANS) || 3,
};
