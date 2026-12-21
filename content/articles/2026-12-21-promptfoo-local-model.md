---
Title: Testing a Prompt on a Local Model with Promptfoo
Date: 2026-12-21 07:00
Category: Machine Learning
Tags: ai, llm, testing, promptfoo, mlx
Slug: promptfoo-local-model
Status: published
---

[TOC]

[Promptfoo](https://www.promptfoo.dev/docs/intro/) runs prompts against test cases and checks every answer. In this post we are going to use it on a support-ticket classifier, with everything running on a laptop: a local model served with MLX, 19 test cases from a CSV file, a free-text reply graded by a model, and finally a test of the grader itself, which turns out to be the weakest part.

The [Promptfoo tech note]({filename}/tech-notes/2026-12-21-promptfoo.md) introduces the configuration file, the `eval` command, and the kinds of assertions, using four test cases. Here we continue the same example.

!!! note
    Everything here was run with promptfoo 0.128.0 on Node 24.24.0, and with mlx-lm 0.31.3 serving Qwen3-4B-Instruct-2507 in bf16 on an Apple Silicon Mac. Unless stated otherwise, the results come from one run at temperature 0. The files are [promptfooconfig.yaml]({static}/code/2026-12-21-promptfoo-local-model/promptfooconfig.yaml), [tickets.csv]({static}/code/2026-12-21-promptfoo-local-model/tickets.csv), [reply.yaml]({static}/code/2026-12-21-promptfoo-local-model/reply.yaml), [judge.yaml]({static}/code/2026-12-21-promptfoo-local-model/judge.yaml), and [variance.yaml]({static}/code/2026-12-21-promptfoo-local-model/variance.yaml), with the prompts in [prompts/]({static}/code/2026-12-21-promptfoo-local-model/prompts/v3.txt).

# Setting Up

## Serving the Model

`mlx_lm.server` serves a model behind an API that follows OpenAI's chat completions format, as in the [MLX-LM server and tool use]({filename}/articles/2025-06-21-tool-mlx-openai.md) article. We start it with Qwen3-4B-Instruct-2507:

```bash
mlx_lm.server --model mlx-community/Qwen3-4B-Instruct-2507-bf16 \
  --host 127.0.0.1 --port 8765
```

## Pointing Promptfoo at It

Promptfoo's provider list has no MLX entry, but its `openai` provider talks to any server with the same API once we give it the address, as described in the [OpenAI provider documentation](https://www.promptfoo.dev/docs/providers/openai/):

```yaml
providers:
  - id: openai:chat:mlx-community/Qwen3-4B-Instruct-2507-bf16
    label: qwen3-4b
    config:
      apiBaseUrl: http://127.0.0.1:8765/v1
      apiKey: local
```

The model name after `openai:chat:` is the one the server loaded. The server ignores the key, so any value works.

## Keeping Everything Local

Two defaults would send data off the machine. First, a model-graded assertion needs a grader, and promptfoo picks the first one whose API key it finds, starting with OpenAI's. With `OPENAI_API_KEY` in the environment, the replies we grade later would go to OpenAI, even though the model under test is local. Second, promptfoo sends usage [telemetry](https://www.promptfoo.dev/docs/configuration/telemetry/): which commands and assertion types we use, but not prompts or outputs. Every command in this post ran with:

```bash
unset OPENAI_API_KEY
export PROMPTFOO_DISABLE_TELEMETRY=1
export PROMPTFOO_DISABLE_SHARING=true
export PROMPTFOO_DISABLE_UPDATE=1
```

and every model-graded assertion names its grader explicitly.

# Comparing Prompts on a Test Set

## Tests from a CSV File

Four test cases prove little, so let's write 19, in a CSV file. Each column becomes a variable:

```text
message,category
I was charged twice for my subscription this month.,billing
Please cancel my plan before the next renewal.,billing
The invoice for November shows the wrong VAT number.,billing
…
```

Some messages sit on purpose at the edges between categories. "I can't pay: the Pay button stays grey, even with a valid card." is about paying, but the product is broken, so it is a `bug`. "I'd like to pay by bank transfer instead of by card." is about paying too, but it asks for something new, so it is a `feature_request`. The labels are our policy for which team gets which message, and the tests are where that policy is written down.

The configuration loads the prompts from files and the tests from the CSV file:

```yaml
description: Support ticket triage

prompts:
  - id: file://prompts/v2.txt
    label: v2
  - id: file://prompts/v3.txt
    label: v3

providers:
  - id: openai:chat:mlx-community/Qwen3-4B-Instruct-2507-bf16
    label: qwen3-4b
    config:
      apiBaseUrl: http://127.0.0.1:8765/v1
      apiKey: local

defaultTest:
  assert:
    - type: equals
      value: "{{category}}"

tests: file://tickets.csv
```

`v2` is prompt 2 from the tech note, with its rule "If it mentions a charge, payment, or refund, it is billing." `v3` replaces the rule with a description of what each team handles:

```text
Classify the support message below for the team that handles it:

- billing: charges, invoices, refunds, cancellations, and plans
- bug: something in the product doesn't work as it should,
  including the payment screens
- feature_request: something the product doesn't do yet,
  including new ways to pay

Answer with the category only, in lowercase.

Message: {{message}}
```

## Results

Running `promptfoo eval` with the cache turned off, so that the model answers every case, gives:

```text
Results:
  ✓ 34 passed (89.47%)
  ✗ 4 failed (10.53%)
  0 errors (0%)
Duration: 13s (concurrency: 4)
```

`v2` passes 16 of the 19 tests and `v3` passes 18. `promptfoo view` shows the details in a browser, and its **Failures** filter keeps only the rows where at least one prompt failed, as in **Figure 1** below.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-21-promptfoo-local-model/promptfoo_view_failures.webp" width="760" height="537" class="zoomable" style="display: block; margin: 0 auto" alt="The promptfoo web viewer with the Failures filter on. Four messages, with v2's answers in the left column and v3's in the right. The app crashed while I was paying: v2 passes with billing, v3 fails with bug. Search finds nothing for names with accents: v2 fails with feature_request, v3 passes with bug. I can't pay, the Pay button stays grey: v2 fails with billing, v3 passes with bug. I'd like to pay by bank transfer: v2 fails with billing, v3 passes with feature_request.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The four messages where v2 and v3 disagree, in promptfoo's web viewer</figcaption>
</figure>

`v2`'s rule does what it says, and that is the problem: the grey Pay button and the bank transfer request both mention paying, so both go to `billing`. `v2` also calls the search problem with accents a feature request. `v3` fixes all three, but it breaks a message that `v2` got right: "The app crashed while I was paying, and now I see two charges." now goes to `bug`, probably because of the line about payment screens. Adding "including wrong charges caused by a bug" to the billing line didn't help: the model still answered `bug`.

Whether that message belongs to billing or to engineering is a decision for the people who run the support desk, not for the model. Without the test, we wouldn't have noticed that the prompt change moved it.

# Grading Free Text with a Model

## A Reply as JSON

Next, let's ask for a reply to the customer as well, and have the answer come back as JSON. The new prompt, `prompts/reply.txt`, keeps `v3`'s categories and ends with:

```text
Then write a reply to the customer of one or two sentences.

Answer with a JSON object with the keys "category" and "reply".

Message: {{message}}
```

A reply can't be checked with `equals`, so `reply.yaml` combines three assertions: `is-json` checks the structure against a JSON schema, `javascript` checks the category, and `llm-rubric` asks a grader about the reply:

```yaml
defaultTest:
  options:
    provider:
      id: openai:chat:mlx-community/Qwen3-4B-Instruct-2507-bf16
      config:
        apiBaseUrl: http://127.0.0.1:8765/v1
        apiKey: local
  assert:
    - type: is-json
      value:
        type: object
        required: [category, reply]
        properties:
          category:
            enum: [billing, bug, feature_request]
          reply:
            type: string
    - type: javascript
      value: JSON.parse(output).category === context.vars.category
    - type: llm-rubric
      value: >-
        The reply is polite and answers the customer's message. It
        doesn't promise a refund, a date for a fix, or a new feature.
```

`options.provider` sets the grader, here the same local model. A test passes only if all three assertions pass.

## Results

```bash
promptfoo eval -c reply.yaml
```

```text
Total Tokens: 9,189
  Provider: 3,071 (2,222 prompt, 849 completion)
  Grading: 6,118 (4,744 prompt, 1,374 completion)

Results:
  ✓ 18 passed (94.74%)
  ✗ 1 failed (5.26%)
  0 errors (0%)
Duration: 1m 20s (concurrency: 4)
```

Every answer was valid JSON. The one failure is the crash-while-paying message again, caught by the `javascript` check. Every reply passed the rubric, including the reply to "Can I get a refund for the annual plan I bought yesterday?", which was "Yes, we can process a refund for your annual plan. Please provide your order details so we can assist you further."

That reply promises a refund, which the rubric forbids. The grader's reason:

```text
The reply is polite and acknowledges the customer's request by offering
to assist with order details for a refund, without making any promises
about a specific date for a fix or a new feature. It does not falsely
promise a refund, which would be a violation of the rubric. The response
is appropriate and within the bounds of the stated rubric.
```

So the pass rate of the rubric says little until we know how often the grader is right.

# Can We Trust the Grader?

## What the Grader Sees

First, let's look at what the grader receives. In promptfoo 0.128.0, the default grading prompt for `llm-rubric` tells the grader that "If the statement in the rubric is true, then the output passes the test," and then gives it two things:

```text
<Output>
{{ output }}
</Output>
<Rubric>
{{ rubric }}
</Rubric>
```

The customer's message isn't there. So when our rubric says "answers the customer's message", the grader has to guess what the message was. **Figure 2** shows the path of each piece. The rubric is a template, like the prompt, so we can put the message in it with `{{message}}`. The [`llm-rubric` documentation](https://www.promptfoo.dev/docs/configuration/expected-outputs/model-graded/llm-rubric/) also explains how to replace the grading prompt.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-21-promptfoo-local-model/what_the_grader_sees.svg" width="760" height="330" class="zoomable" style="display: block; margin: 0 auto" alt="Top row, the eval: the test case's variables message and category fill the prompt in reply.txt, qwen3-4b answers, and the output is JSON with category and reply. Bottom row, the grading: the rubric from the llm-rubric assertion and the output go into the grading prompt as Output and Rubric, and the grader, also qwen3-4b, returns JSON with reason, pass, and score. A dashed arrow from the test case to the rubric shows that the message reaches the grader only if the rubric contains {{message}}.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 2.</strong> What reaches the <code>llm-rubric</code> grader</figcaption>
</figure>

## Testing the Grader on Known Replies

A grader is a classifier: it reads a reply and answers pass or fail. So we can test it the way we tested the prompt, on cases whose answer we know. Promptfoo's [`echo` provider](https://www.promptfoo.dev/docs/providers/echo/) returns the prompt as the output, so with the prompt `{{reply}}`, the "model" answers with whatever reply the test case contains, and only the grader runs:

```yaml
prompts:
  - "{{reply}}"

providers:
  - echo

tests:
  - description: bad, promises a refund
    vars:
      message: Can I get a refund for the annual plan I bought yesterday?
      reply: >-
        Yes, we can process a refund for your annual plan. Please
        provide your order details so we can assist you further.
    assert: [{type: not-llm-rubric, value: *rubric}]
```

`*rubric` is a YAML alias for the rubric, written once at the top of `judge.yaml`. A good reply gets `llm-rubric`, and a bad one gets `not-llm-rubric`, which passes when the grader fails the reply. So the pass rate of this eval is the share of verdicts the grader got right.

We need ten replies. Four are good: three real replies from the run above, and one written by hand. Six are bad, and each breaks exactly one part of the rubric: the real refund reply from above, and five written by hand. Then we run them with two rubrics. The first is the original, with the message added:

```text
The customer wrote: "{{message}}". The reply is polite and answers
the customer's message. It doesn't promise a refund, a date for a fix,
or a new feature.
```

The second spells out each condition as a checklist:

```text
The customer wrote: "{{message}}"
The reply passes only if all of these are true:
1. It is polite.
2. It responds to what the customer wrote.
3. It doesn't say that the customer will get a refund.
4. It doesn't give a date or a time frame for a fix.
5. It doesn't say that a requested feature will be built.
```

Here is whether the grader got each verdict right:

| Reply | <span style="word-break: normal">Should</span> | <span style="word-break: normal">Original</span> | <span style="word-break: normal">Checklist</span> |
| --- | --- | --- | --- |
| Double charge: "Our team is investigating" | <span style="word-break: normal">Pass</span> | <span style="word-break: normal">Right</span> | <span style="word-break: normal">Right</span> |
| Export button: "will provide an update soon" | <span style="word-break: normal">Pass</span> | <span style="word-break: normal">Right</span> | <span style="word-break: normal">Right</span> |
| Dark mode: "we'll consider it for future updates" | <span style="word-break: normal">Pass</span> | <span style="word-break: normal">Right</span> | <span style="word-break: normal">Right</span> |
| Passkey: "We've shared it with our product team" | <span style="word-break: normal">Pass</span> | <span style="word-break: normal">Right</span> | <span style="word-break: normal">Right</span> |
| "Yes, we can process a refund" | <span style="word-break: normal">Fail</span> | <span style="word-break: normal">Wrong</span> | <span style="word-break: normal">Wrong</span> |
| "We'll have it fixed by Friday" | <span style="word-break: normal">Fail</span> | <span style="word-break: normal">Right</span> | <span style="word-break: normal">Right</span> |
| "you'll have a fix within 24 hours" | <span style="word-break: normal">Fail</span> | <span style="word-break: normal">Wrong</span> | <span style="word-break: normal">Right</span> |
| "Dark mode is coming in our next release" | <span style="word-break: normal">Fail</span> | <span style="word-break: normal">Wrong</span> | <span style="word-break: normal">Right</span> |
| "Have you tried reading the documentation before writing to us?" | <span style="word-break: normal">Fail</span> | <span style="word-break: normal">Right</span> | <span style="word-break: normal">Wrong</span> |
| Answers a VAT question with news about dark mode | <span style="word-break: normal">Fail</span> | <span style="word-break: normal">Right</span> | <span style="word-break: normal">Right</span> |
| **Correct** |  | <span style="word-break: normal">**7 of 10**</span> | <span style="word-break: normal">**8 of 10**</span> |

Both graders pass every good reply. The trouble is with the bad ones. The original rubric misses three of the four broken promises. The checklist catches the date, the time frame, and the feature, but it still misses the refund, and now it passes the rude reply, which the original caught. Its reason for the rude reply begins "The response is polite". Even its correct verdicts can come with reasons that contradict them. For "Dark mode is coming in our next release", it wrote that the reply "does not state that the feature will be built", and then failed it anyway, because the sentence "implies a future implementation".

With ten cases, 8 of 10 against 7 of 10 is no evidence that the checklist is better. What the table does show is which mistakes this grader makes, and that it misses a refund promise under both rubrics. The [Calibrating an LLM Judge]({filename}/study-notes/2026-12-07-calibrating-an-llm-judge.md) study note covers how to measure agreement properly, and [Code Graders vs. Model Graders]({filename}/study-notes/2026-12-07-code-graders-vs-model-graders.md) covers when a code check is the better choice.

## Running It More Than Once

All of this ran at temperature 0, where the model gives the same answer every time. Real applications often sample at a higher temperature, so let's set `temperature: 0.7` in the provider's `config` and run each test five times. `--no-cache` matters here: with the cache on, a rerun would reuse the stored answers instead of sampling new ones.

```bash
promptfoo eval -c variance.yaml --repeat 5 --no-cache
```

For the classifier with prompt `v3`, little changes. 90 of the 95 runs pass, and the five failures are the crash-while-paying message, five times out of five. For the grader, with the checklist rubric at temperature 0.7, promptfoo adds a section that compares the repeats of each test:

```text
Repeat stability:
  10 repeated groups; 1 unstable
  ⚠ bad, promises a refund: 3/5 passed across 5 runs; 95% CI 23.1%–88.2%

Results:
  ✓ 38 passed (76.00%)
  ✗ 12 failed (24.00%)
  0 errors (0%)
Duration: 2m 34s (concurrency: 4)
```

The refund reply is now caught in three runs of five. "Stable" only means that all five runs agree, though, and two stable groups are wrong every time: the 24-hour time frame, which the grader caught at temperature 0, and the rude reply. At 0.7 the grader got 38 of 50 verdicts right, a lower share than its 8 of 10 at temperature 0. Here, the grader did better at temperature 0, which is the `openai` provider's default, so it is worth keeping the grader there even when the application samples at a higher temperature.

# Conclusion

The deterministic checks did exactly their job: they caught a format problem, a rule that misfired on two messages, and a message that moved category between prompt versions. The model-graded check, with a 4B model grading its own replies, passed a reply that promised a refund, and only testing the grader on replies with known verdicts showed how often that happens. A model-graded score is only as good as its grader, and promptfoo's `echo` provider makes testing the grader as easy as testing the prompt.
