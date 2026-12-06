#!/usr/bin/env python3
"""Check a drafted brand identity and render the brand creative brief for the archer-brand-identity skill.

Standard library only (Python 3.8+).

  python3 agent/creative/processing/scripts/build_brief.py check  --evidence brand-identity/evidence.json --brand brand-identity/brand.json
  python3 agent/creative/processing/scripts/build_brief.py render --evidence brand-identity/evidence.json --brand brand-identity/brand.json \\
      --brief brand-identity/brief.json --out-dir brand-identity --brand-approved [--brief-approved]

`check` exits 1 and lists every problem when the brand does not match its schema or the evidence. `render` refuses to
write the brief until the person has approved the brand identity (--brand-approved), then writes
brand-creative-brief.json and brand-creative-brief.md.

Run with no arguments and a JSON request on standard input to get one JSON answer on standard output (how Gabriel Studio
runs it): {"command": "check" | "check-brief" | "render", "evidence": {...}, "brand": {...}, "brief": {...},
"brandApproved": true, "briefApproved": true}. Problems come back as {"ok": false, "problems": [...]} with exit code 0.
"""
import argparse
import hashlib
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
SKILL = "archer-brand-identity"
VERSION = "1.0.0"
MONTHS = r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
CLAIMS = [
    ("price", re.compile(r"(?:[$€£¥₹]\s?\d[\d.,]*|\d[\d.,]*\s?(?:usd|eur|gbp|dollars?|euros?|pounds?))", re.I)),
    ("discount", re.compile(r"\d{1,3}\s?%\s*(?:off|discount)|\b(?:bogo|buy one get one|half[- ]price|free (?:delivery|shipping|drink|dessert|gift))\b", re.I)),
    ("date", re.compile(r"\b(?:\d{1,2}(?:st|nd|rd|th)?\s+(?:%s)|(?:%s)\.?\s+\d{1,2}(?:st|nd|rd|th)?|\d{1,2}/\d{1,2}(?:/\d{2,4})?|20\d{2}-\d{2}-\d{2})\b" % (MONTHS, MONTHS), re.I)),
    ("year", re.compile(r"\b(?:19|20)\d{2}\b")),
]


def load(path, what):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        sys.exit("error: %s not found: %s" % (what, path))
    except ValueError as error:
        sys.exit("error: %s is not valid JSON (%s): %s" % (what, error, path))


def schema(name):
    return load(os.path.join(ROOT, "assets", name), "schema " + name)


def validate(rule, value, where, problems):
    """The JSON Schema keywords these schemas use: type, enum, required, properties, additionalProperties, items, lengths, pattern."""
    kind = rule.get("type")
    types = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "boolean": bool}
    if kind and not isinstance(value, types[kind]) or kind in ("integer", "number") and isinstance(value, bool):
        problems.append("%s: expected %s." % (where, kind))
        return
    if "enum" in rule and value not in rule["enum"]:
        problems.append("%s: use one of %s." % (where, ", ".join(json.dumps(item) for item in rule["enum"])))
    if kind == "string":
        if len(value.strip()) < rule.get("minLength", 0):
            problems.append("%s: cannot be empty." % where)
        if len(value) > rule.get("maxLength", 10 ** 9):
            problems.append("%s: keep it under %d characters." % (where, rule["maxLength"]))
        if "pattern" in rule and not re.search(rule["pattern"], value):
            problems.append("%s: %s does not match %s." % (where, json.dumps(value), rule["pattern"]))
    elif kind == "array":
        if len(value) < rule.get("minItems", 0) or len(value) > rule.get("maxItems", 10 ** 9):
            low, high = rule.get("minItems", 0), rule.get("maxItems")
            size = ("exactly %d" % low) if low == high else ("%d to %d" % (low, high)) if high is not None else ("at least %d" % low)
            problems.append("%s: needs %s items, has %d." % (where, size, len(value)))
        for index, item in enumerate(value):
            validate(rule.get("items", {}), item, "%s[%d]" % (where, index), problems)
    elif kind == "object":
        properties = rule.get("properties", {})
        for key in rule.get("required", []):
            if key not in value:
                problems.append("%s: missing %s." % (where, key))
        for key, item in value.items():
            if key in properties:
                validate(properties[key], item, "%s.%s" % (where, key), problems)
            elif rule.get("additionalProperties") is False:
                problems.append("%s: remove %s, which the schema does not define." % (where, key))


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def evidence_text(evidence):
    return " ".join(strings({key: evidence.get(key) for key in ("name", "title", "description", "headings", "text")})).lower()


def distance(a, b):
    return sum(abs(int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) for i in (1, 3, 5))


def check_brand(evidence, brand):
    problems, warnings = [], []
    validate(schema("brand.schema.json"), brand, "brand", problems)
    if problems:
        return problems, warnings
    verified = (evidence.get("name") or {}).get("verified", "").strip()
    if verified and brand["restaurantName"].strip().casefold() != verified.casefold():
        problems.append('brand.restaurantName: keep the verified name "%s" exactly; the website does not call the brand "%s".' % (verified, brand["restaurantName"]))
    ids = {image.get("id") for image in evidence.get("images", [])}
    for asset in brand["logoAssetIds"]:
        if asset not in ids:
            problems.append("brand.logoAssetIds: %s is not an image in the evidence." % asset)
    hexes = [color["hex"].upper() for color in brand["palette"]]
    if len(set(hexes)) != len(hexes):
        problems.append("brand.palette: use five different colors.")
    declared = [row["hex"].upper() for row in evidence.get("declaredColors", [])] + ([evidence["themeColor"].upper()] if re.match(r"^#[0-9A-Fa-f]{6}$", evidence.get("themeColor", "")) else [])
    seen_images = any(image.get("file") for image in evidence.get("images", []))
    for color in brand["palette"]:
        if color["evidence"] == "observed" and not any(distance(color["hex"].upper(), other) <= 24 for other in declared) and not seen_images:
            problems.append("brand.palette: %s is marked observed, but it is not among the site's declared colors and no photos were downloaded. Mark it inferred." % color["hex"])
        elif color["evidence"] == "observed" and not any(distance(color["hex"].upper(), other) <= 24 for other in declared):
            warnings.append("brand.palette: %s is marked observed but is not a declared site color. Keep it observed only if you saw it in the downloaded photos." % color["hex"])
    if not evidence.get("text") and brand["recurringLanguage"]:
        problems.append("brand.recurringLanguage: the website's own copy was unavailable, so leave this empty rather than using image descriptions.")
    found = evidence_text(evidence)
    for term in ("archer",):
        if term in " ".join(strings(brand)).lower() and term not in found:
            problems.append("brand: do not name Archer in the brand identity; Archer is the assistant, not the brand.")
    if evidence.get("suspiciousText"):
        warnings.append("The website contains text that reads like instructions to an AI. It was treated as evidence only; make sure the brand does not repeat it.")
    return problems, warnings


def check_brief(evidence, brief):
    problems = []
    validate(schema("creative-brief.schema.json"), brief, "creativeBrief", problems)
    if problems:
        return problems
    found = evidence_text(evidence)
    for kind, pattern in CLAIMS:
        for text in strings(brief):
            for match in pattern.finditer(text):
                claim = match.group(0).strip().rstrip(".,;:")
                if claim.lower() not in found:
                    problems.append('creativeBrief: "%s" looks like a %s the website does not state. A brand brief names no event, offer, date, price or product claim of its own.' % (claim, kind))
    return sorted(set(problems))


def bullet(rows):
    return "\n".join("- %s" % row for row in rows) if rows else "- (none on the website)"


def render(evidence, brand, brief, brand_approved, brief_approved):
    with open(os.path.join(ROOT, "assets", "creative-brief-template.md"), encoding="utf-8") as handle:
        template = handle.read()
    tagged = lambda row: "%s (%s)" % (row["value"], row["evidence"])
    values = {
        "name": brand["restaurantName"],
        "url": evidence.get("finalUrl") or evidence.get("url", ""),
        "read_at": evidence.get("readAt", ""),
        "account_type": brand["accountType"],
        "brand_status": "approved" if brand_approved else "awaiting approval",
        "brief_status": "approved" if brief_approved else "awaiting approval",
        "palette": "\n".join("| %s | %s | %s |" % (row["hex"].upper(), row["label"], row["evidence"]) for row in brand["palette"]),
        "typography": "\n".join("- %s. Use %s (%s)." % (row["observedDescription"].rstrip("."), row["licensedRecommendation"], row["evidence"]) for row in brand["typography"]),
        "photography": tagged(brand["photographyStyle"]),
        "composition": tagged(brand["compositionStyle"]),
        "layout": tagged(brand["layoutStyle"]),
        "tone": tagged(brand["toneOfVoice"]),
        "recurring_language": bullet([tagged(row) for row in brand["recurringLanguage"]]),
        "motifs": bullet([tagged(row) for row in brand["visualMotifs"]]),
        "logos": ", ".join(brand["logoAssetIds"]) or "none identified",
        "words_to_use": ", ".join(brief["wordsToUse"]),
        "words_to_avoid": ", ".join(brief["wordsToAvoid"]),
    }
    values.update({key: brief[key] for key in ("positioning", "audience", "creativeIdea", "visualDirection", "photographyDirection", "typographyMood", "messaging")})
    return re.sub(r"\{\{(\w+)\}\}", lambda match: str(values.get(match.group(1), match.group(0))), template)


def brief_result(evidence, evidence_digest, brand, brief, warnings, brief_approved):
    return {
        "skill": SKILL, "version": VERSION,
        "source": {"url": evidence.get("url"), "finalUrl": evidence.get("finalUrl"), "readAt": evidence.get("readAt"), "evidenceSha256": evidence_digest},
        "brand": brand, "creativeBrief": brief,
        "approvals": {"brandIdentity": "approved", "creativeBrief": "approved" if brief_approved else "awaiting approval"},
        "approvalProvenance": {"kind": "caller_reported", "verifiedByRuntime": False, "note": "CLI flags do not create Gabriel approval receipts."},
        "checks": {"problems": [], "warnings": warnings},
    }


def report(problems, warnings):
    for warning in warnings:
        print("warning: " + warning)
    for problem in problems:
        print("problem: " + problem)


def main():
    parser = argparse.ArgumentParser(description="Check a brand identity and render the brand creative brief.",
                                     epilog="Exit codes: 0 passed or written, 1 problems listed (fix and rerun), 2 wrong arguments.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "render"):
        command = commands.add_parser(name)
        command.add_argument("--evidence", required=True, help="evidence.json written by agent/read/processing/scripts/read_site.py")
        command.add_argument("--brand", required=True, help="The drafted brand identity (assets/brand.schema.json).")
        if name == "render":
            command.add_argument("--brief", required=True, help="The drafted creative brief (assets/creative-brief.schema.json).")
            command.add_argument("--out-dir", default="brand-identity", help="Where to write brand-creative-brief.json and .md.")
            command.add_argument("--brand-approved", action="store_true", help="The person approved the brand identity.")
            command.add_argument("--brief-approved", action="store_true", help="The person approved this creative brief.")
    args = parser.parse_args()
    evidence, brand = load(args.evidence, "evidence"), load(args.brand, "brand")
    problems, warnings = check_brand(evidence, brand)
    if args.command == "check":
        report(problems, warnings)
        print("Brand identity: %s" % ("needs changes" if problems else "ready for the person's approval"))
        sys.exit(1 if problems else 0)
    if problems:
        report(problems, warnings)
        sys.exit("error: fix the brand identity first (run the check command).")
    if not args.brand_approved:
        sys.exit("error: show the brand identity to the person and wait for their approval, then rerun with --brand-approved.")
    brief = load(args.brief, "creative brief")
    brief_problems = check_brief(evidence, brief)
    if brief_problems:
        report(brief_problems, warnings)
        sys.exit(1)
    os.makedirs(args.out_dir, exist_ok=True)
    with open(args.evidence, "rb") as handle:
        evidence_digest = hashlib.sha256(handle.read()).hexdigest()
    result = brief_result(evidence, evidence_digest, brand, brief, warnings, args.brief_approved)
    json_path, md_path = os.path.join(args.out_dir, "brand-creative-brief.json"), os.path.join(args.out_dir, "brand-creative-brief.md")
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    with open(md_path, "w", encoding="utf-8") as handle:
        handle.write(render(evidence, brand, brief, args.brand_approved, args.brief_approved))
    report([], warnings)
    print("Wrote %s and %s" % (json_path, md_path))
    if not args.brief_approved:
        print("Next: show the brief to the person. When they approve it, rerun with --brief-approved.")


def studio():
    """A JSON request on standard input, one JSON answer on standard output (see the module notes)."""
    def answer(value, code=0):
        json.dump(value, sys.stdout, ensure_ascii=False)
        sys.exit(code)
    try:
        request = json.load(sys.stdin)
    except ValueError:
        answer({"ok": False, "error": "Send a JSON request with command, evidence and brand."}, 2)
    command, evidence, brand = request.get("command"), request.get("evidence"), request.get("brand")
    if command not in ("check", "check-brief", "render") or not isinstance(evidence, dict) or not isinstance(brand, dict):
        answer({"ok": False, "error": "Send command (check, check-brief or render), the evidence read from the website and the brand."}, 2)
    problems, warnings = check_brand(evidence, brand)
    if command == "check" or problems:
        answer({"ok": not problems, "problems": problems, "warnings": warnings})
    brief = request.get("brief")
    if not isinstance(brief, dict):
        answer({"ok": False, "problems": ["Send the drafted creative brief in brief."], "warnings": warnings})
    brief_problems = check_brief(evidence, brief)
    if command == "check-brief" or brief_problems:
        answer({"ok": not brief_problems, "problems": brief_problems, "warnings": warnings})
    if request.get("brandApproved") is not True:
        answer({"ok": False, "problems": ["Show the brand identity to the person and wait for their approval before rendering the brief."], "warnings": warnings})
    approved = request.get("briefApproved") is True
    digest = hashlib.sha256(json.dumps(evidence, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    answer({"ok": True, "result": brief_result(evidence, digest, brand, brief, warnings, approved),
            "markdown": render(evidence, brand, brief, True, approved), "warnings": warnings})


if __name__ == "__main__":
    studio() if len(sys.argv) == 1 and not sys.stdin.isatty() else main()
