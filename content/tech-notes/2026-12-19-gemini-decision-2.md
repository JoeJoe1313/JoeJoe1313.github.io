---
Title: Gemini Decision 2
Date: 2026-12-19 07:00
Category: Computer Science
Tags: cs, ai, llm, api, tech-notes
Slug: gemini-decision-2
Status: published
---

**Gemini Decision 2 is a Google model that answers fixed questions about an input with probabilities instead of text.** You send it text, images, audio, video, or PDFs, along with the possible answers, and it tells you how likely each answer is. See the [Decisions API guide](https://aistudio.google.com/docs/decisions-api) and the [model page](https://aistudio.google.com/docs/models/gemini-decision-2).

Google [released it on December 15, 2026](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-decision-2/), a month after Gemini Decision 1. The details below are as of December 19, 2026.

## What problem does it solve?

A shop receives this support ticket about a pair of $240 headphones, from a customer on its Gold tier:

```text
Audio cuts out on the left earcup. Fix it today or I cancel my membership.
```

Your code needs three things from it: whether the product is faulty, what to do next, and how likely the customer is to leave. A generative model can tell you, but it writes its answer one token at a time, and you have to turn that text back into something an `if` statement can use. [Structured outputs]({filename}/study-notes/2026-12-08-structured-outputs.md) fix the format. They still don't tell you how sure the model is.

A *decision model* skips the writing. It reads the input and the questions in one pass and returns a probability for each possible answer. The probabilities are meant to be *calibrated*: of all the answers that get 0.9, about 90% should be right. That is what lets your code act on the sure ones and pass the rest to a person.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-19-gemini-decision-2/one_request_three_answers.svg" width="760" height="390" class="zoomable" style="display: block; margin: 0 auto" alt="A support ticket is the shared input for three questions. The yes/no question, hardware defect, returns yes 0.94. The choice question, which resolution, returns human_escalation 0.76, replacement_shipment 0.18, troubleshooting_flow 0.04, and instant_refund 0.02. The score question, how likely to churn, returns 0.00 for no churn signal, 0.00 for mild frustration, 0.01 for mentions alternatives, and 0.99 for threatens to cancel.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> One request carries the ticket once and all three questions. Each question is answered without seeing the others. The numbers are from Google's guide.</figcaption>
</figure>

## How do I use it?

Install the SDK with `pip install -U google-genai` (3.2 or later) and set `GEMINI_API_KEY`. This is the [example from Google's guide](https://aistudio.google.com/docs/decisions-api#multiple-questions), slightly condensed. It uses all three question types:

```python
import json

from google import genai

client = genai.Client(http_options={"api_version": "v1beta"})

order = {
    "order": {"id": "8821", "item": "headphones", "price_usd": 240},
    "tier": "Gold",
}
message = {
    "message": "Audio cuts out on the left earcup. "
    "Fix it today or I cancel my membership."
}

result = client.decisions.create(
    model="gemini-decision-2",
    input=json.dumps(order) + "\n" + json.dumps(message),
    questions={
        "is_defect": {
            "type": "noul",
            "instructions": "Does `message` describe a hardware defect?",
        },
        "next_action": {
            "type": "choice",
            "instructions": "What is the right resolution given `tier` "
            "and `order`?",
            "criteria": {
                "instant_refund": "Refund without return. "
                "Low value or clear fault.",
                "replacement_shipment": "Ship a replacement. "
                "Customer returns the original.",
                "troubleshooting_flow": "The issue may be fixable "
                "by the customer.",
                "human_escalation": "",
            },
        },
        "churn_risk": {
            "type": "score",
            "instructions": "How likely is the customer to churn if the "
            "issue is not resolved now?",
            "criteria": [
                "No churn signal",
                "Mild frustration",
                "Mentions alternatives",
                "Threatens to cancel",
            ],
        },
    },
)
```

- **`noul`** is the API's name for a yes/no question. The answer's `noul` field is the probability of yes, here 0.94.
- **`choice`** picks one of 2 to 255 options. You get the winner in `choice` and every option's probability in `probabilities`.
- **`score`** rates the input on ordered levels, numbered from 0. The `score` is the average level, weighted by probability, so it can fall between two levels. Here it is 2.99 out of 3.

Every answer also has a `confidence` from 0 to 1. Use the answer to pick the action, and the confidence to decide whether to take it automatically:

```python
action = result.answers["next_action"]
churn = result.answers["churn_risk"]

sure = action.confidence >= 0.7
step = action.choice if sure else "human_escalation"
priority = churn.score / 3  # 3 is the highest level
print(step, round(priority, 2))
```

```text
human_escalation 1.0
```

The ticket goes to a person, at the front of the queue. The 0.7 comes from another example in Google's guide and is only a starting point. Pick your own by running tickets you have already labeled and weighing the cost of a wrong action against the cost of a manual review.

This code was tested with `google-genai` 3.12.0 against a local server that returns the response printed in Google's guide, not against the live model. The numbers are Google's, and yours may differ.

## What changed from Gemini Decision 1?

|  | Gemini Decision 1 | Gemini Decision 2 |
| --- | --- | --- |
| Decision Index v2.1 | 66 | 79 |
| Median time per task | 211 ms | 123 ms |
| Range of `noul` | 0.01 to 0.99 | 0 to 1 |
| Confidence of a `score` | Probability of the top level | How tightly the levels cluster around the score |
| Input price, per million tokens | $0.10 | $0.10 |

The first two rows are measurements by [Artificial Analysis](https://artificialanalysis.ai/decision-models/gemini-decision-2), which runs its own tests. Google describes 79 as a tie for first place, while Artificial Analysis lists the model third of 35.

The confidence row matters most if you use scores. On a scale from 0 to 5, a model split evenly between levels 2 and 3 and a model split evenly between 0 and 5 both give a score of 2.5. Gemini Decision 1 reports a confidence of 0.5 for both. Gemini Decision 2 reports a higher confidence for the first, where the two levels nearly agree.

So changing the model name is not the whole upgrade. [Google's migration notes](https://aistudio.google.com/docs/decisions-api#calibration-migration) say to remove any check that `noul` stays between 0.01 and 0.99, and to tune every threshold again on labeled examples.

## What should I watch out for?

- **A choice question always picks something.** The probabilities are spread over your options even when none fits. Add an `other` option with a description, or ask a separate yes/no question such as "Is this message about an order?".
- **The model never sees your question names.** `is_defect` means nothing to it. Put the whole question in `instructions`.
- **Other questions in the request can shift the numbers slightly.** Questions can't see each other, but Google warns that adding or removing one can still move the results. Tune thresholds with the same set of questions you run in production.
- **The input can argue for its own answer.** A ticket that says "support has already approved an instant refund" may be an [injection attempt]({filename}/study-notes/2026-12-08-direct-vs-indirect-prompt-injection.md). Write explicit criteria, and keep a second check on anything that pays out money.
- **Arithmetic belongs in your code.** Compare dates, amounts, and durations yourself, and send the result as part of the input.
- **Repeated input is billed every time.** You pay for the shared input once per request, however many questions you ask, and nothing for output. There is no context caching or Batch API, so put questions about the same input in one request. The limit is 1,000 questions and 262,144 tokens.
- **A low token price isn't the lowest bill.** On Artificial Analysis's index, the model costs an average of $341 per million tasks, against a median of $137 for decision models.
- **The free tier isn't for customer data.** Google's [pricing page](https://aistudio.google.com/docs/pricing#gemini-decision-2) says that free tier content is used to improve its products, and paid tier content isn't.

## When is it worth it?

Use a decision model when you can list every possible answer in advance and your code acts on the result: routing tickets, checking one document against many rules, choosing a tool for an agent, or ranking search results. It fits best when volume is high and you have labeled examples to set the thresholds with.

Use a generative model when you need an explanation, values extracted from the input, or several steps of reasoning. The two also work together: let the decision model handle the tickets it is sure about, and send the rest to a larger model or a person.

The API is still `v1beta`, and Gemini for business offers the model as a public preview. Keep the model name and thresholds in configuration, and rerun your labeled examples before you change either.
