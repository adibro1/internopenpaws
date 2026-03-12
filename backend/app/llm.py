from __future__ import annotations

import datetime as dt

import httpx

from app.settings import settings


def template_message(
    *,
    donor_name: str,
    last_donation_on: dt.date | None,
    lifetime_total_usd: float,
    events_last_6m: int,
    tone: str,
    channel: str,
) -> tuple[str, str]:
    last = last_donation_on.isoformat() if last_donation_on else "a while ago"
    subject = f"Quick check-in, {donor_name.split(' ')[0]}"

    body = (
        f"Hi {donor_name},\n\n"
        f"I wanted to reach out because we noticed we haven't heard from you in a bit (last gift: {last}). "
        f"Your support has made a real difference (lifetime giving: ${lifetime_total_usd:,.0f}).\n\n"
        f"If you're still with us, would you be open to renewing your recurring gift this month? "
    )
    if events_last_6m > 0:
        body += "Also, thank you for joining recent events—those moments of community matter.\n\n"
    else:
        body += "If it helps, I can also share one recent win your past support helped unlock.\n\n"

    if channel == "sms":
        body += "Reply here and I'll send a quick link. Thank you either way.\n"
    else:
        body += "If you'd like, I can send a quick link to update your recurring gift. Thank you either way.\n"

    body += "\nWarmly,\nFundraising Team"
    return subject, body


async def generate_message(
    *,
    donor_name: str,
    last_donation_on: dt.date | None,
    lifetime_total_usd: float,
    events_last_6m: int,
    tone: str,
    channel: str,
) -> tuple[str, str, bool]:
    """
    Returns (subject, body, used_llm).
    """
    if not settings.anthropic_api_key:
        subject, body = template_message(
            donor_name=donor_name,
            last_donation_on=last_donation_on,
            lifetime_total_usd=lifetime_total_usd,
            events_last_6m=events_last_6m,
            tone=tone,
            channel=channel,
        )
        return subject, body, False

    prompt = f"""
You write re-engagement outreach for an advocacy nonprofit.

Constraints:
- channel: {channel}
- tone: {tone}
- short, human, non-guilting
- include one concrete option to renew/update recurring gift
- do not invent facts

Donor context:
- name: {donor_name}
- last donation date: {last_donation_on.isoformat() if last_donation_on else "unknown"}
- lifetime total: ${lifetime_total_usd:,.0f}
- events attended last 6 months: {events_last_6m}

Return JSON with keys: subject, body
"""

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.anthropic_api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": settings.anthropic_model,
                "max_tokens": 500,
                "messages": [{"role": "user", "content": prompt}],
            },
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["content"][0]["text"]

    # Very small JSON extraction without extra deps; if parse fails, fall back.
    import json

    try:
        parsed = json.loads(text)
        subject = str(parsed.get("subject") or "").strip() or f"Quick check-in, {donor_name.split(' ')[0]}"
        body = str(parsed.get("body") or "").strip()
        if not body:
            raise ValueError("Empty body")
        return subject, body, True
    except Exception:
        subject, body = template_message(
            donor_name=donor_name,
            last_donation_on=last_donation_on,
            lifetime_total_usd=lifetime_total_usd,
            events_last_6m=events_last_6m,
            tone=tone,
            channel=channel,
        )
        return subject, body, False

