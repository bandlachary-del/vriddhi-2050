export const code = async (inputs) => {
  const payload = inputs.body || {};
  const headers = inputs.headers || {};

  const expectedSecret = inputs.expected_secret || "";
  const receivedSecret = headers["x-vriddhi-secret"] || headers["X-Vriddhi-Secret"] || "";
  if (expectedSecret && receivedSecret !== expectedSecret) {
    return { allowed: false, reason: "unauthorized_secret" };
  }

  const eventId = payload.event_id || payload.lead_id || `${payload.company || "lead"}-${payload.audited_at || Date.now()}`;
  const safeMode = payload.safe_mode !== false;
  const targetWhatsapp = safeMode ? "918121921246" : (payload.phone_e164 || "918121921246");
  const targetEmail = safeMode ? "bandlachary@gmail.com" : (payload.email || "bandlachary@gmail.com");

  const primary = payload.primary || payload;
  const region = primary.region || "India";
  const vertical = primary.vertical || "General";

  return {
    allowed: true,
    event_id: eventId,
    timestamp: payload.audited_at || new Date().toISOString(),
    safe_mode: safeMode,
    region,
    vertical,
    company: primary.company || "Unknown",
    website: primary.website || "",
    score: primary.score ?? 0,
    website_standard: primary.website_standard || "partial",
    leaks: Array.isArray(primary.leaks) ? primary.leaks : [],
    target_whatsapp: targetWhatsapp,
    target_email: targetEmail,
    next_step: (primary.score ?? 0) < 60 ? "send_scorecard_urgent" : "send_scorecard_growth"
  };
};
