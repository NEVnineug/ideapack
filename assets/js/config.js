/*
 * IdeaPack — lead delivery settings.
 *
 * leadEndpoint: URL that receives every form submission as a JSON POST
 *   (Content-Type: text/plain to avoid CORS preflight). Works with
 *   Google Apps Script web apps, Make/Zapier/n8n webhooks, a CRM webhook
 *   or your own backend. Payload: { type, page, title, createdAt, utm, fields, items }.
 *
 * While leadEndpoint is empty, the form opens the visitor's mail client with a
 * prefilled message to `fallbackEmail`, so no lead is lost before the webhook
 * is connected.
 *
 * thankYouRedirect: set to true to send visitors to /dyakuyemo/ after a
 *   successful submit (handy for conversion goals in GA4 / Meta Pixel).
 */
window.IDEAPACK_CONFIG = {
  leadEndpoint: "",
  fallbackEmail: "idea.pack.odessa@gmail.com",
  thankYouRedirect: false
};
