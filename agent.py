"""Calling agent. It phones the insurer, writes down facts, then says "done" or hands off to a person.

It is only given what a clinic worker would know. It never gets the answer key.
"""

import json

from bot import TOPICS
from check import check_dates, check_fact, check_finish, dates_in

AGENT_MODEL = "gpt-6.2-sol"
MAX_STEPS = 40  # safety stop, so a stuck call can't run forever

INSTRUCTIONS = """You phone health insurers for a clinic. You are on a call now, talking to the insurer's bot.
Today is {call_date}.

What the clinic already knows:
{agent_knows}
Electronic status: {kind}

Facts you must collect:
{required}

How to work:
- Speak in one or two short sentences. Ask for one fact at a time.
- When the insurer gives a fact, save it with record_fact. Copy the quote word for word from what the insurer said.
- Write dates as YYYY-MM-DD.
- A vague answer is not a fact. Ask again in a more specific way.
- If two answers disagree, ask which one is right.
- Stop asking for a fact only after the insurer has answered that question twice with nothing new. Collect the other facts, then use hand_off.
- Use finish only when you have every fact. Finish and hand_off both end the call.
- Never ask a question and end the call in the same turn. Wait for the answer.
- The next action must say who does what, and by when.
- If the claim is pending, the clinic must check it again on the expected date. Put that date in the next action."""

NEXT_ACTION = {
    "type": "object",
    "properties": {
        "who": {"type": "string", "description": "who must act next"},
        "what": {"type": "string", "description": "what they must do"},
        "by": {"type": "string", "description": "date as YYYY-MM-DD, or 'unknown'"},
    },
    "required": ["who", "what", "by"],
    "additionalProperties": False,
}


def make_tool(name, description, properties):
    return {
        "type": "function",
        "name": name,
        "description": description,
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        },
    }


def make_tools(required):
    """The three things the agent can do besides talk."""
    field = {"type": "string", "enum": required}
    return [
        make_tool("record_fact", "Save one fact the insurer gave you.", {
            "field": field,
            "value": {"type": "string"},
            "quote": {"type": "string", "description": "the insurer's exact words that contain this fact"},
        }),
        make_tool("finish", "End the call: every required fact is collected.", {
            "next_action": NEXT_ACTION,
        }),
        make_tool("hand_off", "End the call and pass the claim to a person, because some facts could not be collected.", {
            "missing": {"type": "array", "items": field},
            "tried": {"type": "string", "description": "what you asked and what the insurer said"},
            "next_action": NEXT_ACTION,
        }),
    ]


def make_call(client, ask, greeting, call_date, kind, agent_knows, required, use_check):
    """Run one whole call. `ask` sends a sentence to the insurer and returns the reply.

    use_check turns the done check on or off. Nothing else changes between the two.
    """
    instructions = INSTRUCTIONS.format(
        call_date=call_date,
        agent_knows="\n".join(f"- {name}: {value}" for name, value in agent_knows.items()),
        kind=kind,
        required="\n".join(f"- {field}: {TOPICS[field]}" for field in required),
    )
    tools = make_tools(required)
    history = [{"role": "user", "content": greeting}]  # what the model sees
    call = {
        "result": "ran_out_of_steps",
        "records": [],  # every record_fact, in order, so changes of mind stay visible
        "ending": None,
        "transcript": [["Insurer", greeting]],  # what people read
        "tokens": {"in": 0, "out": 0},
    }

    for _ in range(MAX_STEPS):
        response = client.responses.create(
            model=AGENT_MODEL,
            reasoning={"effort": "low"},
            instructions=instructions,
            tools=tools,
            input=history,
        )
        call["tokens"]["in"] += response.usage.input_tokens
        call["tokens"]["out"] += response.usage.output_tokens
        history += response.output

        if response.output_text:
            call["transcript"].append(["Agent", response.output_text])

        for item in response.output:
            if item.type != "function_call":
                continue
            args = json.loads(item.arguments)
            call["transcript"].append([item.name, args])
            answer = "saved"
            problem = None
            insurer_lines = [said for who, said in call["transcript"] if who == "Insurer"]
            if use_check and item.name == "record_fact":
                problem = check_fact(args, insurer_lines)
            if use_check and item.name == "finish":
                known_dates = dates_in(" | ".join(str(value) for value in agent_knows.values()))
                problem = check_finish(required, call["records"]) or check_dates(call["records"], insurer_lines, known_dates)

            if problem:
                answer = problem
                call["transcript"].append(["blocked", problem])
            elif item.name == "record_fact":
                call["records"].append(args)
            else:
                call["result"] = "done" if item.name == "finish" else "handoff"
                call["ending"] = args
                return call
            history.append({"type": "function_call_output", "call_id": item.call_id, "output": answer})

        if response.output_text:
            reply, _topics = ask(response.output_text)
            call["transcript"].append(["Insurer", reply])
            history.append({"role": "user", "content": reply})

    return call
