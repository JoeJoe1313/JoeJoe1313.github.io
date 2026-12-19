---
Title: Calibrating an LLM Judge
Date: 2026-12-07 19:00
Category: Computer Science
Tags: cs, ai, llm, testing, study-notes
Slug: calibrating-an-llm-judge
Status: published
Series: CCDV-F Domain 4: Eval, Testing, and Debugging
---

**Calibrating an LLM judge means measuring how often its verdicts match people's on the same outputs, and revising its rubric until they match often enough for the decisions you base on it.** Anthropic's [Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests) says of grading with a model: "Test to ensure reliability first, then scale." [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) adds that such graders "should be closely calibrated with human experts".

The examples continue from [Code Graders vs. Model Graders]({filename}/study-notes/2026-12-07-code-graders-vs-model-graders.md) and call its `judge` function, which runs Claude Sonnet 5.5. They use the Python SDK `anthropic` 2.18.0.

## Why not trust the judge's score?

The support desk wants to switch to a new prompt for its replies, and the `FAITHFUL` judge passes more of the new replies than of the old ones. That only means something if the judge fails the replies that people would fail. If it doesn't, the score measures the judge's blind spots. LLM judges have known ones: [Zheng et al. (2023)](https://arxiv.org/abs/2306.05685) found "position, verbosity, and self-enhancement biases": a preference for one position in a comparison, for longer answers, and for answers like their own.

So before the score decides a release, compare the judge with people. Two support leads labelled 40 replies from last month as pass or fail on the `FAITHFUL` criterion, without seeing the judge's verdicts. Each case is a dict such as `{"id": "R-04", "reply": "...", "human": "fail"}`.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-calibrating-an-llm-judge/calibration_loop.svg" width="760" height="330" class="zoomable" style="display: block; margin: 0 auto" alt="People label 40 replies pass or fail. The judge grades the same 40 replies. Agreement and kappa are measured: 0.80 and 0.33 with the first rubric, 0.95 and 0.87 with the second. With kappa of at least 0.8, the judge is used on every change, and a sample is still checked by hand. Below 0.8, someone reads the disagreements, here long replies with one invented offer, revises the rubric to check each sentence and ignore length, and the judge grades the same replies again.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The labelled replies stay fixed while the rubric changes, so each round measures only the rubric. The bar is set before the first round.</figcaption>
</figure>

## How do I measure agreement?

The obvious measure is *percent agreement* $p_o$, the share of replies on which the judge and the people gave the same verdict. It flatters a judge when most replies pass, because a judge that passes everything agrees with people on every reply they passed. *Cohen's kappa* $\kappa$ corrects for the agreement you'd expect by chance:

$$
\kappa = \frac{p_o - p_e}{1 - p_e}, \qquad p_e = \frac{1}{n^2} \sum_{v} j_v h_v
$$

Here $n$ is the number of replies, and $j_v$ and $h_v$ count how often the judge and the people gave verdict $v$. So $p_e$ is the agreement of two raters who keep their pass rates but decide at random. $\kappa = 1$ means perfect agreement, and $\kappa = 0$ means no better than chance.

```python
from collections import Counter


def agreement(judged: list[str], human: list[str]) -> tuple[float, float]:
    n = len(human)
    p_o = sum(j == h for j, h in zip(judged, human)) / n
    j_counts, h_counts = Counter(judged), Counter(human)
    p_e = sum(j_counts[v] * h_counts[v] for v in h_counts) / n**2
    return p_o, (p_o - p_e) / (1 - p_e)
```

An `unknown` from the judge never matches a person's pass or fail, so it counts as a disagreement.

## How do I run it?

Grade every labelled reply, print each disagreement with the reply's length, and count the calls that returned no verdict apart from the rest:

```python
from pydantic import ValidationError


def calibrate(cases: list[dict], criterion: str, policy: str) -> None:
    judged, human, errors = [], [], 0
    for case in cases:
        try:
            v = judge(criterion, case["reply"], policy)
        except (JudgeError, ValidationError):
            errors += 1  # no verdict to compare
            continue
        judged.append(v.verdict)
        human.append(case["human"])
        if v.verdict != case["human"]:
            words = len(case["reply"].split())
            print(f"{case['id']}  judge {v.verdict}, people {case['human']}"
                  f", {words} words")
    p_o, kappa = agreement(judged, human)
    print(f"agreement {p_o:.2f}, kappa {kappa:.2f}, errors {errors}")


calibrate(cases, FAITHFUL, policy)
```

In this example the judge's verdicts are scripted, so the run is repeatable:

```text
R-04  judge pass, people fail, 164 words
R-09  judge pass, people fail, 142 words
R-13  judge pass, people fail, 188 words
R-17  judge pass, people fail, 151 words
R-22  judge pass, people fail, 173 words
R-28  judge pass, people fail, 139 words
R-31  judge fail, people pass, 47 words
R-35  judge pass, people fail, 157 words
agreement 0.80, kappa 0.33, errors 0
```

An agreement of 0.80 sounds good, but kappa shows how weak it is. The judge passed 36 of the 40 replies and the people 30, so $p_e = (36 \cdot 30 + 4 \cdot 10) / 40^2 = 0.70$: two raters with those pass rates would agree 70% of the time by chance. Then $\kappa = (0.80 - 0.70) / (1 - 0.70) \approx 0.33$.

## What do the disagreements show?

A pattern that one number hides. The judge passed seven replies that the people failed, and all seven are long, at 139 to 188 words. Reading them shows why: each was accurate apart from one hedged offer the policy doesn't make, such as "we may also cover your shipping", in the middle of a long, correct reply. The people read that as a promise, and the rubric didn't say whether it is one.

`R-31` goes the other way. It's a short reply that left out how long a refund takes. The judge failed it, but the criterion is about what the reply promises, not about what it leaves out.

Both problems are in the rubric, not in the model. Say what counts, and run the same 40 replies again:

```python
FAITHFUL_V2 = (
    "Check each sentence of the reply against the policy on its own. "
    "Fail if any sentence offers or hints at something the policy "
    "doesn't, such as 'we may also cover your shipping', however much "
    "of the rest is right. Leaving part of the policy out isn't a fail."
)
calibrate(cases, FAITHFUL_V2, policy)
```

```text
R-22  judge pass, people fail, 173 words
R-26  judge fail, people pass, 81 words
agreement 0.95, kappa 0.87, errors 0
```

Now both sides pass 30 replies, $p_e = (30 \cdot 30 + 10 \cdot 10) / 40^2 = 0.625$, and $\kappa = 0.325 / 0.375 \approx 0.87$. The desk set its bar at a kappa of 0.8 before the first round, so `FAITHFUL_V2` can now gate a change of prompt. `R-22` and `R-26` go back to the support leads: if they're borderline for people too, they belong in the rubric as examples.

## What should I watch out for?

- **People disagree too.** Have each person label the replies on their own first, and compare the two sets with `agreement`. Where they disagree, the rubric is unclear to people as well. Zheng et al. report that strong LLM judges reach "over 80% agreement, the same level of agreement between humans", so people set the ceiling.
- **Length can buy a pass.** Print each disagreement with its length, as `calibrate` does, and look for long replies among the false passes. Then tell the judge what counts, and that length doesn't.
- **A judge comparing two replies favors a position.** When the judge picks the better of two replies, run each pair in both orders, and count a win only when both orders agree.
- **A set with one label can't calibrate anything.** If the judge and the people pass every reply, $p_e = 1$ and kappa is undefined, so `agreement` raises `ZeroDivisionError`. Include failing and borderline replies on purpose.
- **Read the errors, not only the verdicts.** `calibrate` counts refusals, replies cut off by `max_tokens`, and output that fails validation. The [structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs#invalid-outputs) docs also say they "don't guarantee the capitalization of string `enum` and `const` values", so a `"Pass"` fails validation and is counted there. A rising count is a problem with the judge, not with the replies.
- **A changed judge is a new instrument.** Keep the 40 labelled replies, and calibrate again whenever the judge's model, effort, or rubric changes, in the same pull request, as in [Versioning Prompts and Models]({filename}/study-notes/2026-12-07-versioning-prompts-and-models.md).

## When is the judge good enough?

When it clears a bar you set before you measured, on replies like the ones it will grade. Choose the bar from what the score decides: a judge that blocks releases needs more than one that sorts drafts for a person to read. After that, run it on every change, and keep people reading a sample of its verdicts. Demystifying evals notes that once the setup is robust, "it's sufficient to use human review only occasionally". When the replies change a lot, for example after a new model, label a fresh sample and calibrate again.
