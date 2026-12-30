---
Title: OpenAI's Privacy Filter: Finding Personal Data in Text
Date: 2026-12-31 00:00
Category: Machine Learning
Tags: ai, llm, python, privacy
Slug: openai-privacy-filter
Status: published
---

[TOC]

In April 2026, OpenAI released [Privacy Filter](https://openai.com/index/introducing-openai-privacy-filter/), a small open-weight model with one job: finding personal data in text. It runs on a laptop, so a text can be cleaned before it goes anywhere else, for example before a chatbot sends it to a model in the cloud. In this post we are going to look at what counts as personal data, how the model finds it, and what it misses.

On its main benchmark, the model finds 98% of the personal data. In another test in the same [model card](https://cdn.openai.com/pdf/c66281ed-b638-456a-8ce1-97e9f5264a90/OpenAI-Privacy-Filter-Model-Card.pdf), where the values stand alone without a sentence around them, it finds 58%. I wanted to understand that gap, so most of the experiments below are about context.

!!! note
    Privacy Filter, at commit `f7f00ca`, and Presidio 2.2.366, with spaCy's `en_core_web_lg` 3.8.0, were run on the CPU of an Apple Silicon Mac with Python 3.13. All private people, numbers, and addresses in the examples are made up. The code is in [detect_privacy_filter.py]({static}/code/2026-12-31-openai-privacy-filter/detect_privacy_filter.py), [masking.py]({static}/code/2026-12-31-openai-privacy-filter/masking.py), and [chat.py]({static}/code/2026-12-31-openai-privacy-filter/chat.py). The tests are in [messages.txt]({static}/code/2026-12-31-openai-privacy-filter/messages.txt), [contexts.py]({static}/code/2026-12-31-openai-privacy-filter/contexts.py), and [clean.txt]({static}/code/2026-12-31-openai-privacy-filter/clean.txt). [record.py]({static}/code/2026-12-31-openai-privacy-filter/record.py) runs them, [detections.json]({static}/code/2026-12-31-openai-privacy-filter/detections.json) has what was found, and [evaluate.py]({static}/code/2026-12-31-openai-privacy-filter/evaluate.py) counts it.

# What Counts as Personal Data?

## Direct and Indirect Identifiers

There are two common terms. **PII**, personally identifiable information, is mostly used in the United States. NIST [defines it](https://csrc.nist.gov/pubs/sp/800/122/final) as information that can distinguish or trace a person's identity, plus any other information that is linked or linkable to that person. **Personal data** is the term of the GDPR, which [defines it](https://gdpr-info.eu/art-4-gdpr/) as any information relating to an identified or identifiable person. Both are wider than a list of names and phone numbers, and it helps to separate four groups:

- **Direct identifiers** lead to one person by themselves: a full name, an email address, a phone number, an account number.
- **Indirect identifiers** do so only in combination. In a [well-known study](https://dataprivacylab.org/projects/identifiability/paper1.pdf) of the 1990 US census, Latanya Sweeney found that ZIP code, gender, and date of birth together were likely to be unique for 87% of the population.
- **Sensitive data** says something about a person that can harm them, such as their health or religion. The GDPR gives it [extra protection](https://gdpr-info.eu/art-9-gdpr/).
- **Secrets**, such as passwords and API keys, aren't personal data, but they shouldn't leave the application either.

The same kind of value can also be private in one sentence and public in another. A date of birth is personal data, unless it is Albert Einstein's. No regular expression can tell the two apart.

## Detecting, Masking, and Anonymizing

These words are often mixed up, but they promise different things:

- **Detection** finds where the personal data is.
- **Masking**, or redaction, replaces what was found, for example with `<PRIVATE_PERSON>`.
- **Pseudonymization** replaces it too, but keeps a mapping back to the real values somewhere else. The result still [counts as personal data](https://gdpr-info.eu/recitals/no-26/) if it can be traced back to a person with that mapping.
- **Anonymization** means that nobody can be identified any more, with any means that are reasonably likely to be used.

Privacy Filter does the first two. OpenAI itself writes that the model is [not an anonymization, compliance, or safety guarantee](https://huggingface.co/openai/privacy-filter).

## Two Kinds of Mistakes

A detector can miss something, or it can mask something harmless. **Recall** is the share of the personal data that was found, and **precision** is the share of what was found that really is personal data. A miss is a leak. A false alarm costs information: if every date and place is masked, the text is safe but useless.

# How the Model Works

## A Language Model Turned into a Classifier

Privacy Filter started as a small language model with an architecture similar to gpt-oss. Then OpenAI replaced its last layer. Instead of predicting the next token, it now gives every token of the text a label, all in one pass, and it looks at the text on both sides of a token instead of only at what came before. It has 1.5 billion parameters, but it is a mixture of experts, so only about 50 million are active at a time. On my laptop, a short message takes about 0.1 seconds.

There are eight categories, described in Section 6.1 of the model card:

| Category | What it covers |
| --- | --- |
| <code style="white-space: nowrap">private_person</code> | The name, username, or handle of a private person |
| <code style="white-space: nowrap">private_email</code> | A personal email address |
| <code style="white-space: nowrap">private_phone</code> | A phone number of a private person |
| <code style="white-space: nowrap">private_address</code> | A location or address of a private person |
| <code style="white-space: nowrap">private_date</code> | A date of birth, or another date that identifies a person |
| <code style="white-space: nowrap">private_url</code> | A URL or IP address that identifies a person or is meant to be private |
| <code style="white-space: nowrap">account_number</code> | A card, bank, or other account number |
| <code style="white-space: nowrap">secret</code> | A password, an API key, or another credential |

The word "private" is important here. The model was trained to judge whether a value belongs to a private person, not only whether it looks like a name or a date.

## From Tokens to Spans

A name is usually several tokens long, so the labels also say where it begins and ends. Each category has four versions: `B` for the first token, `I` for the ones inside, `E` for the last one, and `S` for a value that is a single token. With `O` for everything else, that makes 33 labels. **Figure 1** below shows them for a short sentence.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-31-openai-privacy-filter/tokens_to_spans.svg" width="760" height="300" class="zoomable" style="display: block; margin: 0 auto" alt="The sentence Hi, I'm Maria Petrova is split into the tokens Hi, comma, I'm, Maria, Petro, va, and full stop. The model labels Maria as B-private_person, Petro as I-private_person, and va as E-private_person, and all other tokens as O. The three labeled tokens are joined into one span, private_person, and the masked text is Hi, I'm PRIVATE_PERSON.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> From tokens to a masked sentence</figcaption>
</figure>

The last step is to join the labels into spans. Taking the most likely label of each token by itself could give impossible sequences, such as an `E` without a `B`. So the model uses the **Viterbi algorithm**, which looks for the most likely sequence among the valid ones. On my 36 test messages, both ways found exactly the same spans, so the labels were already consistent there.

!!! warning
    The [Hugging Face page](https://huggingface.co/openai/privacy-filter) also shows the model in a Transformers `pipeline`. With `aggregation_strategy="simple"`, version 5.27.1 returned "Maria Petrova" as two spans, "Maria Petro" and "va". All the labels were right, but this pipeline only knows `B` and `I`, so it starts a new span at `E`. OpenAI's own `opf` package joins them correctly, and we use it here.

# Running It

We install the package from GitHub. The first call downloads the model, about 2.8 GB:

```bash
pip install git+https://github.com/openai/privacy-filter
opf --device cpu "Hi, I'm Maria Petrova."
```

```text
Hi, I'm <PRIVATE_PERSON>.
```

From Python, `redact` returns the masked text and the spans. Let's try a few sentences that test the concepts from above:

```python
from opf import OPF

model = OPF(device="cpu")

for text in [
    "Albert Einstein was born on 14 March 1879 in Ulm.",
    "My grandfather Albert Novak was born on 14 March 1879 in Ulm.",
    "The Prime Minister lives at 10 Downing Street, London.",
    "I live at 10 Mill Road, London.",
    "The database password is Blue-Kettle-49.",
    "Replace YOUR_API_KEY with your key.",
]:
    print(model.redact(text).redacted_text)
```

This results in:

```text
Albert Einstein was born on 14 March 1879 in Ulm.
My grandfather <PRIVATE_PERSON> was born on <PRIVATE_DATE> in Ulm.
The Prime Minister lives at 10 Downing Street, London.
I live at <PRIVATE_ADDRESS>.
The database password is <SECRET>.
Replace YOUR_API_KEY with your key.
```

I find this impressive for such a small model. The same date is public for Einstein and private for a grandfather, and a placeholder for a key isn't mistaken for a key.

Direct identifiers are only one of the four groups, though. Here are three sentences with the others:

```text
I'm <PRIVATE_PERSON> and I have type 2 diabetes.
I'm a 38-year-old woman from Plovdiv, postcode <PRIVATE_ADDRESS>, born
on <PRIVATE_DATE>.
I'm the only dentist in our village, and I won the lottery there last
spring.
```

The illness stays, because there is no category for it. In the second sentence, the postcode and the date of birth are gone, but age, gender, and city remain. The third sentence is unchanged, although everybody in that village knows who wrote it. This is why masking isn't anonymization.

# What It Misses

## Context Matters

First, let's look at the gap from the introduction. I took 40 values: ten addresses, ten phone numbers, ten dates of birth, and ten names. Each one goes into six contexts, from a sentence that says what the value is to the value alone. The table shows how many were found completely, with the address as the example:

| <span style="word-break: normal">Context</span> | <span style="word-break: normal">Address</span> | <span style="word-break: normal">Phone</span> | <span style="word-break: normal">Birth date</span> | <span style="word-break: normal">Name</span> | <span style="word-break: normal">All 40</span> |
| --- | --- | --- | --- | --- | --- |
| "My home address is …." | 10 | 10 | 10 | 10 | **40** |
| "… is my home address." | 9 | 10 | 10 | 10 | **39** |
| "What is your home address?", then "…" | 7 | 8 | 10 | 9 | **34** |
| "Where should we send it?", then "…" | 5 | 6 | 10 | 10 | **31** |
| "Ship it to … instead." | 5 | 6 | 7 | 10 | **28** |
| "…" | 6 | 6 | 6 | 9 | **27** |

When the sentence names the type of the value, the model finds almost everything. When it doesn't, three to five of the ten addresses, phone numbers, or dates get through, at least in part. Names hardly depend on context.

This matters for a chatbot, because people rarely write "my home address is". The bot asks a question, and they answer with the value alone. Giving the model the bot's question together with the answer helped, but for addresses and phone numbers only when the question named what it asked for.

The model card has a similar test in Section 7.5.1, with about 1,200 generated examples per context. The recall there is 86% with a clue before the value, 71% with a clue after it, and 58% without one. The direction is the same, but its examples are harder than mine: for addresses, it reports only 41% even with a clue before them.

## Thirty-Six Support Messages

Next, a more realistic test. I wrote 36 messages to an online shop, before running any detector on them. (Later I replaced two phone numbers, because Presidio rejects numbers that can't exist.) 26 of them contain 33 pieces of personal data, and 10 contain none. Some are tidy, some are typed in a hurry, and three are in German, French, and Bulgarian:

```text
hi its [[PERSON|maria petrova]] again any news
Can [[PERSON|Will]] or [[PERSON|May]] call me back?
I typed my card wrong, it's [[CARD|4111 1111 1111 1112]]
Здравейте, казвам се [[PERSON|Мария Петрова]] и имам въпрос …
Does the Paris plan include data in Germany and Austria?
```

As a baseline, we use [Presidio](https://presidio.dataprivacystack.org/), an open-source library that combines rules, such as regular expressions and checksums, with a small English model that finds names and places. "Defaults" is Presidio as it comes. "Configured" keeps only the types that matter here, drops results with a low score, and adds a rule for the shop's customer numbers ([detect_presidio.py]({static}/code/2026-12-31-openai-privacy-filter/detect_presidio.py)).

| | <span style="word-break: normal">Privacy Filter</span> | <span style="word-break: normal">Presidio, defaults</span> | <span style="word-break: normal">Presidio, configured</span> |
| --- | --- | --- | --- |
| <span style="word-break: normal">Found, of 33</span> | **27** | 22 | 19 |
| <span style="word-break: normal">Partly found</span> | 1 | 6 | 4 |
| <span style="word-break: normal">Missed</span> | 5 | 5 | 10 |
| <span style="word-break: normal">False alarms</span> | 4 | 13 | 5 |

Privacy Filter does better on both kinds of mistakes, and the reason is mostly context:

- **Dates**: it masked both dates of birth and left "next Monday" alone. Presidio's built-in type for dates can only mask all of them or none.
- **Typos**: "4111 1111 1111 1112" has a wrong last digit, so it fails the checksum and Presidio's card rule ignores it. Privacy Filter found it.
- **Other languages**: it found "Мария Петрова" and "Nguyễn Thị Lan". Presidio's default model is for English and missed both.

Its own mistakes are instructive too:

- **Missed names**: "dimitar" in lowercase, "Grace" at the start of a sentence, and "Will" and "May", which are also ordinary words. Of "PRIYA RAGHUNATHAN", it masked only the last name.
- **A missed address**: "Ship it to 12 Baker Lane, Bristol BS1 4ND instead." is the "Ship it to" context from the table above.
- **False alarms**: the order number, twice, as an account number, a card's expiry date, and the ID of a failed request, as a secret.

Presidio still has its place. It takes 3 milliseconds per message, and a rule for your own customer numbers finds every one that has the right format, with a reason you can read.

These are 36 messages written by one person, so they show what kinds of mistakes to expect, not how often they happen.

## Turning the Knob

The Viterbi step has six settings, called transition biases, that make the model more or less eager to start a span and to continue it. The package reads them from a JSON file. The one that comes with the model has zeros everywhere, so I made [another one]({static}/code/2026-12-31-openai-privacy-filter/higher_recall.json) that adds 4 to every step into, within, or at the end of a span:

```python
model.set_viterbi_decoder(calibration_path="higher_recall.json")
```

I chose the 4 because it was the smallest whole number that found the missed address in the 36 messages. That is tuning on the test data, so the fair comparison is on the other two sets. One is the 240 sentences from the context test. The other is 20 new sentences without personal data, such as "Shakespeare was born in Stratford-upon-Avon in 1564."

| | <span style="word-break: normal">Default</span> | <span style="word-break: normal">Higher recall</span> |
| --- | --- | --- |
| Values found in context test, of 240 | 199 | 209 |
| False alarms in 20 clean sentences | 3 | 5 |

So it works, but it is a small knob. "dimitar", "Grace", "Will", and "May" were still missed, and larger values, up to 8, only added false alarms. When the model misses something, it is often sure of it: for "dimitar", the probability of "no personal data" was practically 1.

The stronger tool is fine-tuning, which the package supports. In Section 7.4.2 of the model card, training on 10% of a dataset of medical and legal questions raised the F1 score from 0.55 to 0.96. I haven't tried it.

# In Front of a Chatbot

Now, let's use the model for what brought me to it: a chatbot that shouldn't send personal data to a hosted LLM. Even when a provider doesn't train on our messages, it may store them for a while, for example to look for abuse or to keep the conversation going. Our own logs may keep them too. A value that was masked first isn't in any of these places.

`<PRIVATE_PERSON>` isn't enough here. In "`<PRIVATE_PERSON>` placed the order and `<PRIVATE_PERSON>` paid for it", the LLM can't tell the two people apart, and we can't put the names back into its answer. So we number the placeholders and keep a mapping, which makes this pseudonymization. **Figure 2** shows the round trip.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-31-openai-privacy-filter/masking_round_trip.svg" width="760" height="410" class="zoomable" style="display: block; margin: 0 auto" alt="Inside your app, the message Hi, I'm Maria Petrova is masked to Hi, I'm [PERSON_1] and sent to the hosted LLM. The mapping [PERSON_1] = Maria Petrova stays in the app. The LLM answers Hello [PERSON_1]!, and the app uses the mapping to show Hello Maria Petrova! to the user.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 2.</strong> The round trip of one message</figcaption>
</figure>

First, we wrap the model in a function that returns spans, with shorter labels:

```python
def privacy_filter(text):
    spans = model.redact(text).detected_spans
    return [
        Span(s.start, s.end, s.label.removeprefix("private_").upper())
        for s in spans
    ]
```

Then a small class, `Masker` in `masking.py`, replaces each span with a numbered placeholder and remembers its value. The same value always gets the same placeholder. The chat function masks what goes out and unmasks what comes back:

```python
masker = Masker(privacy_filter)
history = [{"role": "system", "content": SYSTEM}]


def ask(message):
    history.append({"role": "user", "content": masker.mask(message)})
    response = client.chat.completions.create(
        model=os.environ["CHAT_MODEL"], messages=history, temperature=0
    )
    answer = response.choices[0].message.content
    history.append({"role": "assistant", "content": answer})
    return masker.unmask(answer)
```

`client` is the `OpenAI` Python client, which works with any provider or local server that has a compatible API. The address, the key, and the name of the model come from environment variables. With a different API, only the request in the middle changes, and the masking stays the same. `SYSTEM` tells the LLM to copy placeholders exactly. The answers below come from Qwen3-4B-Instruct-2507, running locally.

```text
Sent   Hi, I'm [PERSON_1], customer [ACCOUNT_NUMBER_1]. I was charged
       twice for order [ACCOUNT_NUMBER_2]. Write to me at [EMAIL_1].

Sent   My colleague [PERSON_2] placed the order. Which of us will you
       write to?
LLM    We will contact [PERSON_2], as they are the one who placed the
       order. [PERSON_1], we’ll ensure you’re informed once the issue is
       resolved.
Shown  We will contact John Smith, as they are the one who placed the
       order. Maria Petrova, we’ll ensure you’re informed once the issue
       is resolved.
```

The order number was a false alarm again, but it does little harm here, because it is put back in the answer. Some things to keep in mind:

- **The mapping is personal data.** Here it is only kept in memory, which is enough for one conversation in one process. If conversations have to survive a restart or run on several servers, save it in a database, one mapping per conversation. Protect it as carefully as the messages, and delete it with them.
- **The LLM can invent placeholders.** Asked for a letter that starts with "Dear Ms" and the last name, it wrote "Dear Ms. [LAST_NAME],". Check for leftover brackets before you show or send an answer.
- **Streaming cuts placeholders into pieces.** Hold the text back from an opening bracket until the closing one arrives.
- **Short answers need their question.** As the context test showed, run the filter on the bot's question and the user's answer together, and let the question name what it asks for.

# Conclusion

Privacy Filter does something that rules can't: it reads the sentence and decides whether a date, a name, or an address belongs to a private person. That is also its limit, because without a sentence there is little to read: on my messages it found 27 of 33 values, not the 98% of the benchmark. I would use it as one layer, with rules for the formats I know, and test it on real messages from my own users first. And I wouldn't call the result anonymous.
