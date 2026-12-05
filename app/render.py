"""Deterministic Khmer/English rendering. No LLM, no dynamic verdicts."""

from __future__ import annotations

from html import escape

LANG_NAMES = {"en": "English", "kh": "Khmer"}

VERDICT_TITLE = {
    "clean": {"en": "CLEAN", "kh": "សុវត្ថិភាព"},
    "suspicious": {"en": "SUSPICIOUS", "kh": "អាចមានគ្រោះថ្នាក់"},
    "dangerous": {"en": "DANGEROUS", "kh": "មានគ្រោះថ្នាក់"},
}

VERDICT_EMOJI = {"clean": "✅", "suspicious": "⚠️", "dangerous": "🚨"}

REASON_TEXT: dict[str, dict[str, str]] = {
    "blocklist_hit": {
        "en": "This domain is on the local blocklist.",
        "kh": "ដែនដូននេះនៅក្នុងបញ្ជីបច្ចុប្បន្ន។",
    },
    "ti_malicious": {
        "en": "Threat intelligence flagged this URL as malicious.",
        "kh": "សមត្ថភាពព័ត៌មានគ្រោះថ្នាក់បានសញ្ជាតកតំណនេះ។",
    },
    "ti_suspicious": {
        "en": "Threat intelligence flagged this URL as suspicious.",
        "kh": "សមត្ថភាពព័ត៌មានគ្រោះថ្នាក់សញ្ជាតកតំណនេះថាមានសញ្ញាញឹកញឹក។",
    },
    "hash_malicious": {
        "en": "This file hash matches a known-malicious file.",
        "kh": "លំហាត់មេរោគនេះដូចឯកសារដែលកម្ម៉ង់ចាត់ទុកថាមានគ្រោះថ្នាក់។",
    },
    "domain_new": {
        "en": "The domain was registered less than 30 days ago.",
        "kh": "ការបង្កើតដែនដូននេះកំឡុងពេលកាលព្រះឆ្នាំកន្លងក្រោយកាលប្តូរ 30 ថ្ងៃ។",
    },
    "tld_risk": {
        "en": "The top-level domain is commonly abused for scams.",
        "kh": "ថវិកាផ្នែកខាងក្រៅនៃដស់នេះត្រូវបានប្រើប្រាស់កើតឡើងច្រើនសម្រាប់ការឆបោក។",
    },
    "punycode": {
        "en": "The domain uses encoded/punycode characters.",
        "kh": "ដែនដូននេះប្រើតួអក្សរបង្ហាញជាអក្សរបត្រ/ភាសាសម្គាល់។",
    },
    "homoglyph": {
        "en": "The domain mixes character scripts (possible homoglyph attack).",
        "kh": "ដែនដូននេះលាយតួអក្សរជាភាសាផ្សេងគ្នា (ដែនអាក្រក់សាមញ្ញ)។",
    },
    "brand_lookalike": {
        "en": "The domain resembles an official brand name.",
        "kh": "ដែនដូននេះងាយស្រួលយល់ថាស្រដៀងនឹងឈ្មោះម៉ត់ចតនៃទំនុកចិត្តដ៏សម្បូរស្រពិត។",
    },
    "ip_literal": {
        "en": "The link points directly to an IP address.",
        "kh": "តំណនេះនាំទចូលមើល IP ដោយផ្ទាល់។",
    },
    "hash_unknown": {
        "en": "Not found in threat databases. This does not prove the file is safe.",
        "kh": "មិនមានក្នុងមូលដ្ឋានព័ត៌មានគ្រោះថ្នាក់ទេ។ នេះមិនអានបានថាឯកសារមានសុវត្ថិភាពទេ។",
    },
    "shortener_unresolved": {
        "en": "Could not expand the shortened link, so it could not be verified.",
        "kh": "មិនអាចពង្រឹងតំណសម្រាប់ពិនិត្យបាន។",
    },
}

ACTIONS = {
    "clean": {
        "en": "No action needed. Still never share codes, passwords or money based only on this check.",
        "kh": "មិនចាំបាច់ធ្វើអ្វីទេ។ ទោះជាយ៉ាងណា កុំផ្សាយកូដ ពាក្យសម្ងាត់ ឬប្រាកដតាមការពិនិត្យតែមួយគត់។",
    },
    "suspicious": {
        "en": "Verify through an official channel before clicking or paying.",
        "kh": "ផ្ទៀងផ្ទាត់តាមរយៈទំព័រផ្លូវការមុនពេលចុច ឬទូទាត់ប្រាកដ។",
    },
    "dangerous": {
        "en": "Do not open, click, pay, or download. Delete the message and report the sender.",
        "kh": "កុំបើក កុំចុច កុំទូទាត់ និងកុំទាញយកឯកសារ។ លុបសារ ហើយរាល់អ្នកផ្ញើ។",
    },
}

HELP = {
    "en": (
        "<b>ScanBot</b> — check links and files before you trust them.\n\n"
        "/start — welcome\n/help — this message\n/settings — language, checks, alerts\n"
        "/me — my usage\n/history — last 20 scans (URL/hash only)\n\n"
        "I read only URLs and file hashes. Message text is never stored."
    ),
    "kh": (
        "<b>ScanBot</b> — ពិនិត្យតំណភ្ជាប់ និងឯកសារមុនទុកចាយ។\n\n"
        "/start — សួស្តី\n/help — ប្រធានបទ\n/settings — ភាសា ការពិនិត្យ ការជូនដំណឹង\n"
        "/me — ប្រវត្តិរបាំង\n/history — 20 ការពិនិត្យចុងក្រោយ (តំណ/ហេមស៊ុនប៉ុណ្ណោះ)\n\n"
        "ខ្ញុំអានតែតំណភ្ជាប់ និងហេមស៊ុនឯកសារប៉ុណ្ណោះ។"
    ),
}


def verdict_text(verdict: str, lang: str, reasons: list[str]) -> str:
    entry = VERDICT_TITLE.get(verdict, {})
    title = entry.get(lang) or entry.get("en") or verdict.upper()
    emoji = VERDICT_EMOJI.get(verdict, "•")
    lines = [f"{emoji} <b>{escape(title)}</b>"]
    if reasons:
        shown = reasons[:3]
        lines.append("")
        lines.append(
            "• "
            + "\n• ".join(
                escape(
                    REASON_TEXT.get(code, {}).get(
                        lang, REASON_TEXT.get(code, {}).get("en", code)
                    )
                )
                for code in shown
            )
        )
        if len(reasons) > 3:
            lines.append(f"+{len(reasons) - 3}")
    lines.append("")
    lines.append(escape(ACTIONS.get(verdict, ACTIONS["suspicious"])[lang]))
    return "\n".join(lines)


def settings_text(
    lang: str, *, language: str, check_links: bool, check_files: bool, alerts: bool
) -> str:
    return (
        f"<b>{'Settings / ការកំណត់' if lang == 'en' else 'ការកំណត់'}</b>\n"
        f"Language: {LANG_NAMES.get(language, language)}\n"
        f"Check links: {'ON' if check_links else 'OFF'}\n"
        f"Check files: {'ON' if check_files else 'OFF'}\n"
        f"Alerts: {'ON' if alerts else 'OFF'}"
    )


def help_text(lang: str) -> str:
    return HELP.get(lang, HELP["en"])


def group_settings_text(
    *,
    enabled: bool,
    allow_delete: bool,
    allow_restrict: bool,
) -> str:
    return (
        "<b>Group protection</b>\n"
        f"Protection: {'ON' if enabled else 'OFF'}\n"
        f"Delete dangerous: {'ON' if allow_delete else 'OFF'}\n"
        f"Restrict sender: {'ON' if allow_restrict else 'OFF'}"
    )


def history_line(scan) -> str:
    when = scan.created_at.strftime("%Y-%m-%d %H:%M") if scan.created_at else "?"
    return f"#{scan.id} · {scan.kind} · <code>{escape(scan.subject[:120])}</code> · {scan.verdict} · {when}"
