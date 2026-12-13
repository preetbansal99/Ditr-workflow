"""Convert one synthetic Instant Form export to a DITR Leads preview CSV.

Offline adapter only. No database access, provider calls, or message sends.
Use invented records only: stable IDs are pseudonymous, not anonymous.
"""
import argparse
import csv
import hashlib
import io
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

FIELDS = ("source", "external_id", "name", "course", "permission", "received_on", "campaign_id")
IST = timezone(timedelta(hours=5, minutes=30))
MAX_BYTES = 2_000_000
MAX_ROWS = 100  # Match solo_demo.leads preview, not an automatic batch splitter.


class IntakeError(ValueError):
    """Operator-safe messages; never include input cells, paths or raw headers."""


def _identifier(value, kind):
    # Preserve leading zeroes. Never repair spreadsheet-rounded identifiers.
    prefix = {"lead": "l", "campaign": "c|cmp", "form": "f"}[kind]
    match = re.fullmatch(rf"(?:(?:{prefix}):)?([0-9]{{1,58}})", value.strip())
    if not match or not match[1].strip("0"):
        raise IntakeError(f"Invalid {kind} ID. Use original text IDs, not spreadsheet numbers.")
    return prefix[0] + ":" + match[1]


def _received_on(value):
    value = value.strip()
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}:[0-9]{2}"
                    r"(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:?[0-5][0-9])", value):
        try:
            stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if stamp <= datetime.now(IST):
                return stamp.astimezone(IST).date().isoformat()
        except (ValueError, OverflowError):
            pass
    raise IntakeError("Check created_time: use an ISO timestamp with offset, not in the future.")


def _permission_map(column, allow, opt_out):
    if column is allow is opt_out is None:
        return None
    # A phone number, form submission or generic marketing permission isn't
    # WhatsApp consent. Require an explicit, reviewed channel-specific field.
    if not re.fullmatch(r"(?:ditr_)?whatsapp_(?:consent|opt_in|permission)", column or ""):
        raise IntakeError("Select a reviewed WhatsApp consent field or omit all permission options.")
    if (not allow or not opt_out
            or allow.casefold() not in {"yes", "allowed", "opt_in", "opted_in", "true", "1"}
            or opt_out.casefold() not in {"no", "opted_out", "opt_out", "false", "0"}):
        raise IntakeError("Map reviewed affirmative and negative codes explicitly, for example YES and NO.")
    return {allow: "allowed", opt_out: "opted_out", "": "unknown"}


def _reader(data):
    if len(data) > MAX_BYTES:
        raise IntakeError("Use an export up to 2 MB.")
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        text = data.decode(encoding)
    except UnicodeError:
        raise IntakeError("Use UTF-8 or UTF-16 with a byte-order mark.") from None
    if not text.strip() or "\x00" in text:
        raise IntakeError("Use a nonempty, correctly encoded export.")
    first = text.splitlines()[0]
    delimiter = "\t" if "\t" in first else ","
    return csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)


def convert(data, *, form_id, course, consent_column=None, allow_value=None, opt_out_value=None):
    """Validate the whole batch before emitting anything; owner reviews separately."""
    expected_form = _identifier(form_id, "form")
    if not re.fullmatch(r"Course [A-Za-z0-9][A-Za-z0-9 _-]{0,32}", course) or re.search(r"\d{7}", course):
        raise IntakeError("Use a short fictional course code such as Course A.")
    mapping = _permission_map(consent_column, allow_value, opt_out_value)
    reader = _reader(data)
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(FIELDS)
    seen = {}
    count = 0
    try:
        header = [key.strip().casefold() for key in next(reader, [])]
        if not all(header) or len(set(header)) != len(header):
            raise IntakeError("Blank or duplicate heading. Check the export.")
        aliases = {"id", "lead_id"}.intersection(header)
        if len(aliases) != 1 or not {"created_time", "campaign_id", "form_id"}.issubset(header):
            raise IntakeError("Expected id or lead_id (one only), created_time, campaign_id and form_id.")
        if mapping and consent_column not in header:
            raise IntakeError("The selected permission field is missing.")
        lead_key = aliases.pop()
        # Do not copy any contact, ad copy or free-text fields into the output.
        selected = [lead_key, "created_time", "campaign_id", "form_id"]
        if mapping:
            selected.append(consent_column)
        indices = {key: header.index(key) for key in selected}
        for cells in reader:
            if not cells:
                continue
            count += 1
            if count > MAX_ROWS:
                raise IntakeError("Split the sample into groups of up to 100 rows.")
            if len(cells) != len(header):
                raise IntakeError("Column count does not match the headings.")
            row = {key: cells[index] for key, index in indices.items()}
            if _identifier(row["form_id"], "form") != expected_form:
                raise IntakeError("Wrong form. Stage one form and course per batch.")
            external_id = _identifier(row[lead_key], "lead")
            campaign = _identifier(row["campaign_id"], "campaign")
            received = _received_on(row["created_time"])
            permission = "unknown"
            if mapping:
                answer = row[consent_column]
                if answer not in mapping:
                    raise IntakeError("Unmapped permission answer. Review the source; do not infer consent.")
                permission = mapping[answer]
            identity = (campaign, received)
            if seen.setdefault(external_id, identity) != identity:
                raise IntakeError("Conflicting campaign or day for one lead ID.")
            # Keep duplicate rows: Leads preview shows conflicts and handles
            # opt-out precedence across the batch and previously imported IDs.
            code = hashlib.sha256(external_id.encode("ascii")).hexdigest()
            label = f"Learner {code[:5]}-{code[5:10]}"
            writer.writerow(("meta", external_id, label, course, permission, received, campaign))
    except csv.Error:
        raise IntakeError(f"Line {reader.line_num}: check CSV quoting or field length.") from None
    except IntakeError as exc:
        raise IntakeError(f"Line {reader.line_num}: {exc}") from None
    if not count:
        raise IntakeError("Add at least one synthetic lead.")
    return output.getvalue()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("export", type=Path, help="Synthetic CSV or tab-separated sample")
    parser.add_argument("--form-id", required=True, help="Expected form ID (one per batch)")
    parser.add_argument("--course", required=True, help="Fixed fictional label, e.g. Course A")
    parser.add_argument("--consent-column", help="Reviewed channel-specific field, e.g. ditr_whatsapp_consent")
    parser.add_argument("--allow-value", help="Exact explicit opt-in code, e.g. YES")
    parser.add_argument("--opt-out-value", help="Exact opt-out code, e.g. NO")
    parser.add_argument("--out", type=Path, help="Create a new owner-only CSV instead of printing it")
    args = vars(parser.parse_args(argv))
    source, target = args.pop("export"), args.pop("out")
    try:
        with source.open("rb") as stream:
            result = convert(stream.read(MAX_BYTES + 1), **args)
        if target is None:
            sys.stdout.write(result)
        else:
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
                stream.write(result)
    except IntakeError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except OSError:
        print("Cannot read sample or create output. Choose a new, writable output path.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
