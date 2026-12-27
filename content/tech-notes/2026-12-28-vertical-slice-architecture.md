---
Title: Vertical Slice Architecture
Date: 2026-12-28 00:50
Category: Computer Science
Tags: cs, python, fastapi, api, tech-notes
Slug: vertical-slice-architecture
Status: published
---

**Vertical slice architecture groups code by what the application does instead of by technical layer, so everything that one use case needs, such as canceling an order, is in one place.** That place is called a *slice*. The idea works in any language or framework, and the examples here use FastAPI. See [Jimmy Bogard's article](https://www.jimmybogard.com/vertical-slice-architecture/) from 2018, which describes the approach.

## What problem does it solve?

You have a small shop API that can place, cancel, and return an order. It is organized by *layer*, which means by the technical job that the code does:

```text
shop/
├── main.py
├── db.py                  # connection and tables
├── routers/orders.py      # HTTP routes
├── schemas/orders.py      # request and response models
├── services/orders.py     # business logic
└── repositories/orders.py # SQL
```

Now canceling an order has to record a reason. The model needs a new field, the route has to accept it, the service has to pass it on, the repository has to save it, and the table needs a column. This is `git diff --stat` after the change:

```text
 shop/db.py                  |  3 ++-
 shop/repositories/orders.py |  6 +++---
 shop/routers/orders.py      | 13 ++++++++++---
 shop/schemas/orders.py      |  4 ++++
 shop/services/orders.py     |  4 ++--
 5 files changed, 21 insertions(+), 9 deletions(-)
```

One small feature touched every layer, and each of those files also holds code for placing and returning orders. Slices turn the grouping around: code that changes together is stored together.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-28-vertical-slice-architecture/layers_vs_slices.svg" width="760" height="414" class="zoomable" style="display: block; margin: 0 auto" alt="The same change in two layouts. With layers, the folders routers, schemas, services, and repositories are horizontal bands, and adding a cancellation reason edits the cancel part of all four. With slices, place_order, cancel_order, and get_order are vertical bands, and the same four edits are all inside cancel_order. The shared db.py gets a new column in both. That makes five files with layers and two with slices.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The route, model, logic, and SQL exist in both layouts. Only the way they are divided into files is different.</figcaption>
</figure>

## How do I write a slice in FastAPI?

Give each use case its own file:

```text
shop/
├── main.py
├── db.py                  # connection and tables
└── features/
    ├── place_order.py
    ├── cancel_order.py
    └── get_order.py
```

`features/cancel_order.py` has the request, the response, the route, and the SQL:

```python
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from shop.db import Db

router = APIRouter()


class CancelOrderRequest(BaseModel):
    reason: str


class CancelOrderResponse(BaseModel):
    id: int
    status: str


@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: int, body: CancelOrderRequest, db: Db
) -> CancelOrderResponse:
    canceled = db.execute(
        "UPDATE orders SET status = 'canceled', cancel_reason = ? "
        "WHERE id = ? AND status = 'placed'",
        (body.reason, order_id),
    ).rowcount
    db.commit()
    if not canceled:
        raise HTTPException(404, "No open order with this ID")
    return CancelOrderResponse(id=order_id, status="canceled")
```

`Db` comes from `db.py`. It is a [FastAPI dependency](https://fastapi.tiangolo.com/tutorial/dependencies/) that opens a SQLite connection for each request and closes it afterwards:

```python
Db = Annotated[sqlite3.Connection, Depends(get_db)]
```

`main.py` puts the slices together. An [`APIRouter`](https://fastapi.tiangolo.com/tutorial/bigger-applications/) is a group of routes that you can define in any file and add to the app:

```python
from fastapi import FastAPI

from shop.features import cancel_order, get_order, place_order

app = FastAPI()
app.include_router(place_order.router)
app.include_router(cancel_order.router)
app.include_router(get_order.router)
```

With this layout, adding the reason changes two files:

```text
 shop/db.py                    |  3 ++-
 shop/features/cancel_order.py | 12 +++++++++---
 2 files changed, 11 insertions(+), 4 deletions(-)
```

A new use case is a new file, its import, and one more `include_router` line.

## Is this specific to FastAPI?

No. You need only a way to define routes in separate files and register them in one place. In Flask, [blueprints](https://flask.palletsprojects.com/en/stable/blueprints/) do that. FastAPI doesn't ask for any folder structure. The example in its documentation has a `routers/` folder, but `include_router` accepts a router from anywhere.

## How big should a slice be?

Bogard makes each request its own slice, as in the example. The other common choice is one folder per feature, with the layers inside it: `orders/router.py`, `orders/service.py`, and `orders/repository.py`. Martin Fowler [recommends this kind of split](https://martinfowler.com/bliki/PresentationDomainDataLayering.html) once a layer gets too big.

Start with one file per use case if the use cases have little in common. Choose a folder per feature if its endpoints share most of their rules and queries. When `features/` gets crowded, group the files, as in `features/orders/cancel_order.py`.

## What goes outside the slices?

Some code belongs to no single use case: the database connection, the tables, authentication, and settings. Keep it in shared modules such as `db.py`.

For everything else, ask: **if this changes for one use case, must it change for the others too?**

- **Yes: share it.** If placing an order and refunding it both calculate the total with tax, they need the same function, or the amounts will differ one day.
- **No: repeat it.** The responses for placing and canceling an order both have an `id` and a `status` today. That is a coincidence, and one shared model would tie them together.

## How do I keep slices apart?

Bogard's rule is to "minimize coupling between slices, and maximize coupling in a slice". In practice, a slice imports shared modules but never another slice, as in **Figure 2**.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-28-vertical-slice-architecture/allowed_imports.svg" width="760" height="410" class="zoomable" style="display: block; margin: 0 auto" alt="Import arrows in the shop API. main.py imports the four slices place_order, get_order, cancel_order, and refund_order. All four import the shared db.py, and cancel_order and refund_order also import the shared refunds.py. An arrow from cancel_order to get_order is crossed out and marked as not allowed.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 2.</strong> The shop API after refunds are added. A step that two slices need moves down into a shared module, so the slices never import each other.</figcaption>
</figure>

[Import Linter](https://import-linter.readthedocs.io/en/stable/contract_types/independence/) can check this. Add the rule to `pyproject.toml`:

```toml
[tool.importlinter]
root_package = "shop"

[[tool.importlinter.contracts]]
name = "Slices don't import each other"
type = "independence"
modules = ["shop.features.*"]
```

Then run `lint-imports`, for example in CI. If `cancel_order.py` imports from `get_order.py`, version 2.18 exits with an error:

```text
Slices don't import each other BROKEN

shop.features.cancel_order is not allowed to import shop.features.get_order:

- shop.features.cancel_order -> shop.features.get_order (l.5)
```

The `*` matches one level. If you group the slices in subfolders, use `shop.features.*.*`. Otherwise the check passes even when two slices in the same subfolder import each other.

## What should I watch out for?

- **Slices still share the database.** If you rename a column in `orders`, every slice that uses it breaks, and no import shows the connection. Test each slice through its endpoint, with a real database.
- **Some use cases need each other.** If canceling an order also has to refund it, don't import `refund_order.py`. Move the refund step to a shared module that both slices call, such as `refunds.py` in **Figure 2**.
- **A slice can turn into one long function.** Bogard warns that the approach assumes that your team notices such problems and knows how to refactor. Split the function inside its slice first, and share a part only when another slice needs it.
- **Short model names collide in the API schema.** When two slices each had a different model called `Request`, FastAPI 0.169.1 listed them as `shop__features__cancel_order__Request` and `shop__features__place_order__Request`. Clients generated from the schema can get those names too. Use names like `CancelOrderRequest`.
- **The order of routes depends on `main.py`.** FastAPI [uses the first route that matches](https://fastapi.tiangolo.com/tutorial/path-params/#order-matters). If you add `/orders/export` in a new slice and include it after `get_order`, the request goes to `/orders/{order_id}` and fails with a 422 error, because `export` isn't a number. Include the slice with the fixed path first, as on the right of **Figure 3**.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-28-vertical-slice-architecture/route_order.svg" width="760" height="368" class="zoomable" style="display: block; margin: 0 auto" alt="The request GET /orders/export with two router orders. On the left, get_order is included before export_orders. The request doesn't match place_order or cancel_order, matches GET /orders/{order_id} in get_order, and fails with a 422 error, so export_orders is not tried. On the right, export_orders is included before get_order, matches, and returns 200 OK.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 3.</strong> The same four slices, included in a different order in <code>main.py</code>. FastAPI stops at the first match, so it never tries the routes below it.</figcaption>
</figure>

## When is it worth it?

Use slices when most of your changes add or modify one feature, and each one makes you edit every layer. They also help when several people or coding agents work at the same time, because different features are in different files.

Stay with layers if the app has only a few endpoints, or if most endpoints apply the same rules to the same data. Slices would mostly repeat code there.

You don't have to convert an existing app at once. Routers from both layouts work in the same FastAPI app, so write the next feature as a slice, and move an old one when you have to change it anyway.
