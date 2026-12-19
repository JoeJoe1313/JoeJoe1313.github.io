---
Title: Code Graders vs. Model Graders
Date: 2026-12-07 18:00
Category: Computer Science
Tags: cs, ai, llm, testing, study-notes
Slug: code-graders-vs-model-graders
Status: published
Series: CCDV-F Domain 4: Eval, Testing, and Debugging
---

**A grader scores one property of an LLM's output: a code grader decides it with a rule your code runs, and a model grader asks a model to judge it against a rubric.** Anthropic's [Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests) and [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) (January 2026) describe both, along with grading by people.

The examples continue the support desk from [Versioning Prompts and Models]({filename}/study-notes/2026-12-07-versioning-prompts-and-models.md). Claude Opus 5.5 writes the replies, Claude Sonnet 5.5 grades them, and the code uses the Python SDK `anthropic` 2.18.0.

## Why isn't one grader enough?

The desk's eval in Versioning Prompts and Models compares each ticket's label with the one a person gave it. A label has one right answer, so an exact match is a fair test. A reply doesn't. The team wants to change the prompt that writes replies, and the reply to ticket `TKT-2048`, "Order 7731 arrived with a cracked screen", can be worded in countless correct ways. An exact match against one reference fails all the others, and reading every reply by hand for every change doesn't scale.

So split "a good reply" into properties, and give each one the cheapest grader that decides it reliably. Anthropic's guide puts it as "choose the fastest, most reliable, most scalable method": code where a rule can decide, and a model where it takes judgment. The reply bot gets the desk's returns policy in its prompt:

> Damaged on arrival: a free replacement or a full refund of the item, if reported within 30 days of delivery. Refunds reach the original payment method within 5 business days.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-code-graders-vs-model-graders/graders_for_one_reply.svg" width="760" height="400" class="zoomable" style="display: block; margin: 0 auto" alt="The reply to TKT-2048 called lookup_order, says the item is well within the 30-day window, and ends with an offer to refund the shipping too. Four code graders pass it: lookup_order was called, it names order 7731, it mentions only 5 and 30 days, and it has under 150 words. Two model graders, one judge call per criterion, grade it too: faithfulness to the policy fails, with the shipping sentence as evidence, and tone passes. A dashed arrow from people, who label a sample, points to the model graders.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Every rule passes, yet the reply promises something the policy doesn't offer. Only the judge can see that, and only people can tell you whether to believe the judge.</figcaption>
</figure>

## What can code check?

Anything a rule can decide. `run` holds what the reply bot returned: the reply text and the names of the tools it called.

```python
import re

POLICY_DAYS = {5, 30}  # every number of days the policy mentions


def code_checks(case: dict, run: dict) -> dict[str, bool]:
    reply = run["reply"]
    found = re.findall(r"(\d+)[ -](?:business )?days?", reply)
    return {
        "looked_up_order": "lookup_order" in run["tool_calls"],
        "names_order": case["order_id"] in reply,
        "policy_days_only": {int(n) for n in found} <= POLICY_DAYS,
        "under_150_words": len(reply.split()) <= 150,
    }
```

Each check asks one question: did the bot look the order up instead of guessing, does the reply name the order, is every number of days in it one the policy uses, and is it short. The checks cost nothing, run in microseconds, and give the same answer every time.

## What needs a model?

Whether every promise in the reply is in the policy. A sentence like "we'll refund your shipping too" has no number and no tool call for a rule to catch, so a *model grader*, also called an *LLM judge*, reads the reply next to the policy and decides:

```python
from typing import Literal

import anthropic
from pydantic import BaseModel

client = anthropic.Anthropic()
JUDGE_MODEL = "claude-sonnet-5-5"  # not the model that wrote the reply

FAITHFUL = (
    "Every promise, amount, and time limit in the reply is stated in "
    "the policy. Fail if the reply offers anything the policy doesn't."
)
TONE = (
    "The reply acknowledges the problem in its first sentence and "
    "doesn't blame the customer."
)


class Verdict(BaseModel):
    verdict: Literal["pass", "fail", "unknown"]
    evidence: str


class JudgeError(Exception):
    pass


def judge(criterion: str, reply: str, policy: str) -> Verdict:
    prompt = (
        f"<policy>\n{policy}\n</policy>\n\n<reply>\n{reply}\n</reply>\n\n"
        f"Grade the reply on one criterion: {criterion}\n\n"
        "Answer pass or fail, or unknown if the policy and the reply "
        "don't let you decide. As evidence, quote the sentence of the "
        "reply that decided it."
    )
    response = client.messages.parse(
        model=JUDGE_MODEL,
        max_tokens=16000,
        output_config={"effort": "high"},
        messages=[{"role": "user", "content": prompt}],
        output_format=Verdict,
    )
    if response.stop_reason != "end_turn":
        raise JudgeError(f"judge stopped with {response.stop_reason}")
    return response.parsed_output
```

The choices behind it:

- **One criterion per call.** Demystifying evals advises to "grade each dimension with an isolated LLM-as-judge rather than using one to grade all dimensions".
- **A specific rubric.** `FAITHFUL` says what fails. "Rate the reply's accuracy" would leave the judge to invent its own standard.
- **A fixed answer.** [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) through `messages.parse` limit `verdict` to three values, and `unknown` gives the judge a way out instead of a guess.
- **Thinking first.** The guide recommends a grader "with thinking on, so that it reasons before it produces an evaluation score". Claude Sonnet 5.5 thinks by default, so `Verdict` asks only for a quoted sentence as evidence, not for the reasoning.
- **A different model.** The guide's examples note that it's "generally best practice to evaluate with a different model from the one used to generate the evaluated output".
- **A pinned setup.** The judge is a measuring instrument, so its model and effort are fixed in code, like any other [versioned setting]({filename}/study-notes/2026-12-07-versioning-prompts-and-models.md).

## What does a grade look like?

Run both kinds on one reply, one judge call per criterion:

```python
def grade(case: dict, run: dict, policy: str) -> dict[str, object]:
    scores: dict[str, object] = code_checks(case, run)
    for name, criterion in [("faithful", FAITHFUL), ("tone", TONE)]:
        scores[name] = judge(criterion, run["reply"], policy).verdict
    return scores


for name, score in grade(case, run, policy).items():
    print(f"{name:17} {score}")
```

In this example the reply and the judge's verdicts are scripted, so the run is repeatable. The reply to `TKT-2048` was:

> I'm sorry your screen arrived cracked. I checked order 7731: it was delivered on 2 December, well within our 30-day window for damaged items. Reply with "replacement" or "refund" and we'll arrange it. A refund reaches your original payment method within 5 business days, and we'll refund your shipping too.

```text
looked_up_order   True
names_order       True
policy_days_only  True
under_150_words   True
faithful          fail
tone              pass
```

Every rule passed. The judge failed the reply on faithfulness and quoted "and we'll refund your shipping too." as evidence: the policy refunds the item, not the shipping.

## How do they compare?

| | Code grader | Model grader |
| --- | --- | --- |
| What it checks | What a rule can decide: a tool call, an ID, a number, a format | Meaning: whether a promise is in the policy, the tone |
| Same reply, graded twice | Same result | Can differ |
| Cost per case | Nothing worth counting | One API call per criterion |
| Typical mistake | Misses wording it wasn't written for | Rewards the wrong thing, such as length, and doesn't say so |
| Before you trust it | Test it on replies written to fail it | Compare it with people's verdicts |

## Where do people fit?

People are the third kind of grader, and the slowest. Anthropic's guide calls human grading "most flexible and high quality, but slow and expensive", and advises against it where something else works. Use people to label a sample of replies, so you can check the judge against them, which [Calibrating an LLM Judge]({filename}/study-notes/2026-12-07-calibrating-an-llm-judge.md) shows, and to read a few graded replies after every run.

## What should I watch out for?

- **A judge error isn't a fail.** A refusal or a reply cut off by `max_tokens` has no verdict, so `judge` raises `JudgeError`. When `max_tokens` cuts the JSON off partway, `messages.parse` raises a `pydantic.ValidationError` before `judge` can check the stop reason. Count both apart from the verdicts.
- **A rule only sees what it was written for.** The regex reads digits, so a reply that promises "sixty days" passes `policy_days_only`. Test each check on replies written to fail it.
- **Asking for the judge's reasoning can get a refusal.** The structured outputs docs warn that "a property that asks for the model's thinking or step-by-step reasoning might lead to a `reasoning_extraction` refusal". Ask for a short quote, as `evidence` does.
- **An agent's claim isn't the outcome.** Demystifying evals gives the example of a booking agent that "might say 'Your flight has been booked'", where "the outcome is whether a reservation exists in the environment's SQL database". If the desk's bot could create replacement orders, a code grader would look for the order, not for the sentence.
- **Cases that should pass aren't enough.** Demystifying evals warns that "one-sided evals create one-sided optimization". Include replies that break each rule, so a grader that passes everything shows up.
- **The judge knows only what you give it.** Without the policy in its prompt, the judge grades against its own idea of a returns policy. Give it the same documents the reply bot had.

## Which should I use?

Both, for different properties. Use code for everything a rule can decide, because it's free and repeatable, and use a model only for what needs judgment, with one criterion per call. Check every judge against people before its verdicts decide anything. To start, Demystifying evals suggests that "20-50 simple tasks drawn from real failures is a great start": for the desk, last month's complaints.
