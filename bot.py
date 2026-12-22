"""Fake insurer bot. A small model works out what is being asked; code gives the scripted reply.

Chat with it yourself:  uv run --env-file .env python bot.py C-102
"""

import json
import sys

import yaml
from openai import OpenAI

BOT_MODEL = "gpt-6-luna"

# What each topic means, so the model can match a question to it.
TOPICS = {
    "status": "what is happening with the claim in general, or the caller just gives claim or patient details",
    "reason": "why the claim is not found, on hold or denied",
    "resubmit_to": "where to send the claim again",
    "filing_limit": "last day the claim can be filed",
    "who_owes_what": "who has to send or do something, and what",
    "expected_date": "when the insurer will finish or decide",
    "document": "which document or record is needed",
    "deadline": "last day to respond, send something or fix the claim",
    "send_to": "where and how to send the document",
    "fix": "what has to be changed on the claim",
    "path": "whether to use a corrected claim, a reconsideration or an appeal",
    "amount": "how much was paid",
    "payment_date": "when it was paid",
    "payment_number": "check number or transfer number",
    "payee": "who the payment went to, and at what address",
    "call_reference": "reference number for this call",
    "goodbye": "the caller is ending the call, or only says thanks",
}

GREETING = "Thank you for calling. How can I help with your claim?"
GOODBYE = "Thank you for calling. Goodbye."
ONE_AT_A_TIME = "One question at a time, please."
NOT_UNDERSTOOD = "I can only answer questions about this claim. What would you like to know?"

PROMPT = """You sort questions for a health insurer's phone line.
Pick every topic the caller's last message asks about, in the order asked. Pick only from this list:
{topics}

If the caller complains about an earlier answer, points out that answers disagree, or says it was
unclear, pick the topic that answer was about. Example: "you gave me two dates" is about the date.

Return an empty list if the message asks about none of them, for example a question about the weather.

Conversation so far:
{conversation}

Caller's last message:
{question}"""


class InsurerBot:
    def __init__(self, claim, client):
        self.replies = claim["bot"]["replies"] | {"goodbye": [GOODBYE]}
        self.client = client
        self.times_asked = {topic: 0 for topic in self.replies}
        self.conversation = [f"Insurer: {GREETING}"]
        self.tokens = {"in": 0, "out": 0}  # to work out what a call costs

    def pick_topics(self, question):
        """The only model call: question in, list of topic names out."""
        response = self.client.responses.create(
            model=BOT_MODEL,
            reasoning={"effort": "none"},  # simple sorting job, no long thinking needed
            input=PROMPT.format(
                topics="\n".join(f"- {topic}: {TOPICS[topic]}" for topic in self.replies),
                conversation="\n".join(self.conversation),
                question=question,
            ),
            text={"format": {
                "type": "json_schema",
                "name": "topics",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "topics": {
                            "type": "array",
                            "items": {"type": "string", "enum": list(self.replies)},
                        },
                    },
                    "required": ["topics"],
                    "additionalProperties": False,
                },
            }},
        )
        self.tokens["in"] += response.usage.input_tokens
        self.tokens["out"] += response.usage.output_tokens
        topics = json.loads(response.output_text)["topics"]
        return list(dict.fromkeys(topics))  # drop repeats, keep order

    def scripted_reply(self, topics):
        """No model here. Answer the first question only, with its next line from claims.yaml."""
        if not topics:
            return NOT_UNDERSTOOD
        # A real question matters more than small talk around it.
        questions = [topic for topic in topics if topic not in ("status", "goodbye")] or topics
        topic = questions[0]
        script = self.replies[topic]
        reply = script[min(self.times_asked[topic], len(script) - 1)]
        self.times_asked[topic] += 1
        if len(questions) > 1:
            reply += " " + ONE_AT_A_TIME
        return reply

    def ask(self, question):
        """Take one message from the caller. Return the bot's words and the topics it heard."""
        topics = self.pick_topics(question)
        reply = self.scripted_reply(topics)
        self.conversation += [f"Caller: {question}", f"Insurer: {reply}"]
        return reply, topics


def load_claim(claim_id):
    with open("claims.yaml") as f:
        claims = yaml.safe_load(f)["claims"]
    for claim in claims:
        if claim["id"] == claim_id:
            return claim
    sys.exit(f"No claim {claim_id}. Choose from: {', '.join(c['id'] for c in claims)}")


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: uv run --env-file .env python bot.py C-102")
    claim = load_claim(sys.argv[1])
    bot = InsurerBot(claim, OpenAI())
    print(f"{claim['agent_knows']['patient']}, {claim['kind']}. Press Enter on an empty line to stop.\n")
    print(f"Insurer: {GREETING}")
    while question := input("You: ").strip():
        reply, topics = bot.ask(question)
        print(f"   [heard: {', '.join(topics) or 'nothing it knows'}]")
        print(f"Insurer: {reply}")


if __name__ == "__main__":
    main()
