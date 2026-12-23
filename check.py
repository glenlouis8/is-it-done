"""Done check. Plain code, no AI. It decides whether to accept what the caller wants to write down.

Rule 1: the insurer must really have said it.
Rule 2: the value must match what the insurer said.
Rule 3: no finishing while a required fact is missing.
Rule 4: no finishing while the insurer's dates disagree.
"""

import re


MONTHS = {
    "jan": "01", "feb": "02", "mar": "03", "apr": "04", "may": "05", "jun": "06",
    "jul": "07", "aug": "08", "sep": "09", "oct": "10", "nov": "11", "dec": "12",
}
MONTH = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"


def plain(text):
    """Lowercase words and digits only, so commas, capitals and curly quotes don't matter."""
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def insurer_said(quote, insurer_lines):
    """True if the quote appears word for word in one thing the insurer said."""
    wanted = plain(quote)
    return bool(wanted) and any(f" {wanted} " in f" {plain(line)} " for line in insurer_lines)


def dates_in(text):
    """Every full date in the text, in common US styles, written as 2027-01-15."""
    text = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", text.lower())  # 15th becomes 15
    found = []
    for month, day, year in re.findall(MONTH + r" (\d{1,2}),? (\d{4})\b", text):  # January 15, 2027
        found.append((year, MONTHS[month], day))
    for day, month, year in re.findall(r"\b(\d{1,2}) (?:of )?" + MONTH + r",? (\d{4})\b", text):  # 15 January 2027
        found.append((year, MONTHS[month], day))
    for month, day, year in re.findall(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4}|\d{2})\b", text):  # 1/15/2027 or 1/15/27
        found.append((year if len(year) == 4 else "20" + year, month, day))
    for year, month, day in re.findall(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", text):  # 2027-01-15
        found.append((year, month, day))
    return [f"{year}-{int(month):02}-{int(day):02}" for year, month, day in found]


def date_in_quote(date, quote):
    """True if the quote has this date (2027-01-15) in any common US style."""
    return date in dates_in(quote)


def numbers_in(text):
    """Every whole number in the text. $1,200.00 gives 1200, not 1 and 200 and 00."""
    text = re.sub(r"(\d),(\d{3})\b", r"\1\2", text)
    numbers = re.findall(r"\d+\.\d+|\d+", text)
    return [number.rstrip("0").rstrip(".") if "." in number else number for number in numbers]  # 920.00 becomes 920


def numbers_match(value, quote):
    """True if every number in the value is also in the quote."""
    quote_numbers = numbers_in(quote)
    return all(number in quote_numbers for number in numbers_in(value))


def shares_a_word(value, quote):
    """True if the value and the quote have a word in common. Short words like "the" don't count."""
    quote_words = plain(quote).split()
    return any(word in quote_words for word in plain(value).split() if len(word) > 3)


def check_fact(fact, insurer_lines):
    """Return None if the fact is accepted, or the reason it is blocked."""
    if not insurer_said(fact["quote"], insurer_lines):
        return "Blocked: the insurer did not say that quote. Ask, then copy the insurer's exact words."

    value = fact["value"]
    for date in dates_in(value):
        if not date_in_quote(date, fact["quote"]):
            return f"Blocked: {date} is not in that quote. Ask for the full date, with the year."
        value = value.replace(date, "")  # checked, so leave it out of the number check
    if not numbers_match(value, fact["quote"]):
        return "Blocked: the number in the value is not in that quote. Ask the insurer to confirm the number."
    has_number = re.search(r"\d", fact["value"])
    if not has_number and not shares_a_word(fact["value"], fact["quote"]):
        return "Blocked: the value does not come from that quote. Use the insurer's words. If you don't know it yet, ask."
    return None


def check_finish(required, records):
    """Return None if every required fact is saved, or the reason the agent can't finish."""
    saved = [record["field"] for record in records]
    missing = [field for field in required if field not in saved]
    if missing:
        return f"Blocked: still missing {', '.join(missing)}. Ask for it, or use hand_off if you can't get it."
    return None


def check_dates(records, insurer_lines, known_dates):
    """Return None if the insurer's dates agree or were settled, or the reason the agent can't finish.

    known_dates are ones the clinic already had, like the visit date. They are not in question.
    """
    heard = []
    confirmed = []
    for line in insurer_lines:
        for date in dates_in(line):
            if date in known_dates:
                continue
            if date in heard:
                confirmed.append(date)
            else:
                heard.append(date)
                confirmed = []  # a new date: earlier ones must be said again
    if len(heard) < 2:
        return None

    latest = {record["field"]: record["value"] for record in records}
    saved = dates_in(" | ".join(latest.values()))
    if any(date in confirmed for date in saved):
        return None
    return f"Blocked: the insurer gave different dates ({', '.join(heard)}). Ask which one is right, then save that one."
