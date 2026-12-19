---
Title: Claude API Keys
Date: 2026-12-08 09:00
Category: Computer Science
Tags: cs, ai, llm, api, study-notes
Slug: claude-api-keys
Status: published
Series: CCDV-F Domain 7: Security and Safety
---

**A Claude API key is a secret that lets whoever holds it call Claude, or manage your organization, at your expense, so it belongs only on machines you control, and you should be able to shut it off within minutes when it leaks.** See [Developer API keys](https://platform.claude.com/docs/en/manage-claude/api-keys) and [Admin API keys and tokens](https://platform.claude.com/docs/en/manage-claude/admin-api-keys) in the Claude docs.

The examples continue the inbox assistant from [Layered Defenses Against Prompt Injection]({filename}/study-notes/2026-12-08-prompt-injection-defenses.md), with the Python SDK `anthropic` 2.18.0.

## What problem does it solve?

The inbox assistant has a web front end. The quickest way to build it is to call the Claude API from the page's JavaScript, with the key in the bundle. The docs rule that out: "Anyone who uses a webpage can read a credential in that page's code." Encoding or splitting the key doesn't help, because the page has to rebuild it to use it. The TypeScript SDK makes the risk explicit by naming the option that allows it `dangerouslyAllowBrowser`.

Keys also leak more slowly. A developer commits a `.env` file with the assistant's dev key to a public repository, and anyone who finds it can send requests on your bill until someone notices.

## Where should the key live?

On your backend, which the front end calls (**Figure 1**). The backend is also where the controls belong:

- It checks who the user is before any request reaches Claude.
- It enforces a quota for each user, so one account can't spend the whole budget.
- It picks the model and `max_tokens` itself, instead of trusting values from the browser.
- It logs usage for each user, so a spike points to a person.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-08-claude-api-keys/where_keys_live.svg" width="760" height="420" class="zoomable" style="display: block; margin: 0 auto" alt="Three columns. The clerk's browser runs the web front end and holds no key. It sends requests with the user's session to your backend, which checks the user, enforces a quota per user, picks the model and max_tokens, logs usage per user, and holds the Developer API key for production. The backend calls the Claude API in the inbox-assistant-prod workspace. A dashed path straight from the browser to the Claude API is crossed out, because a key in the page can be read by anyone who opens it. Below, separate admin tooling holds the Admin API key and calls the Admin API, which manages keys, workspaces, and usage reports but can't call Claude.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The browser never holds a key, and the two kinds of key never sit in the same place. A leaked Developer API key can run up a bill; a leaked Admin API key can change who has access.</figcaption>
</figure>

The SDK reads the key from `ANTHROPIC_API_KEY`, so load it into the environment from a secrets manager. The docs say to keep keys "out of source control, client-side code, and prompts". If an agent works in the same repository, keep the key out of the files it can read too: [Claude Code Permissions]({filename}/study-notes/2026-12-07-claude-code-permissions.md) shows deny rules for `.env`.

Some setups need no long-lived key at all. On your own computer, `ant auth login` gives the SDK a short-lived token. On a server or in CI with an identity provider, [Workload Identity Federation](https://platform.claude.com/docs/en/manage-claude/workload-identity-federation) does the same. An iOS or macOS app can use App Attest to call Claude "with no key inside the app" ([Authentication](https://platform.claude.com/docs/en/manage-claude/authentication)).

Give each environment its own [workspace](https://platform.claude.com/docs/en/manage-claude/workspaces) and key, with lower limits outside production, as [Versioning Prompts and Models]({filename}/study-notes/2026-12-07-versioning-prompts-and-models.md) describes. A leaked dev key then reaches only the dev workspace.

## Which key is which?

There are two kinds of API key, and they don't overlap:

| | Developer API key | Admin API key |
| --- | --- | --- |
| Calls Claude (Messages, Files, Managed Agents) | Yes | No |
| Manages members, workspaces, and keys, and reports usage | No | Yes, across the whole organization |
| Who can create it | Workspace developers and admins; a service account key needs an organization admin | Organization admins only |
| Where it lives | Your backend, loaded from a secrets manager | Admin tooling only, never in an app or within an agent's reach |

A Developer API key also has a type, chosen when you create it. A *personal key* acts as you and stops working when you leave the organization. A *service account key* acts as a service account, so it suits a shared workload such as the assistant's backend. A *workspace key* is legacy, and the docs say to use one of the other two for new integrations.

## How do I rotate a key?

The Admin API can read, rename, and disable keys, but not create them, so a new key always starts in the Console:

1. **Create the new key**, scoped to the same workspace.
2. **Deploy it** wherever the backend reads the key.
3. **Confirm that requests succeed** with the new key.
4. **Disable the old key**, and delete it once nothing has broken.

When you create a key, choose when it expires: a preset from 3 hours to 30 days, a custom date, or never. You can't change it afterward. An expiration forces rotation, and the Admin API reports each key's `expires_at`, so you can rotate before it arrives. Anthropic's [key best practices](https://support.claude.com/en/articles/9767949-api-key-best-practices-keep-your-keys-safe-and-secure) suggest a schedule "for example, every 90 days".

## What do I do when a key leaks?

Shut it off first, then find out what it did, then replace it. In the Console, **Disable** can be undone and **Delete** can't. If the key was in a public GitHub repository, it may already be off: GitHub scans public repositories for Claude API keys, and Anthropic then ["automatically deactivates the exposed API key"](https://support.claude.com/en/articles/9767949-api-key-best-practices-keep-your-keys-safe-and-secure) and emails the affected user.

The Admin API never returns a key's secret, only a hint such as `sk-ant-api03-R2D...igAA`, so the script below matches the leaked secret against the hints. It then disables the key and lists its daily requests by model. It needs an Admin API key, or a short-lived token with the `org:admin` scope:

```python
import anthropic

admin = anthropic.Anthropic()  # with an Admin API key in ANTHROPIC_API_KEY


def find_key(secret: str):
    matches = []
    for key in admin.organization.api_keys.list():
        start, _, end = (key.partial_key_hint or "").partition("...")
        if start and secret.startswith(start) and secret.endswith(end):
            matches.append(key)
    if len(matches) != 1:
        raise LookupError(f"{len(matches)} keys match; check the Console")
    return matches[0]


def contain(secret: str, since: str, until: str) -> None:
    key = find_key(secret)
    if key.status == "active":
        key = admin.organization.api_keys.update(key.id, status="inactive")
    print(f"{key.name} ({key.id}): {key.status}")

    rows = admin.beta.organization.analytics.usage.list(
        starting_at=since,
        ending_at=until,
        api_key_ids=[key.id],
        group_by=["model"],
        time_bucket_width="1d",
        order_by="time",
        order="asc",
    )
    for row in rows:
        day = row.starting_at.date()
        print(f"{day} {row.group.model}: {row.usage.requests:,} requests")
```

Save the leaked secret to a file rather than pasting it into the code, then call:

```python
leaked = open("leaked.txt").read().strip()
contain(leaked, "2026-12-01T00:00:00Z", "2026-12-08T00:00:00Z")
```

I ran it offline against scripted Admin API responses, so the numbers are made up:

```text
inbox-assistant-dev (apikey_01KdV9wQx2mTeR7yHn4pLsZb): inactive
2026-12-05 claude-haiku-5-5: 41 requests
2026-12-06 claude-haiku-5-5: 37 requests
2026-12-07 claude-opus-5-5: 18,204 requests
```

The dev workspace sends a few dozen Claude Haiku 5.5 requests a day. The jump to Claude Opus 5.5 on December 7 is someone else using the key. Then create a replacement, deploy it, delete the leaked key, and rotate any other secret that was in the same file.

## What should I watch out for?

- **Usage data arrives late.** The [Usage and Cost Analytics API](https://platform.claude.com/docs/en/manage-claude/usage-cost-analytics-api), in beta, "typically refreshes within 4 hours of the underlying usage and can take up to 24 hours." Read `data_refreshed_at` in the response, and check again the next day before you decide a leaked key was barely used.
- **Removing the commit doesn't undo the leak.** Someone may have copied the key already. Disable it, even after you rewrite the history.
- **An Admin API key does the most damage.** It reaches the whole organization. For a person at a terminal, prefer a short-lived `org:admin` token, and keep Admin API keys in admin tooling only.
- **A key an agent can read is a key an injection can steal.** If the inbox assistant could read the backend's `.env`, an email like `m-2207` could ask for the key instead of the invoices. Keep secrets outside the agent's tools and files.
- **A matching hint isn't proof.** The hint shows only the start and end of the secret. The script refuses to act unless exactly one key matches, but check the name and workspace it prints before you delete anything.

## Which setup should I use?

For the inbox assistant: a service account key on the backend, loaded from a secrets manager and scoped to the production workspace; a separate dev workspace with lower limits; nothing in the browser; and Admin API access only for the admin tooling, preferably through `org:admin` tokens. Write the leak script before you need it, so that shutting off a key takes minutes. Where your servers or CI have an identity provider, use Workload Identity Federation instead, and there is no long-lived key left to leak.
