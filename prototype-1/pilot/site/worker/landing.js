// No script, remote assets, student data or fetches. The example is not a live result.
export const landing = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<meta name="referrer" content="no-referrer">
<meta name="color-scheme" content="light dark">
<title>DITR Tools · ChatGPT setup</title>
<link rel="icon" href="data:,">
<style>
:root{--canvas:#e4e4e4;--shell:#f0f0f0;--panel:#fcfcfc;--well:#f1f1f1;--ink:#151515;--muted:#5e5e5e;--line:#e3e3e3;--accent:#169e82;--tint:#d9f3eb;--strong:#134b3e}
@media(prefers-color-scheme:dark){
 :root{--canvas:#101012;--shell:#141416;--panel:#1b1b1e;--well:#242427;--ink:#f1f1f2;--muted:#aaaab1;--line:#313136;--tint:#183e36;--strong:#baf4e4}
}
*{box-sizing:border-box}
body{margin:0;padding:24px;background:var(--canvas);color:var(--ink);font:14px/1.55 Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;overflow-wrap:anywhere}
.workspace{max-width:1040px;margin:auto;padding:16px 32px 24px;background:var(--shell);border-radius:27px}
header,footer,.pill,.links{display:flex;align-items:center;flex-wrap:wrap;gap:10px}
header,footer{justify-content:space-between}
.pill{display:inline-flex;border-radius:99px;background:var(--panel);min-height:44px;padding:6px 16px}
.brand{padding-left:6px;font-size:15px}
.mark{display:grid;grid-template-columns:1fr 1fr;width:33px;height:33px;padding:7px;gap:3px;border-radius:50%;background:#141414;transform:rotate(28deg)}
.mark i{background:var(--accent);border-radius:12px 12px 0 12px}
.mark i:nth-child(2){background:#ef6554;transform:rotate(90deg)}
.mark i:nth-child(3){background:#e9b842;transform:rotate(-90deg)}
.mark i:last-child{background:#9056ed;transform:rotate(180deg)}
.status{font-size:13px}.status:before{content:"";width:8px;height:8px;border-radius:50%;background:var(--accent)}
h1,h2,p,blockquote,dl,dd{margin:0}
h1,h2,strong{font-weight:600}
h1{font-size:clamp(28px,3.1vw,37px);line-height:1.15;letter-spacing:-.04em;margin:28px 0 8px}
h2{font-size:18px;line-height:1.35;letter-spacing:-.02em;margin-bottom:13px}
p,dd,footer{color:var(--muted)}
.grid{display:grid;gap:17px;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);margin:22px 0 17px}
section{background:var(--panel);border-radius:18px;padding:22px}
ol{margin:0 0 14px;padding-left:21px}
li{padding-left:4px;margin-bottom:10px}
li::marker{font-weight:600}
blockquote{font-size:17px;line-height:1.4;letter-spacing:-.01em;background:var(--well);border-radius:13px;margin:10px 0 14px;padding:16px;user-select:all;-webkit-user-select:all}
a{color:inherit;text-underline-offset:3px;display:inline-flex;align-items:center;min-height:44px}
a:focus-visible{outline:3px solid var(--accent);outline-offset:4px}
a:hover{text-decoration-thickness:2px}
.action{background:var(--ink);color:var(--panel);text-decoration:none;font-weight:600}
.action:hover{text-decoration:underline}
.sample{background:var(--tint);color:var(--strong);padding:16px;border-radius:13px}
.sample span,.sample strong{display:block}
.sample strong{font-size:30px;font-variant-numeric:tabular-nums;letter-spacing:-.04em;line-height:1.3}
dt{font-weight:600;margin-top:15px}
dd{margin-top:3px}
dt+dd+dt{border-top:1px solid var(--line);padding-top:13px}
footer{font-size:13px}.links{gap:16px;color:var(--ink)}
@media(max-width:750px){
 body{padding:10px}.workspace{padding:14px;border-radius:21px}.grid{grid-template-columns:minmax(0,1fr);gap:13px}section{padding:17px}h1{margin-top:22px}
 footer{gap:2px}.links{column-gap:14px;row-gap:0}.status{padding:6px 11px}
}
</style>
</head>
<body>
<div class="workspace">
<header>
 <strong class="pill brand"><span class="mark" aria-hidden="true"><i></i><i></i><i></i><i></i></span>DITR Tools</strong>
 <span class="pill status">Read-only demo</span>
</header>
<main>
 <h1>Check a fee balance in ChatGPT</h1>
 <p>DITR supplies sample records. ChatGPT answers your question. This page is a setup guide, not a chat.</p>
 <div class="grid">
  <section aria-labelledby="setup">
   <h2 id="setup">Try one lookup</h2>
   <ol>
    <li>After private publication, open the DITR Tools plugin card in ChatGPT. Choose <strong>Install</strong> or <strong>Connect</strong> if prompted. Opening this page alone does not connect the plugin.</li>
    <li>Start a new chat, type <strong>@</strong> and select <strong>DITR Tools</strong>. Paste this question:
     <blockquote>How much is still due on sample enrollment 1?</blockquote>
    </li>
    <li>Check that ChatGPT used DITR Tools before comparing the result with the sample balance.</li>
   </ol>
   <a class="pill action" href="https://chatgpt.com/" target="_blank" rel="noopener noreferrer">Open ChatGPT <span aria-hidden="true">↗</span><span style="position:absolute;clip-path:inset(50%)"> (opens in a new tab)</span></a>
  </section>
  <section aria-labelledby="scope">
   <h2 id="scope">What to expect</h2>
   <div class="sample"><span>Enrollment 1 · Example balance due</span><strong>₹12,000</strong></div>
   <dl>
    <dt>Sample data only</dt>
    <dd>Check balances, course counts, expenses, follow-ups and ad reports, or request a sample reply brief.</dd>
    <dt>No live actions</dt>
    <dd>The tools cannot change records, verify payments, run Meta ads or send WhatsApp messages. Leave real student details and receipts out of this demo.</dd>
   </dl>
  </section>
 </div>
</main>
<footer>
 <span>DITR Flow · Prototype 1</span>
 <nav class="links" aria-label="Setup guides">
  <a href="https://help.openai.com/en/articles/20001547-hosting-a-plugin-with-chatgpt-sites">Plugin setup</a>
  <a href="https://github.com/preetbansal99/Ditr-workflow/blob/prototype-1/prototype-1/CHATGPT.md">Tool reference</a>
  <a href="https://github.com/preetbansal99/Ditr-workflow/blob/prototype-1/prototype-1/WHATSAPP.md">WhatsApp guide</a>
 </nav>
</footer>
</div>
</body>
</html>`;
