"""Mask what the user writes, ask the model, and unmask its answer."""

import os

from detect_privacy_filter import privacy_filter
from masking import Masker
from openai import OpenAI

SYSTEM = (
    "You are the support assistant of an online shop. Answer in at most three "
    "sentences. Personal data in the messages is replaced with placeholders "
    "such as [PERSON_1]. When you need one, copy it exactly, with the brackets."
)

client = OpenAI(
    base_url=os.environ["CHAT_BASE_URL"], api_key=os.environ["CHAT_API_KEY"]
)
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


if __name__ == "__main__":
    while message := input("You: "):
        print(ask(message))
