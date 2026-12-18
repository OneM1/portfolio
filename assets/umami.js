/*
 * Umami Cloud analytics — one shared loader for the whole portfolio.
 *
 * ONE-TIME SETUP:
 *   1. Sign up at https://cloud.umami.is  (Hobby plan: free, 100K events/mo, 1 site).
 *   2. Add this website, e.g. yourname.github.io, and copy its Website ID.
 *   3. Replace PASTE_YOUR_WEBSITE_ID_HERE below with that ID and save.
 *
 * Until a real ID is set, this file sends nothing — no requests, no errors.
 * Every page loads this same file, so step 3 is the only edit you ever need.
 */
(function () {
  var WEBSITE_ID = '0b97c60f-ac36-47ae-bc11-5fca599b409a';

  if (!WEBSITE_ID || /PASTE_|YOUR_|CHANGE_|XXXX/i.test(WEBSITE_ID)) return;

  var s = document.createElement('script');
  s.defer = true;
  s.src = 'https://cloud.umami.is/script.js';
  s.setAttribute('data-website-id', WEBSITE_ID);
  (document.head || document.body).appendChild(s);
})();
