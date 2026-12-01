---
Title: Python's functools.partial
Date: 2026-10-21 07:00
Modified: 2026-12-01 17:20
Category: Computer Science
Tags: cs, python, functools, functional-programming, tech-notes
Slug: functools-partial
Status: published
---

**`functools.partial` makes a new callable from a function with some arguments already filled in.** This is called *partial application*. Creating the partial doesn't run the function; you call it later with the remaining arguments. See the [partial documentation](https://docs.python.org/3/library/functools.html#functools.partial).

## How do I use it?

Suppose a function raises a number to a power, and you often want to square:

```python
from functools import partial

def power(base, exponent):
    return base ** exponent

square = partial(power, exponent=2)

print(square(5))              # 25
print(square(3))              # 9
print(square(5, exponent=3))  # 125
```

`square(5)` calls `power(5, exponent=2)`. A stored keyword can be overridden in the call, so the last line uses exponent `3`. `power` itself is unchanged.

## Which argument gets filled?

Stored positional arguments come first, and the ones you pass in the call are added after them:

```python
two_to_power = partial(power, 2)
print(two_to_power(5))  # 32: power(2, 5)
```

`partial(power, 2)` stores the **base**. `partial(power, exponent=2)` stores the **exponent**.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-21-functools-partial/argument_slots.svg" width="760" height="318" class="zoomable" style="display: block; margin: 0 auto" alt="How partial fills power(base, exponent). square stores exponent 2 and the call supplies base 5, giving 25. two_to_power stores base 2 and the call supplies exponent 5, giving 32. cube uses Placeholder for base and stores exponent 3, and the call supplies base 4, giving 64.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Purple values are stored when the partial is created. Green values come from the call. <code>cube</code> uses <code>Placeholder</code>, covered below.</figcaption>
</figure>

To store a *later* positional argument and leave an earlier one open, use [`Placeholder`](https://docs.python.org/3/library/functools.html#functools.Placeholder), added in Python 3.14:

```python
from functools import Placeholder

cube = partial(power, Placeholder, 3)
print(cube(4))  # 64: power(4, 3)
```

## When is it useful?

Use it when something expects a callable and you want to set some of its inputs beforehand: callbacks, reusable settings, or a function passed to `map`:

```python
print(list(map(square, [2, 3, 4])))  # [4, 9, 16]
```

It also avoids a common trap with functions created in a loop. A lambda looks up `n` when you call it, after the loop has ended. `partial` stores the value when you create it:

```python
lambdas = [lambda base: power(base, n) for n in (2, 3, 4)]
partials = [partial(power, exponent=n) for n in (2, 3, 4)]

print([f(2) for f in lambdas])   # [16, 16, 16]
print([f(2) for f in partials])  # [4, 8, 16]
```

If the wrapper needs validation or other logic, write a `def`. The [Functional Programming HOWTO](https://docs.python.org/3/howto/functional.html#the-functools-module) has more on both.

## What should I watch out for?

- **Passing the same argument twice fails.** `square(5, 3)` raises `TypeError` because `exponent` is both stored and passed. Override it by name: `square(5, exponent=3)`.
- **Arguments are evaluated once.** If you store a list, every call uses that same list, including any changes made to it later.
- **A partial has no `__name__` or `__doc__` of its own.** `square.__name__` raises `AttributeError`, which can break code that logs or registers functions by name. Inspect `square.func`, `square.args`, and `square.keywords` instead.
- **Every `Placeholder` must be filled by a positional argument.** Calling `cube()` or `cube(base=4)` raises `TypeError`. A placeholder can't be last either, so `partial(power, 3, Placeholder)` is an error.

Everything except `Placeholder` works on Python versions before 3.14.
