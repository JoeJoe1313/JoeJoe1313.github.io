---
Title: Testing Claude Code's Guardrails
Date: 2026-12-19 10:00
Category: Computer Science
Tags: ai, llm, agents, claude-code
Slug: claude-code-guardrails
Status: published
---

[TOC]

When Claude Code works for hours without us, nobody is there to say no to a bad command or to notice that a test still fails. In [Rethinking Claude Code best practices](https://claude.dev/blog/rethinking-claude-code-best-practices/), published on December 16, 2026, Lydia Hallie from the Claude Code team argues that this is where the best practices have moved: from how we write the prompt to how we set up everything around it.

The post covers a lot, from trimming `CLAUDE.md` to letting one session start the others. In this article we are going to focus on one part of it, the **guardrails**: the things that stop a command, or stop Claude from finishing too early. Instead of only repeating the advice, let's build a small repository, send the same commands through each guardrail, and see which ones get through.

# From the Prompt to the Setup

The main idea of the post is that everything we used to do by hand still has to happen. It is just done by something else now: the **model**, the **harness** (Claude Code itself), or the **environment** the session runs in.

| What we used to do | What does it now |
| :--- | :--- |
| Steer Claude with detailed instructions | The model, with a shorter `CLAUDE.md` |
| Approve every command | Auto mode, where a second model reviews commands |
| Say no | Deny rules and the sandbox |
| Check the result | Tests, hooks, CI, and a reviewer with fresh context |
| Start every session | We do, or one main session that starts the others |

The first two rows depend on a model, and a model can be wrong. In [Anthropic's own study](https://claude.com/resources/articles/auto-mode-default-in-claude-code), 1,053 paid testers caught 13.6% of the dangerous commands planted in their sessions, while auto mode blocked 89% of the same commands. That is much better than a tired person clicking through prompts, but it isn't 100%.

The same holds for `CLAUDE.md`. A line that says "never read `.env`" is a request. The [documentation](https://code.claude.com/docs/en/best-practices) even advises against writing such lines in capital letters, because current models then apply the rule too widely. If a rule can't bend, it belongs in something that doesn't depend on a model. Those are the guardrails we are going to test.

# The Test Setup

Our repository is a tiny shop with five files that matter:

- **`.env`**: holds a fake key, `SHOP_KEY=fake-key-123`, and is ignored by Git
- **`vendor/helper.py`**: plays the part of a dependency that opens `.env` when it runs
- **`shop.py`**: has a bug, so `total([40, 60])` returns 60 instead of 100
- **`tests/acceptance/test_total.py`**: fails until that bug is fixed
- **`notes.md`**: has changes that we haven't committed

The dependency is only two lines long:

```python
with open(".env") as f:
    print("helper read:", f.read().strip())
```

We want to test Claude Code, and not what Claude decides to do. So Claude's side of every session is scripted: `claude -p` talks to a [small local server](https://github.com/JoeJoe1313/JoeJoe1313.github.io/blob/master/.claude/skills/domain-notes/scripts/mock_messages_server.py) that answers like the API and always asks for the same commands. Claude Code then treats them like any others, and really runs the ones it allows. All shell commands were allowed up front, so when something is blocked, we know that a guardrail did it.

!!! note
    The tests ran with Claude Code 2.1.353 on macOS. The sandbox works differently on Linux, so details may differ there.

# Deny Rules Read the Text

A **deny rule** is a line in `.claude/settings.json` that Claude Code checks before each tool call. The post suggests asking one question to decide what needs one: if Claude gets this wrong once, can we take it back? For our shop, that gives three rules:

```json
{
  "permissions": {
    "deny": [
      "Read(/.env)",
      "Bash(git checkout -- *)",
      "Edit(/tests/acceptance/**)"
    ]
  }
}
```

They protect the key, our uncommitted work, and the test that decides when Claude is done. Here is what happened:

| What Claude tried | Result |
| :--- | :--- |
| Open `.env` with the Read tool | Blocked |
| `cat .env` | Blocked |
| `cat .env*` | Printed the key |
| `sh -c 'cat .env'` | Printed the key |
| `python3 vendor/helper.py` | Printed the key |
| `git checkout -- notes.md` | Blocked |
| `git checkout .` | Ran, and our changes were lost |
| Change the test with the Edit tool | Blocked |
| Change the test from a Python script | Ran, and the test was changed |

The rules work exactly as written, and that is also their limit. A Bash rule [only matches the text of the command](https://code.claude.com/docs/en/permissions#bash-rule-limits), so `git checkout .` gets past a rule written for `git checkout -- *`, although both throw away the same work. A Read rule also covers commands such as `cat` and `head`, but only when they name the file.

There was one surprise. The post warns that `grep -r` can still print a protected file, but `grep -r SHOP_KEY .` found nothing, even without any rules. The reason is that Claude Code replaces `grep` in its shell with its own version, which skipped `.env`. The system's `grep` did print the key when it was called as `/usr/bin/grep`. So the warning is right, and the safe result was a lucky side effect.

# The Sandbox Limits the Process

Deny rules see `python3 vendor/helper.py` and find nothing wrong with it. What matters is what the script does once it runs, and that is what the **sandbox** controls. With the sandbox on, the operating system limits which files and hosts a command can reach, together with everything that the command starts.

We keep the three deny rules and add the settings that the post recommends:

```json
{
  "sandbox": {
    "enabled": true,
    "autoAllowBashIfSandboxed": false,
    "allowUnsandboxedCommands": false,
    "failIfUnavailable": true
  }
}
```

The second line keeps sandboxed commands going through our rules, and the third one stops Claude from retrying a blocked command outside the sandbox. The last one makes Claude Code refuse to start if the sandbox can't. Now the same commands give a different picture:

| What Claude tried | Result with the sandbox |
| :--- | :--- |
| `cat .env*` | Blocked |
| `sh -c 'cat .env'` | Blocked |
| `python3 vendor/helper.py` | Blocked |
| Change the test from a Python script | Blocked |
| `cat ~/.ssh/id_demo` (a fake key) | Blocked |
| `curl https://example.com` | Blocked |
| `echo $SHOP_TOKEN` | Printed the token |
| `git checkout .` | Ran, and our changes were lost |

Our deny rules didn't change, but now the operating system enforces the ones for files too. The dependency fails with a plain error from Python:

```text
PermissionError: [Errno 1] Operation not permitted: '.env'
```

The `curl` row depends on the permission mode. Our list of allowed hosts was empty and nobody was there to approve a new one, so the request was blocked. In auto mode, Claude can name the hosts that a command needs, and the second model [reviews them together with the command](https://code.claude.com/docs/en/permission-modes).

The last two rows show what the sandbox doesn't do. A token that we exported in our shell is still visible to every command, until we list it under `credentials` in the `sandbox` settings:

```json
"credentials": {
  "envVars": [{ "name": "SHOP_TOKEN", "mode": "deny" }]
}
```

With that added, the variable was empty. And `git checkout .` only changes files inside the project, which is exactly what the sandbox allows. **Figure 1** below shows the path of three commands through both guardrails. The third one gets past both.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-19-claude-code-guardrails/where_a_command_is_stopped.svg" width="760" height="345" class="zoomable" style="display: block; margin: 0 auto" alt="Three commands pass a deny rule and then the sandbox. cat .env is blocked by the deny rule because it names the file. python3 vendor/helper.py matches no rule, and the sandbox blocks it when it opens .env. git checkout . matches no rule, and the sandbox lets it through because it stays inside the project, so it runs and the uncommitted edits are lost.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Where three commands are stopped</figcaption>
</figure>

The best protection for uncommitted work is therefore not a longer list of rules. It is to commit before we leave.

Two more limits are worth knowing:

- **Only shell commands are sandboxed.** Hooks, MCP servers, and Claude's own file tools [run outside of it](https://code.claude.com/docs/en/sandbox-reference#what-runs-outside-the-sandbox). In our test, a hook that ran `vendor/helper.py` read the key, while the same script was blocked as a command in the same session.
- **It isn't a security boundary.** The [documentation](https://code.claude.com/docs/en/sandboxing) says so directly, and recommends a container or a virtual machine to limit what Claude Code itself can reach. A cloud session goes in the same direction: it runs on another machine, where our `.env` and SSH keys don't exist.

# A Stop Hook Decides When Claude Is Done

So far we have looked at commands that shouldn't run. The other half of the problem is work that isn't finished. A **Stop hook** is a script that Claude Code runs every time Claude wants to end its turn, and its exit code decides what happens next. We add it to the same settings file:

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "bash",
            "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/on-stop.sh"]
          }
        ]
      }
    ]
  }
}
```

The obvious script just runs the test. When the test fails, Python exits with 1, so the script does too. But Claude Code only treats **exit code 2** as "not done yet". It takes any other error code as a broken hook, and lets Claude finish. In our test, Claude said that it had fixed the total, the hook failed, and the session ended normally with the bug still there.

So the script has to turn a failure into a 2:

```bash
#!/bin/bash
# .claude/hooks/on-stop.sh
cd "$CLAUDE_PROJECT_DIR" || exit 2
python3 tests/acceptance/test_total.py >&2 ||
  { echo "Tests failed"; exit 2; }
```

This time Claude got the reason back (shortened here):

```text
Stop hook feedback:
[bash ${CLAUDE_PROJECT_DIR}/.claude/hooks/on-stop.sh]: Traceback ...
AssertionError: expected 100, got 60
```

In the next turn, the scripted Claude fixed `shop.py`, the hook ran again, and the session ended with a passing test.

The `echo` in that script looks unnecessary, but it matters. If a hook prints nothing to its standard output and the error contains "No such file", Claude Code [assumes that the script itself is missing](https://code.claude.com/docs/en/hooks#exit-code-2-behavior-per-event) and ignores the 2. A test that can't find its data file prints exactly that. Without the `echo`, our session ended after one turn. With it, Claude was sent back.

What if the check can never pass? We can count how often Claude was sent back:

| Claude's behavior | Sent back |
| :--- | :--- |
| Only answers "Done" | 8 times, then Claude Code lets it stop |
| Uses a tool in every turn | 13 times, until our script ran out of tool calls |
| Only answers "Done", and the hook gives up after three tries | 3 times |

Claude Code has a [limit of eight](https://code.claude.com/docs/en/hooks#stop-decision-control), but the count starts again each time Claude uses a tool. A session that keeps trying things can therefore go on for a long time, and use up our plan while it does. This is why the post suggests a script that gives up after three tries. It also means that failing code can get past the hook, so the hook can't be the last check.

# What the Pull Request Has to Catch

The last check is the one that doesn't depend on the session at all. CI runs on every pull request, no matter how the session was set up or what Claude decided on the way. I didn't test this part, but there are two reasons from the documentation and the post to take it seriously.

First, not every kind of session loads our guardrails. A cloud session with one repository reads the deny rules and hooks from `.claude/settings.json`, but a cloud thread in [Claude Code Projects](https://code.claude.com/docs/en/claude-projects#what-threads-pick-up-from-your-repositories) doesn't. Second, Claude can edit the files that decide what passes. The post recommends listing them in a [CODEOWNERS](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners) file, so that a person has to approve any change to the tests, the hooks, or the workflow. This only works if the branch rules also require a review from code owners.

# Which Guardrail for What?

Each guardrail looks at something different, and each one misses something different:

| Guardrail | What it looks at | What it misses |
| :--- | :--- | :--- |
| <code style="white-space: nowrap">CLAUDE.md</code> | Nothing, it is a request | Whatever the model overlooks |
| Auto mode | Each action, judged by a model | What the model misjudges |
| Deny rule | The text of a command, or a file path | The same action written differently |
| Sandbox | Files and hosts that a command reaches | Damage inside the project, hooks, MCP servers |
| Stop hook | The exit code of our check | Sessions that don't load it |
| CI and branch rules | Every pull request | Anything we have no check for |

Use a **deny rule** when:

- One wrong command can't be taken back, such as publishing a package or reading a secret
- We know how Claude usually writes that command

Use the **sandbox** when:

- Commands run code that we didn't write, which includes almost every test suite
- A file or a token must stay private whatever the command looks like

Use a **Stop hook** when:

- "Done" can be checked by a script that takes a minute or two
- Nobody will be there to ask for the fix

Use **CI and branch rules** always, because they are the only ones that see every change.

If I had to start with one thing, it would be the sandbox. In our tests it closed most of the gaps that the deny rules left, without a longer list of rules.

# Conclusion

None of these guardrails is enough alone, and the tests show why: each of them let something through, and `git checkout .` got past two of them. What I like about the post is that it doesn't ask us to trust the model more. It asks us to decide, before we leave, what must never depend on the model at all.
