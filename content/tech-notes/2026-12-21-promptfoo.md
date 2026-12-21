---
Title: Promptfoo
Date: 2026-12-21 07:00
Category: Computer Science
Tags: cs, ai, llm, testing, promptfoo, tech-notes
Slug: promptfoo
Status: published
---

**Promptfoo is a command-line tool that runs your prompts against a set of test cases and checks every answer, like unit tests for an LLM application.** You list prompts, models, and test cases in a YAML file, and promptfoo runs every combination and reports which checks pass. See the [promptfoo documentation](https://www.promptfoo.dev/docs/intro/). It is open source under the MIT license, and its [README](https://github.com/promptfoo/promptfoo) says it remains so now that the company is part of OpenAI. The commands here were run with promptfoo 0.128.0, against Qwen3-4B-Instruct-2507 served on this machine.

## What problem does it solve?

You have a prompt that sorts support messages into `billing`, `bug`, or `feature_request`, and code that routes each message by the answer. You reword the prompt, try two messages in a chat window, and both answers look right. A week later the routing breaks, because the model now answers `Classification: Billing` instead of `billing`. Nothing told you, because nothing checked.

Promptfoo turns "try it in a chat window" into a test suite. It runs each prompt on each test case, checks each answer, and shows the results side by side, so a change that breaks something shows up before you ship it.

## How do I use it?

Promptfoo runs on Node.js. Version 0.128.0 needs Node 22.22.2 or a later 22.x, 24.15 or a later 24.x, or Node 26 and newer. Create a starter configuration in an empty folder:

```bash
npx promptfoo@latest init --no-interactive
```

This writes `promptfooconfig.yaml` and a `README.md`. Replace the configuration with the two prompts to compare, the model, and the test cases:

```yaml
description: Support ticket triage

prompts:
  - |-
    Classify this support message as billing, bug, or
    feature_request.

    Message: {{message}}
  - |-
    Classify the support message below as billing, bug, or
    feature_request. If it mentions a charge, payment, or refund,
    it is billing. Answer with the category only, in lowercase.

    Message: {{message}}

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

tests:
  - vars:
      message: I was charged twice for my subscription this month.
      category: billing
  - vars:
      message: The export button does nothing when I click it.
      category: bug
  - vars:
      message: Could you add a dark mode to the dashboard?
      category: feature_request
  - vars:
      message: >-
        The app crashed while I was paying, and now I see two charges.
      category: billing
```

- **`prompts`** are templates. `{{message}}` is filled in from each test case.
- **`providers`** are the models. This one is a local server that speaks OpenAI's API, which is why it uses the `openai:chat:` provider with `apiBaseUrl`. For OpenAI itself, you would write `openai:chat:` and a model name, and set `OPENAI_API_KEY`. The [providers list](https://www.promptfoo.dev/docs/providers/) covers Anthropic, Ollama, Bedrock, and others.
- **`tests`** set the variables of each case. **`defaultTest`** adds its assertions to every test, here that the answer equals the expected category.

Run the evaluation from the same folder:

```bash
npx promptfoo@latest eval
```

It prints a table of every answer, then a summary:

```text
Results:
  ✓ 4 passed (50.00%)
  ✗ 4 failed (50.00%)
  0 errors (0%)
Duration: 7s (concurrency: 4)
```

Each prompt runs on each test, so two prompts and four tests make eight results (**Figure 1**).

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-21-promptfoo/results_matrix.svg" width="760" height="384" class="zoomable" style="display: block; margin: 0 auto" alt="A grid with one row per test case and one column per prompt. Prompt 1 fails all four tests, answering Classification: Billing, Classification: bug, Classification: feature_request, and Classification: Billing followed by a paragraph explaining why. Prompt 2 passes all four, answering billing, bug, feature_request, and billing.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Prompt 1 picks the right category every time, but wraps it in words that the routing code can't use. Only a check that compares the whole answer catches that.</figcaption>
</figure>

`npx promptfoo@latest view` opens the same results in a browser, at `localhost:15500` by default. When any test fails, `eval` exits with code 100, so a CI job that runs it fails too. See the [command-line reference](https://www.promptfoo.dev/docs/usage/command-line/).

## What can a test check?

Each assertion has a `type` and a `value`. There are two kinds, listed in the [assertions reference](https://www.promptfoo.dev/docs/configuration/expected-outputs/):

| <span style="word-break: normal">Kind</span> | Examples | Use it for |
| --- | --- | --- |
| <span style="word-break: normal">Deterministic</span> | `equals`, `contains`, `regex`, `is-json`, `javascript`, `python` | Formats, exact answers, anything code can decide |
| <span style="word-break: normal">Model-graded</span> | `llm-rubric`, `factuality`, `answer-relevance` | Tone, helpfulness, and other qualities of free text |

`llm-rubric` sends the answer and a rubric that you write, such as "The reply is polite and doesn't promise a refund", to a *grader* model, which returns pass or fail with a reason. Any type can be negated with a `not-` prefix, as in `not-contains`. When a test has several assertions, it passes only if all of them pass, unless you give the test a `threshold` score.

## What should I watch out for?

- **A model-graded check uses a grader you may not have chosen.** By default, promptfoo picks the first grader whose API key it finds, starting with OpenAI. So with `OPENAI_API_KEY` set, your outputs go to OpenAI for grading, even when the model under test runs locally. Choose the grader with `defaultTest.options.provider` or `--grader`. See [model-graded metrics](https://www.promptfoo.dev/docs/configuration/expected-outputs/model-graded/).
- **The grader can be wrong.** A small grader can pass a reply that breaks the rubric, and its default prompt shows it only the answer and your rubric, not the question. Test the grader on answers whose verdict you know before you trust its scores.
- **Results are cached.** Promptfoo stores each model response on disk for 14 days by default, so rerunning an unchanged test doesn't call the model again. Pass `--no-cache` when you measure how answers vary, or after changing the model behind the same name. See [caching](https://www.promptfoo.dev/docs/configuration/caching/).
- **The `openai` provider defaults to temperature 0** for models that don't reason. That makes runs repeatable, but your application may use a higher temperature. Set the same `temperature` in the provider's `config`, and run `eval --repeat 5` to see which tests pass only some of the time.
- **Four tests prove little.** Prompt 2 passes all four here, but on 19 messages it fails three. Add every misrouted message you find as a new test.
- **Promptfoo sends usage telemetry by default.** It reports the commands and assertion types you use, not prompts or outputs. Set `PROMPTFOO_DISABLE_TELEMETRY=1` to turn it off, as described in [telemetry](https://www.promptfoo.dev/docs/configuration/telemetry/). `promptfoo share` uploads results to promptfoo's cloud by default, so don't run it on private data.

[Testing a Prompt on a Local Model with Promptfoo]({filename}/articles/2026-12-21-promptfoo-local-model.md) continues this example with 19 messages, a model-graded reply, and a test of the grader itself.

## When is it worth it?

- **Code depends on the model's answer**, as with routing by category or parsing JSON.
- **You are changing a prompt or a model** and want to know what else changes.
- **You want a check in CI** that fails when a prompt stops doing its job.

For a prompt you use once in a chat, a test suite is overkill. For a prompt in production, start with five real messages and an `equals` or `is-json` check, run `promptfoo eval` on every change, and add a model-graded check only once you have tested its grader.
