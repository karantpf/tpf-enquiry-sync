#!/usr/bin/env python3
"""Render approved TPF email HTML from sourced listing data and audience copy.

No model/API calls or email sends occur here. All authored marketing links,
Zoho tokens, escaping and fixed approved sections are renderer-controlled.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, quote, urlsplit, urlunsplit


ROOT = Path(__file__).resolve().parents[1]
TPF_ORIGIN = "https://www.thepropertyfactory.co.nz"
CID = "${Contacts.Contact Id}"
UNSUBSCRIBE = "${Unsubscribe.Default}"
TOKENS = {CID, UNSUBSCRIBE, "${Contacts.First Name}", "${userSignature}"}
PLACEMENTS = {"header-logo", "hero-image", "hero-cta", "escape-hatch", "quiz-cta", "support-image-1", "support-image-2"}
BANNED = (
    "you pay us nothing. the developer pays us, only if you buy.",
    "investment capacity report",
    "property affordability calculator",
    "think of us like a mortgage broker",
)
COPY_KEYS = (
    "subject", "preheader", "intro", "section_one_title", "section_two_title",
)
PARAGRAPH_STYLE = "color:#45566f;font-size:15px;line-height:24px;"
FINANCIAL_CLAIM_RE = re.compile(r"\$\s*\d[\d,]*(?:\.\d+)?(?:[kKmM])?|\d+(?:\.\d+)?\s*%")
FONT_FAMILY = "Arial,Helvetica,sans-serif"
FONT_TAG_RE = re.compile(r"<(?:body|table|td|th|p|h[1-6]|a|span|div|strong|b|em|i|li|ul|ol|font|img)\b[^>]*>", re.I)
FONT_STYLE_RE = re.compile(r'''\sstyle\s*=\s*(["'])(.*?)\1''', re.I | re.S)


def inline_arial(document: str) -> str:
    """Keep Zoho's outer Verdana wrappers from determining the message font."""
    def apply(match: re.Match) -> str:
        tag = match.group(0)
        style = FONT_STYLE_RE.search(tag)
        declaration = f"font-family:{FONT_FAMILY}!important;"
        if style:
            existing = re.sub(r"font-family\s*:[^;]*;?", "", style.group(2), flags=re.I).strip()
            tag = tag[:style.start(2)] + declaration + existing + tag[style.end(2):]
        else:
            ending = "/>" if tag.endswith("/>") else ">"
            tag = tag[:-len(ending)] + f' style="{declaration}"' + ending
        if re.match(r"<font\b", tag, re.I):
            tag = re.sub(r'''(\sface\s*=\s*)(["']).*?\2''', r'\1"Arial"', tag, flags=re.I)
        return tag
    return FONT_TAG_RE.sub(apply, document)


class RenderError(ValueError):
    pass


def text(value: object, label: str, *, required: bool = False) -> str:
    if value is None:
        value = ""
    if not isinstance(value, (str, int, float)) or isinstance(value, bool):
        raise RenderError(f"{label} must be plain text")
    value = str(value).strip()
    if required and not value:
        raise RenderError(f"Missing required field: {label}")
    if "${" in value or "[[TPF:" in value:
        raise RenderError(f"{label} must not supply template/merge tokens")
    return value


def safe_url(value: object, label: str) -> str:
    value = text(value, label, required=True)
    parts = urlsplit(value)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise RenderError(f"{label} must be an HTTPS URL without credentials")
    if "@" in value or re.search(r"(?:^|[?&])(?:email|e-mail)=", value, re.I):
        raise RenderError(f"{label} must not contain an email address")
    return value


def canonical_listing(data: dict) -> tuple[str, str]:
    value = safe_url(data.get("source_url"), "source_url")
    parts = urlsplit(value)
    if parts.hostname not in {"www.thepropertyfactory.co.nz", "thepropertyfactory.co.nz"}:
        raise RenderError("source_url must identify a TPF listing")
    match = re.fullmatch(r"/property/([a-z0-9]+(?:-[a-z0-9]+)*)/?", parts.path)
    if not match:
        raise RenderError("source_url must be an exact /property/<slug> listing")
    slug = match.group(1)
    if data.get("slug") and data["slug"] != slug:
        raise RenderError("slug and source_url do not match")
    return f"{TPF_ORIGIN}/property/{slug}", slug


def tracked_url(base: str, campaign: str, slug: str, placement: str) -> str:
    parts = urlsplit(base)
    if parts.query:
        raise RenderError("Tracking bases must not already contain query parameters")
    values = (
        ("utm_source", "zoho"), ("utm_medium", "email"),
        ("utm_campaign", campaign), ("utm_content", placement),
        ("pf_prop", slug),
    )
    query = "&".join(f"{key}={quote(value, safe='')}" for key, value in values)
    # Preserve the exact Zoho macro. URL-encoding it prevents Zoho merging it.
    query += "&pf_cid=" + CID
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))


def paragraphs(values: object, label: str) -> str:
    if not isinstance(values, list) or not 1 <= len(values) <= 3:
        raise RenderError(f"{label} must contain one to three plain-text paragraphs")
    result = []
    for index, value in enumerate(values):
        value = text(value, f"{label}[{index}]", required=True)
        margin = "0 0 12px" if index + 1 < len(values) else "0"
        result.append(f'<p class="copy" style="margin:{margin};{PARAGRAPH_STYLE}">{escape(value)}</p>')
    return "\n      ".join(result)


def validate_copy(copy: dict, data: dict, metrics: list[dict], audience: str) -> None:
    if not isinstance(copy, dict):
        raise RenderError(f"Missing {audience} copy object")
    for key in COPY_KEYS:
        text(copy.get(key), f"{audience}.{key}", required=True)
    if "\n" in copy["subject"] or len(copy["subject"]) > 150:
        raise RenderError(f"{audience} subject must be one line, at most 150 characters")
    if len(copy["preheader"]) > 250:
        raise RenderError(f"{audience} preheader is too long")
    for key in ("section_one_paragraphs", "section_two_paragraphs"):
        paragraphs(copy.get(key), f"{audience}.{key}")
    variable_text = " ".join(
        str(value) for value in copy.values() if isinstance(value, str)
    ) + " " + " ".join(
        str(p) for key in ("section_one_paragraphs", "section_two_paragraphs")
        for p in copy[key]
    )
    if any(phrase in variable_text.lower() for phrase in BANNED):
        raise RenderError(f"{audience} copy contains a prohibited phrase")
    if not data.get("inventory_reconciled") and re.search(
        r"\b\d+\s+(?:(?:new|remaining|available|currently|still)\s+)*(?:homes|available|remaining)\b",
        variable_text, re.I,
    ):
        raise RenderError("Do not use total/available counts without inventory_reconciled=true")
    # Financial numeric claims must be present in the sourced price/metrics,
    # never calculated or invented by copy generation.
    normalize = lambda value: re.sub(r"[,\s]", "", value).lower()
    allowed_text = str(data.get("price_display", ""))
    if audience == "investor":
        allowed_text += " " + " ".join(m["value"] for m in metrics)
    # Compare whole claims, never substrings: $415 must not match $415,000.
    # Retain $/% markers and decimal points so currency, percent and magnitudes
    # cannot be confused. Owner copy can quote the price but no investor metrics.
    allowed = {normalize(value) for value in FINANCIAL_CLAIM_RE.findall(allowed_text)}
    for claim in FINANCIAL_CLAIM_RE.findall(variable_text):
        if normalize(claim) not in allowed:
            raise RenderError(f"Unsupported financial numeric claim in {audience} copy: {claim}")


def sourced_metrics(data: dict, warnings: list[str]) -> list[dict]:
    conflicts = data.get("financial_conflicts") or []
    if not isinstance(conflicts, list):
        raise RenderError("financial_conflicts must be an array")
    if conflicts:
        warnings.append(
            "Conflicting published financial figures require reconciliation; omitted all investment metrics, including cashflow."
        )
        return []
    items = data.get("metrics") or []
    if not isinstance(items, list):
        raise RenderError("metrics must be an array")
    result = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise RenderError("Every metric must be an object")
        label = text(item.get("label"), f"metrics[{index}].label")
        value = text(item.get("value"), f"metrics[{index}].value")
        if not label or not value or not item.get("source_url"):
            warnings.append(f"Omitted incomplete investment metric {index + 1}.")
            continue
        source = safe_url(item["source_url"], f"metrics[{index}].source_url")
        if "growth" in label.lower() and not re.search(r"histor|average|\b\d+\s*year", label, re.I):
            warnings.append("Omitted a capital-growth figure without an explicit historical period.")
            continue
        result.append({"label": label, "value": value, "source_url": source})
    return result


def investment_panel(metrics: list[dict]) -> str:
    if metrics:
        rows = "".join(
            '<tr><td class="copy" style="padding:8px 0;color:#45566f;font-size:14px;line-height:22px;">'
            + escape(metric["label"]) + '</td><td align="right" class="ink" style="padding:8px 0 8px 14px;'
            'color:#0f234d;font-size:17px;line-height:24px;font-weight:700;">'
            + escape(metric["value"]) + "</td></tr>"
            for metric in metrics
        )
        body = (
            '<h2 class="ink" style="margin:0 0 12px;color:#0f234d;font-size:20px;line-height:27px;">Published investment figures</h2>'
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;">'
            + rows + '</table><p class="muted" style="margin:12px 0 0;color:#5b6a81;font-size:11px;line-height:17px;">'
            'Indicative published figures. Check the current rental appraisal and underlying assumptions.</p>'
        )
    else:
        body = (
            '<h2 class="ink" style="margin:0 0 10px;color:#0f234d;font-size:20px;line-height:27px;">Get the investment details.</h2>'
            '<p class="copy" style="margin:0;color:#45566f;font-size:15px;line-height:24px;">'
            'Ask for the current rental appraisal and investment figures.</p>'
        )
    return (
        '<tr><td class="pad paper" bgcolor="#ffffff" style="padding:24px 32px 0;background-color:#ffffff;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" class="proof-panel" '
        'bgcolor="#f0f4f9" style="width:100%;background-color:#f0f4f9;border-radius:12px;">'
        '<tr><td style="padding:20px;">' + body + '</td></tr></table></td></tr>'
    )


class EmailParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.anchors = []
        self.images = []
        self.forbidden_tags = []
        self.bad_tables = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.anchors.append(attrs.get("href", ""))
        elif tag == "img":
            self.images.append(attrs)
        elif tag in {"script", "iframe", "form"}:
            self.forbidden_tags.append(tag)
        elif tag == "table" and attrs.get("role") != "presentation":
            self.bad_tables.append(attrs)


def validate_html(document: str, slug: str, campaign: str) -> dict:
    if re.search(r"\[\[TPF:[^\]]+\]\]", document):
        raise RenderError("Unresolved renderer placeholders remain")
    if set(re.findall(r"\$\{[^}]+\}", document)) != TOKENS:
        raise RenderError("Unexpected or missing Zoho merge tokens")
    for token in TOKENS - {CID}:
        if document.count(token) != 1:
            raise RenderError(f"Expected exactly one {token}")
    if any(value in document.lower() for value in BANNED):
        raise RenderError("Prohibited copy remains in the rendered email")
    if len(document.encode("utf-8")) > 95_000:
        raise RenderError("Email exceeds the renderer's 95KB HTML limit")
    parser = EmailParser()
    parser.feed(document)
    if parser.forbidden_tags or parser.bad_tables:
        raise RenderError("Unexpected active content or non-presentation table")
    placements = set()
    unsubscribe_count = 0
    for url in parser.anchors:
        if url == UNSUBSCRIBE:
            unsubscribe_count += 1
            continue
        parts = urlsplit(url)
        query = parse_qs(parts.query, keep_blank_values=True)
        if set(query) != {"utm_source", "utm_medium", "utm_campaign", "utm_content", "pf_prop", "pf_cid"}:
            raise RenderError("A marketing link is missing its tracking fields")
        if (query["utm_source"] != ["zoho"] or query["utm_medium"] != ["email"]
                or query["utm_campaign"] != [campaign] or query["pf_prop"] != [slug]
                or query["pf_cid"] != [CID] or CID not in url or "@" in url):
            raise RenderError("A marketing link contains incorrect tracking or merge values")
        placement = query["utm_content"][0]
        if placement in placements or placement not in PLACEMENTS:
            raise RenderError("A marketing placement is duplicated or unexpected")
        placements.add(placement)
    if unsubscribe_count != 1:
        raise RenderError("The native unsubscribe link is missing or duplicated")
    if not {"header-logo", "hero-cta", "escape-hatch", "quiz-cta"} <= placements:
        raise RenderError("An expected marketing link is missing")
    for image in parser.images:
        if not all(image.get(key) for key in ("src", "alt", "width", "height")):
            raise RenderError("An image is missing alt text or dimensions")
        if not urlsplit(image["src"]).path.lower().endswith((".jpg", ".jpeg", ".png", ".gif")):
            raise RenderError("Unsupported email image type")
    return {"html_and_tracking": "passed", "tracked_placements": sorted(placements), "size_bytes": len(document.encode())}


def selected_group(data: dict, copy: dict) -> dict:
    group_id = copy.get("unit_group") if isinstance(copy, dict) else None
    if not group_id:
        return data
    matches = [g for g in data.get("unit_groups", []) if g.get("id") == group_id]
    if len(matches) != 1:
        raise RenderError("unit_group must select one unique sourced unit group")
    group = matches[0]
    evidence = group.get("evidence") or []
    if not isinstance(evidence, list) or not evidence:
        raise RenderError("Featured unit group requires evidence")
    for item in evidence:
        safe_url(item.get("source_url"), "unit_group.evidence.source_url")
        text(item.get("excerpt"), "unit_group.evidence.excerpt", required=True)
    fields = ("price_display", "bedrooms", "bathrooms", "parking", "layouts")
    return {**data, **{key: text(group.get(key), "unit_group." + key, required=True) for key in fields},
            "metrics": group.get("metrics", []), "financial_conflicts": group.get("financial_conflicts", [])}


def supporting_image(data: dict, key: object, source_url: str, campaign: str,
                     slug: str, index: int) -> str:
    if not key:
        return ""
    item = (data.get("supporting_images") or {}).get(text(key, "supporting image key"))
    if not isinstance(item, dict):
        raise RenderError("Supporting image selection was not found")
    url = safe_url(item.get("url"), "supporting image URL")
    if not urlsplit(url).path.lower().endswith((".jpg", ".jpeg", ".png", ".gif")):
        raise RenderError("Supporting image must be email-compatible")
    alt = text(item.get("alt"), "supporting image alt", required=True)
    caption = text(item.get("caption"), "supporting image caption", required=True)
    safe_url(item.get("source_url"), "supporting image evidence URL")
    width, height = item.get("width"), item.get("height")
    if any(type(v) is not int or not 1 <= v <= 20000 for v in (width, height)):
        raise RenderError("Supporting image dimensions must be positive integers")
    link = tracked_url(source_url, campaign, slug, f"support-image-{index}")
    return (f'<a href="{escape(link, quote=True)}" target="_blank" style="display:block;">'
            f'<img src="{escape(url, quote=True)}" alt="{escape(alt, quote=True)}" '
            f'width="264" height="{max(1, round(264 * height / width))}" style="display:block;width:100%;max-width:100%;height:auto;"></a>'
            f'<p style="margin:8px 0 18px;color:#5b6a81;font-size:11px;line-height:16px;">{escape(caption)}</p>')


def approved_subject(data: dict, copy: dict, audience: str) -> str:
    """Karan7Dec2026: exact listing subject formula; generic subjects unchanged."""
    if data.get("generic") is True or data.get("scope") in {"generic", "collection", "generic_campaign"}:
        return text(copy.get("subject"), "generic subject", required=True)
    title = text(data.get("title"), "title", required=True)
    address = text(data.get("subject_address"), "subject_address") or title.split(",", 1)[0].strip()
    city = text(data.get("city"), "city", required=True)
    suffix = " | Investment Inquiry." if audience == "investor" else " — Brochure & Availability."
    return address + ", " + city + suffix


def render(data: dict, copy: dict, audience: str, source_url: str, slug: str,
           metrics: list[dict], warnings: list[str]) -> tuple[str, dict]:
    data = selected_group(data, copy)
    if copy and copy.get("unit_group"):
        metrics = sourced_metrics(data, warnings)
    copy = dict(copy or {})
    copy["subject"] = approved_subject(data, copy, audience)
    validate_copy(copy, data, metrics, audience)
    document = (ROOT / "assets/master-email.html").read_text(encoding="utf-8")
    campaign = f"release-{slug}-{'home' if audience == 'owner' else 'investor'}"
    title = text(data.get("title"), "title", required=True)
    street = title.split(",", 1)[0].strip()
    location = text(data.get("location"), "location")
    city = text(data.get("city"), "city")
    price = text(data.get("price_display"), "price_display") or "Not published"
    price_label, price_value = ("FROM", price[5:].strip()) if price.lower().startswith("from ") else ("PRICE", price)
    parking = text(data.get("parking"), "parking")
    match = re.match(r"^(\d+(?:\s*[–-]\s*\d+)?)\s+(.+)$", parking)
    parking_number, parking_label = match.groups() if match else ("—", parking or "parking")
    completion = text(data.get("completion"), "completion")
    bedrooms = text(data.get("bedrooms"), "bedrooms") or "—"
    bathrooms = text(data.get("bathrooms"), "bathrooms") or "—"
    # This space is optional: source fields are not customer-facing copy.
    property_summary = text(copy.get("property_summary"), "property_summary")
    completion_line = "Estimated completion: " + completion if completion else ""
    if completion and re.search(r"completed|complete$|ready|available now", completion, re.I):
        completion_line = "Completion: " + completion
    detail_lines = []
    if property_summary:
        detail_lines.append(escape(property_summary, quote=True))
    if completion_line:
        detail_lines.append('<span class="muted" style="font-family:Arial,Helvetica,sans-serif!important;color:#5b6a81;">'
                            + escape(completion_line, quote=True) + '</span>')
    property_details = ('<p class="copy" style="font-family:Arial,Helvetica,sans-serif!important;margin:17px 0 0;'
                        'color:#45566f;font-size:14px;line-height:23px;">'
                        + '<br>'.join(detail_lines) + '</p>') if detail_lines else ""
    header_label = "PROPERTY SPOTLIGHT"
    if audience == "investor":
        confirmed_pick = (data.get("investment_pick") or {}).get("value") is True
        header_label = "INVESTMENT PICK" if confirmed_pick else "FOR INVESTORS"
    requested_label = text(copy.get("header_label"), "header_label")
    if requested_label and audience == "owner":
        if data.get("release_status_confirmed") is True and requested_label.upper() in {"NEW RELEASE", "NEW LISTING"}:
            header_label = requested_label
        elif requested_label.upper() != "PROPERTY SPOTLIGHT":
            warnings.append("Used PROPERTY SPOTLIGHT instead of an unverified release-status header.")
    image = data.get("image") or {}
    image_url = str(image.get("url", "")).strip() if isinstance(image, dict) else ""
    if image_url:
        image_url = safe_url(image_url, "image.url")
    compatible_image = bool(image_url and urlsplit(image_url).path.lower().endswith((".jpg", ".jpeg", ".png", ".gif")))
    if not compatible_image:
        document = re.sub(r"<!--TPF:HERO_START-->.*?<!--TPF:HERO_END-->\s*", "", document, flags=re.S)
        warnings.append("Property hero omitted: no compatible public JPEG/PNG/GIF image was verified.")
    combined_copy = " ".join(str(v) for v in copy.values())
    school_note = (
        '<p class="muted" style="margin:18px 0 0;color:#5b6a81;font-size:11px;line-height:17px;">'
        '*School zones are indicative and may change. Check enrolment eligibility with each school.</p>'
        if re.search(r"\bschool|\bzone|\benrol", combined_copy, re.I) else ""
    )
    values = {
        "SUBJECT": copy["subject"], "PREHEADER": copy["preheader"],
        "HERO_CTA_LABEL": text(copy.get("hero_cta_label"), "hero_cta_label") or "View these homes",
        "HEADER_LABEL": header_label, "HEADER_LOCATION": location.upper(),
        "STREET_ADDRESS": street, "LOCATION": location,
        "PRICE_LABEL": price_label, "PRICE_VALUE": price_value,
        "BEDROOMS": bedrooms, "BEDROOM_LABEL": "bedroom" if bedrooms == "1" else "bedrooms",
        "BATHROOMS": bathrooms, "BATHROOM_LABEL": "bathroom" if bathrooms == "1" else "bathrooms",
        "PARKING_NUMBER": parking_number, "PARKING_LABEL": parking_label,
        "IMAGE_URL": image_url,
        "IMAGE_ALT": text(image.get("alt"), "image.alt") or f"Property image for {title}",
        "IMAGE_CAPTION": text(image.get("caption"), "image.caption") or "See the listing for imagery, plans and specifications.",
        "IMAGE_LINK_ALT": f"View the homes at {street}",
        "INTRO": copy["intro"], "SECTION_ONE_TITLE": copy["section_one_title"],
        "SECTION_TWO_TITLE": copy["section_two_title"],
        "SALE_NOTE": "Sold off the plans. " if data.get("off_plan") is True else "",
    }
    for key, value in values.items():
        document = document.replace(f"[[TPF:{key}]]", escape(str(value), quote=True))
    raw_values = {
        "PROPERTY_DETAILS": property_details,
        "SECTION_ONE_IMAGE": supporting_image(data, copy.get("section_one_image"), source_url, campaign, slug, 1),
        "SECTION_TWO_IMAGE": supporting_image(data, copy.get("section_two_image"), source_url, campaign, slug, 2),
        "SECTION_ONE_PARAGRAPHS": paragraphs(copy["section_one_paragraphs"], "section_one_paragraphs"),
        "SECTION_TWO_PARAGRAPHS": paragraphs(copy["section_two_paragraphs"], "section_two_paragraphs"),
        "SCHOOL_NOTE": school_note,
        "ESCAPE_HEADING": f"Looking in {escape(city)},<br>but this one isn’t right?" if city else "Looking for a new home,<br>but this one isn’t right?",
        "INVESTOR_METRICS": investment_panel(metrics) if audience == "investor" else "",
    }
    for key, value in raw_values.items():
        document = document.replace(f"[[TPF:{key}]]", value)
    for placement, base in {
        "header-logo": TPF_ORIGIN + "/", "hero-image": source_url,
        "hero-cta": source_url, "escape-hatch": TPF_ORIGIN + "/properties",
        "quiz-cta": TPF_ORIGIN + "/calculator#quiz",
    }.items():
        key = "LINK_" + placement.upper().replace("-", "_")
        document = document.replace(f"[[TPF:{key}]]", escape(tracked_url(base, campaign, slug, placement), quote=True))
    document = document.replace("<!--TPF:HERO_START-->\n", "").replace("<!--TPF:HERO_END-->\n", "")
    document = inline_arial(document)
    checks = validate_html(document, slug, campaign)
    checks["subject"] = copy["subject"]
    return document, {"campaign": campaign, **checks}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--copy", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--audience", choices=("owner", "investor", "both"), default="both",
                        help="Render both versions or only the audience that needs a template")
    parser.add_argument("--overwrite", action="store_true", help="Explicitly replace files for this same slug")
    args = parser.parse_args()
    try:
        data = json.loads(args.data.read_text(encoding="utf-8"))
        copies = json.loads(args.copy.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(copies, dict):
            raise RenderError("Data and copy files must contain JSON objects")
        source_url, slug = canonical_listing(data)
        if data.get("status") == "sold":
            raise RenderError("Listing is sold/unavailable; do not create an active marketing campaign")
        flag = data.get("investment_pick") or {}
        pick = flag.get("value")
        if pick is not None and not isinstance(pick, bool):
            raise RenderError("investment_pick.value must be true, false or null")
        if pick is True and not flag.get("evidence_url"):
            raise RenderError("Investment Pick classification requires an evidence URL")
        warnings = [str(w) for w in data.get("warnings", [])]
        if data.get("status") != "available":
            warnings.append("Listing availability is not confirmed; review before sending.")
        if pick is None:
            warnings.append("Investment Pick status is unverified; the investor masthead uses neutral wording.")
        metrics = sourced_metrics(data, warnings)
        audiences = ["owner", "investor"] if args.audience == "both" else [args.audience]
        generated = []
        # Render and validate every version before writing any final output.
        for audience in audiences:
            own_warnings = []
            document, checks = render(data, copies.get(audience), audience, source_url, slug, metrics, own_warnings)
            suffix = "owner-occupier" if audience == "owner" else "investor"
            filename = f"{slug}-{suffix}.html"
            missing_financials = audience == "investor" and not metrics
            if missing_financials:
                own_warnings.append("Investor draft requires the current rental appraisal/investment figures before campaign approval.")
            generated.append({"audience": suffix, "filename": filename, "document": document,
                              "copy": {**copies[audience], "subject": checks["subject"]}, "checks": checks, "warnings": own_warnings,
                              "review_status": "needs_investment_data" if missing_financials else "needs_merged_zoho_test"})
        args.output_dir.mkdir(parents=True, exist_ok=True)
        planned = [args.output_dir / "qa-report.json"]
        for item in generated:
            planned += [args.output_dir / item["filename"], args.output_dir / item["filename"].replace(".html", "-subject-preheader.txt")]
        if not args.overwrite and any(p.exists() for p in planned):
            raise RenderError("Output files already exist; use a fresh directory or explicit --overwrite")
        outputs = []
        for item in generated:
            html_path = args.output_dir / item["filename"]
            html_path.write_text(item["document"], encoding="utf-8")
            text_path = html_path.with_name(html_path.stem + "-subject-preheader.txt")
            text_path.write_text(f'Subject: {item["copy"]["subject"]}\nPreheader: {item["copy"]["preheader"]}\n', encoding="utf-8")
            outputs.append({k: v for k, v in item.items() if k not in {"document", "copy"}})
        report = {
            "schema_version": 1, "source_url": source_url,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "investment_pick": flag, "outputs": outputs, "warnings": list(dict.fromkeys(warnings)),
            "financial_conflicts": data.get("financial_conflicts") or [],
            "required_review": ["Check fresh price/availability and all dynamic copy against source evidence.",
                                "Send a merged Zoho test; verify signature, unsubscribe and client rendering.",
                                "Native unsubscribe and signature-injected links are outside authored UTM control."],
        }
        (args.output_dir / "qa-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"output_dir": str(args.output_dir.resolve()), "files": [str(p.name) for p in planned],
                          "versions": [item["audience"] for item in outputs]}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        print(f"Cannot render emails: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

