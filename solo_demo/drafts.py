"""One private, editable scratchpad. No inbox, AI call, send queue or send status."""

from dataclasses import dataclass
from html import escape


@dataclass(frozen=True)
class Topic:
    label: str
    facts: str
    en: str
    hinglish: str


# This is a versioned *fictional* FAQ, not a lookup of negotiated student fees.
# Only these constants and the language allowlist can enter the copyable brief.
SOURCE = "Course A • Fictional admissions FAQ v1 • 13 Dec 2026"
LANGUAGES = {"en": "English", "hinglish": "Hinglish (Roman script)"}
TOPICS = {
    "fees": Topic(
        "Course fee",
        "The listed Course A fee is ₹12,000. This is not a personal balance.",
        "Hi! The listed fee for Course A is ₹12,000. Would you like to know about payment options?",
        "Hi! Course A ki listed fee ₹12,000 hai. Kya aap payment options ke baare mein bhi jaanna chahenge?",
    ),
    "instalments": Topic(
        "Instalments and discounts",
        "The listed Course A fee is ₹12,000. Instalments and discounts are unconfirmed.",
        "Course A is listed at ₹12,000. I’ll need to check whether instalments or a discount are available.",
        "Course A ki listed fee ₹12,000 hai. Instalments ya discount available hain ya nahi, ye abhi confirm karna hoga.",
    ),
    "schedule": Topic(
        "Batch timings",
        "Start dates and weekend availability for Course A are unconfirmed.",
        "I don’t have confirmed timings for Course A yet. Would weekdays or weekends suit you better?",
        "Course A ki timings abhi confirm nahi hain. Aapko weekdays suit karenge ya weekends?",
    ),
    "admission": Topic(
        "Admissions and deadlines",
        "Course A eligibility, deadlines and seat availability are unconfirmed.",
        "I’ll need to check the entry requirements and deadlines for Course A. Which intake are you considering?",
        "Course A ki eligibility aur deadline check karni hogi. Aap kis intake ke liye soch rahe hain?",
    ),
    "callback": Topic(
        "Callback preference",
        "Ask whether a callback about Course A is wanted. No call has been scheduled.",
        "Would you prefer to discuss Course A here or by phone? If a call works better, what time suits you?",
        "Course A ke baare mein yahin baat karna pasand karenge ya call par? Call ke liye kaunsa time sahi rahega?",
    ),
    "followup": Topic(
        "Gentle follow-up",
        "Ask if the person still wants help with Course A. No deadline or offers are confirmed.",
        "Hi! Do you still have questions about Course A? If you’d rather not receive follow-ups, just let me know.",
        "Hi! Course A ke baare mein koi sawaal baaki hai? Agar aapko aur follow-ups nahi chahiye, bas bata dijiye.",
    ),
}
MAX_BODY = 1200


def init(db):
    # Leads is initialized first by app.init. The single row also gives edits a
    # monotonically increasing version across clears and new drafts.
    db.execute("""CREATE TABLE IF NOT EXISTS reply_drafts (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        version INTEGER NOT NULL DEFAULT 0,
        lead_id INTEGER REFERENCES leads(id),
        topic TEXT,
        language TEXT,
        body TEXT CHECK (length(body) BETWEEN 1 AND 1200)
    )""")
    db.execute("INSERT OR IGNORE INTO reply_drafts(id) VALUES (1)")


def _eligible(db):
    return {str(row["id"]): row["name"] for row in db.execute(
        """SELECT id, name FROM leads WHERE course = 'Course A'
        AND permission = 'allowed' AND status IN ('new','qualified','contacted')
        ORDER BY id""")}


def _brief(topic, language):
    spec = TOPICS[topic]
    return (
        f"Write one short, friendly reply in {LANGUAGES[language]} for a fictional exercise. "
        f"Topic: {spec.label}. Source: {SOURCE}. Use only this guidance: {spec.facts} "
        "Leave unknowns unconfirmed. Do not add promises, urgency, payment instructions, "
        "personal details or requests for documents. Return draft text only."
    )


def post(db, form):
    row = db.execute("SELECT * FROM reply_drafts WHERE id=1").fetchone()
    action = form.get("action")
    if action != "prepare" or "version" in form:
        if form.get("version") != str(row["version"]):
            raise ValueError("This draft changed. Reload before editing.")
    if action == "prepare":
        topic, language, selected = form.get("topic"), form.get("language"), form.get("lead_id", "")
        if topic not in TOPICS or language not in LANGUAGES:
            raise ValueError("Choose a listed topic and language.")
        if selected and selected not in _eligible(db):
            raise ValueError("This enquiry is not eligible. Review contact permission in Leads.")
        lead = int(selected) if selected else None
        body = TOPICS[topic].en if language == "en" else TOPICS[topic].hinglish
        message = "Template ready for review. Nothing sent."
    elif action == "save" and row["topic"]:
        topic, language, lead = row["topic"], row["language"], row["lead_id"]
        if lead is not None and str(lead) not in _eligible(db):
            raise ValueError("Contact permission or enquiry status changed. Clear this draft.")
        body = form.get("body", "").strip()
        if not body or len(body) > MAX_BODY or "\0" in body:
            raise ValueError(f"Enter a draft between 1 and {MAX_BODY} characters.")
        message = "Saved privately. No message sent or lead status changed."
    elif action == "clear":
        topic = language = lead = body = None
        message = "Draft cleared."
    else:
        raise ValueError("Choose an available draft action.")
    updated = db.execute(
        """UPDATE reply_drafts SET version=version+1, topic=?, language=?, lead_id=?, body=?
           WHERE id=1 AND version=?""", (topic, language, lead, body, row["version"]))
    if not updated.rowcount:
        raise ValueError("This draft changed. Reload before editing.")
    return message


def _options(items, selected):
    return "".join(
        f'<option value="{escape(key)}"{" selected" if key == selected else ""}>{escape(value)}</option>'
        for key, value in items.items()
    )


def render(db):
    row = db.execute("SELECT * FROM reply_drafts WHERE id=1").fetchone()
    version = f'<input type="hidden" name="version" value="{int(row["version"])}">'
    leads = _eligible(db)
    lead_id = str(row["lead_id"]) if row["lead_id"] is not None else ""
    topic, language = row["topic"], row["language"]
    choices = {"": "Generic FAQ, no recipient"}
    choices.update({key: f"#{key} · {name}" for key, name in leads.items()})
    topics = {key: spec.label for key, spec in TOPICS.items()}
    header = f"""
      <h1>Reply drafts</h1>
      <p class="intro">Use a template, edit it and copy it yourself. No AI or inbox is connected.</p>
      <section>
        <h2>Course A</h2>
        <form method="post" action="/drafts">
          <input type="hidden" name="action" value="prepare">{version}
          <label>Enquiry<select name="lead_id">{_options(choices, lead_id)}</select></label>
          <label>Topic<select name="topic">{_options(topics, topic)}</select></label>
          <label>Language<select name="language">{_options(LANGUAGES, language)}</select></label>
          <button type="submit">{"Replace draft" if topic else "Prepare draft"}</button>
        </form>
        <p class="intro">Only open Course A enquiries with permission appear here.
          <a href="/leads">Review leads</a>. This scratchpad holds one draft at a time.</p>
      </section>"""
    if not topic:
        return header + f"""<section><h2>Approved demo facts</h2><p>{escape(SOURCE)}</p>
          <ul>{''.join(f'<li>{escape(spec.facts)}</li>' for spec in TOPICS.values())}</ul></section>"""
    clear = f"""<form method="post" action="/drafts">
        <input type="hidden" name="action" value="clear">{version}
        <button type="submit">Clear draft</button></form>"""
    if lead_id and lead_id not in leads:
        return header + f"""<section><h2>Draft withheld</h2>
          <p>This enquiry no longer qualifies for follow-up. Check its current status and permission in Leads.</p>
          {clear}</section>"""
    spec = TOPICS[topic]
    return header + f"""
      <section>
        <h2>{escape(spec.label)} · {escape(choices[lead_id])}</h2>
        <p><strong>Check against:</strong> {escape(spec.facts)}</p>
        <p class="intro">{escape(SOURCE)}. Only the source facts are approved for this demo.</p>
        <form method="post" action="/drafts">
          <input type="hidden" name="action" value="save">{version}
          <label for="reply-body">Your draft · fictional details only</label>
          <div><textarea id="reply-body" name="body" rows="5" cols="75" maxlength="{MAX_BODY}" required>{escape(row["body"])}</textarea></div>
          <p>Check the wording and permission before copying. Copying does not send or log a contact.</p>
          <button type="submit">Save draft</button>
          <button type="button" data-copy="reply-body">Copy reply</button>
        </form>
        <p class="intro">You can also select and copy the text manually.</p>
        {clear}
      </section>
      <section><details><summary>Optional: draft with a model manually</summary>
        <p>This brief uses only the selected topic, language and fictional facts. It excludes the lead and your edits.
        Never add personal details, chat history or receipts.</p>
        <label for="draft-brief">Generic brief</label>
        <div><textarea id="draft-brief" rows="6" cols="75" readonly>{escape(_brief(topic, language))}</textarea></div>
        <button type="button" data-copy="draft-brief">Copy draft brief</button>
        <p>Use an approved model separately. Paste the result into your draft and verify every claim.</p>
      </details></section>"""
