---
Title: Versioning Prompts and Models
Date: 2026-12-07 14:00
Category: Computer Science
Tags: cs, ai, llm, api, study-notes
Slug: versioning-prompts-and-models
Status: published
Series: CCDV-F Domain 2: Applications and Integration
---

**Versioning prompts and models means keeping everything that shapes Claude's output, the model ID, the prompt, and settings such as effort, in files under version control, so that every environment runs the same thing and every change passes review and an eval first.** See [Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests) and the [models overview](https://platform.claude.com/docs/en/models/overview) in the Claude docs.

The examples continue the support desk from [Realtime vs. Batch Requests]({filename}/study-notes/2026-12-07-realtime-vs-batch-requests.md), with Claude Opus 5.5 and the Python SDK `anthropic` 2.17.0. They rewrite its `label_params` to read a config file.

## What problem does it solve?

Suppose the desk's reply code once took its model from an environment variable, `os.environ.get("CLAUDE_MODEL", "claude-opus-5")`. To try the new model, someone sets `CLAUDE_MODEL=claude-opus-5-5` in production only. No code changes and nobody reviews anything, yet production now runs a different model from staging.

It also runs at a different effort level. The reply request doesn't set `effort`, and the [default](https://platform.claude.com/docs/en/build-with-claude/effort) is `high` on Claude Opus 5 but `medium` on Claude Opus 5.5. When the replies start to read differently, the Git history shows nothing, and staging can't reproduce it.

## What belongs under version control?

Everything that changes what Claude does, except secrets:

| What | Where it lives | Why |
| --- | --- | --- |
| <span style="word-break: normal">Model ID</span> | <span style="word-break: normal">The config file</span> | Every model ID, including dateless ones such as `claude-opus-5-5`, is a pinned snapshot, so the model changes only when this line does |
| <span style="word-break: normal">Effort, <code style="overflow-wrap: normal; word-break: normal">max_tokens</code>, tools, output schema</span> | <span style="word-break: normal">The config file</span> | Defaults differ between models, and a lower cap can cut replies off |
| <span style="word-break: normal">Prompt</span> | <span style="word-break: normal">The config file, or a file it names</span> | Any edit can change every output |
| <span style="word-break: normal">SDK version</span> | <span style="word-break: normal">The lockfile</span> | The SDK sets the `anthropic-version` header |
| <span style="word-break: normal">Eval cases and baseline</span> | <span style="word-break: normal">The repository, next to the config</span> | The gate needs them to judge a change |
| <span style="word-break: normal">API key</span> | <span style="word-break: normal">A secret store, one for each environment</span> | Each workspace keeps its own files, batches, and prompt caches, and can have its own limits |

The API key is the only thing that should differ between environments. Give each environment its own [workspace](https://platform.claude.com/docs/en/manage-claude/workspaces) and key, and set lower spend and rate limits on staging, so a bug there can't use up what production needs.

## How do I keep the settings in one place?

Put them in one file that every environment reads. `config/labeler.toml`:

```toml
# Everything that shapes the labels. Change it in a pull request.
model = "claude-opus-5-5"
effort = "low"
max_tokens = 1024
prompt = """
Label this support ticket as billing, delivery, damaged, or other.
Reply with the label only.

{text}"""
```

`labeler.py` reads it with `tomllib`, which is in the standard library from Python 3.11. Nothing in it reads an environment variable:

```python
import tomllib
from pathlib import Path

CONFIG = tomllib.loads(Path("config/labeler.toml").read_text())


def label_params(ticket: dict) -> dict:
    prompt = CONFIG["prompt"].format(text=ticket["text"])
    return {
        "model": CONFIG["model"],
        "max_tokens": CONFIG["max_tokens"],
        "output_config": {"effort": CONFIG["effort"]},
        "messages": [{"role": "user", "content": prompt}],
    }


def text_of(message) -> str:
    return "".join(b.text for b in message.content if b.type == "text")
```

A model upgrade is now a one-line pull request, and the Git history shows who changed what and when.

## How do I gate a change?

Review alone can't tell whether a new prompt or model labels tickets better. An eval can. `evals/labels.jsonl` holds tickets with the label a person gave them, including hard cases such as a ticket that is both late and damaged. `evals/baseline.json` holds the accuracy for each label from the last accepted run. `eval_labels.py` labels every case, compares each label's accuracy with the baseline, and fails if any label drops:

```python
import json
import sys
from collections import Counter

import anthropic

from labeler import label_params, text_of

client = anthropic.Anthropic()


def score(cases: list[dict]) -> dict[str, float]:
    right, total = Counter(), Counter()
    for case in cases:
        response = client.messages.create(**label_params(case))
        answer = text_of(response).strip().lower()
        total[case["label"]] += 1
        right[case["label"]] += answer == case["label"]
    return {label: right[label] / total[label] for label in total}


def main() -> int:
    cases = [json.loads(line) for line in open("evals/labels.jsonl")]
    baseline = json.load(open("evals/baseline.json"))
    failed = False
    for label, accuracy in sorted(score(cases).items()):
        drop = accuracy < baseline[label]
        failed |= drop
        line = f"{label:9} {accuracy:.2f}  baseline {baseline[label]:.2f}"
        print(line + ("  DROP" if drop else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
```

Grading by exact match suits a task with a fixed set of answers, and Anthropic's eval guide prefers many automatically graded cases over a few graded by hand. Run the script in CI for every pull request that changes the config, the prompt, or the lockfile, with a key from an eval workspace. A non-zero exit fails the check and blocks the merge.

In this example the API's responses are scripted, so the run is repeatable. Two more `damaged` tickets came back as `other`:

```text
billing   1.00  baseline 1.00
damaged   0.40  baseline 0.80  DROP
delivery  1.00  baseline 1.00
other     0.80  baseline 0.80
```

When a change improves a label on purpose, update `baseline.json` in the same pull request, so the reviewer sees the new numbers. For thousands of cases, send them as a [batch]({filename}/study-notes/2026-12-07-realtime-vs-batch-requests.md) at half price, since nobody waits for the result.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-07-versioning-prompts-and-models/one_config_every_environment.svg" width="760" height="300" class="zoomable" style="display: block; margin: 0 auto" alt="A pull request that changes config/labeler.toml goes to the eval gate, which compares each label's accuracy with the baseline and blocks the merge if any label drops. After the merge, the one config file, with the model, effort, max_tokens, and prompt, is read by development, staging, and production alike. Each environment has only its own API key and workspace.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The environments share one reviewed file and differ only in their keys. A change reaches any of them only after the eval passes.</figcaption>
</figure>

## What should I watch out for?

- **An environment variable that picks a model is a release without review.** Use environment variables only for what really differs between environments, such as the API key.
- **A new model brings new defaults.** Set `effort` explicitly. When you change models, the effort docs advise running "an effort sweep on your own evals rather than carrying settings over from an earlier model".
- **Upgrading the SDK can change the API version.** `anthropic` 1.17.0 sends `anthropic-version: 2023-06-01`, and 2.0.0 and later send [`2026-10-21`](https://platform.claude.com/docs/en/api/versioning), which rejects `temperature`, `top_p`, and `top_k` on every model. Pin the SDK in your lockfile, for example with [uv]({filename}/tech-notes/2026-11-16-uv.md), and send an upgrade through the same gate.
- **Model IDs retire.** Anthropic gives at least 60 days' notice before it retires a publicly released model, and after that, requests return 404 `not_found_error`. Amazon Bedrock and Claude Models on Google Cloud (Google managed) set their own dates. Watch [model deprecations](https://platform.claude.com/docs/en/about-claude/model-deprecations), and move to the replacement through the same gate.
- **One overall score can hide a drop.** In the run above, overall accuracy went from 0.90 to 0.80, which a single threshold of 0.80 would still pass. Per label, `damaged` halved.
- **An output you can't trace can't be explained.** Store the response's `model` field and the config's Git commit with each label, so every result points to the change that produced it.
- **Claude Code has its own configuration.** Commit the team's `CLAUDE.md`, settings, and rules, and keep personal ones out of the repository. See [Claude Code Memory]({filename}/tech-notes/2026-12-05-claude-code-memory.md) and [Claude Code Rules]({filename}/tech-notes/2026-12-05-claude-code-rules.md).

## When is it worth it?

From the first prompt that reaches production. Put the model ID, effort, `max_tokens`, and prompt in one reviewed file, pin the SDK in the lockfile, and keep only the API key different between environments. Then let every pull request that touches any of them pass an eval, label by label, before it merges.

For the support desk, a model upgrade becomes a one-line pull request, and the reviewer reads the eval results before it ships.
