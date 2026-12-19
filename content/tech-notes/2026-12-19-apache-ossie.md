---
Title: Apache Ossie
Date: 2026-12-19 09:00
Category: Computer Science
Tags: cs, sql, ai, tech-notes
Slug: apache-ossie
Status: published
---

**Apache Ossie is an open file format for business definitions, so that the metrics, dimensions, and joins you define in one tool can be read by another.** The files are YAML or JSON. The project was called Open Semantic Interchange (OSI) until 2026, and it is now in the [Apache Incubator](https://incubator.apache.org/projects/ossie.html), where new Apache projects start. See the [Ossie documentation](https://github.com/apache/ossie/blob/main/docs/index.md).

## What problem does it solve?

In the [Semantic Layer]({filename}/tech-notes/2026-12-19-semantic-layer.md) note, an online shop defines `revenue` once, in dbt, as the sum of completed orders. Every tool that asks dbt gets the same number: 300 for November.

Then the shop starts to use Snowflake semantic views, and the analysts build reports in Tableau. Each has its own format for metrics, so someone rewrites `revenue` by hand in each of them. When the refund rule changes, one copy is forgotten, and the reports disagree again.

You could write a converter between every two tools, but the number grows quickly. With a shared format, each tool needs only two: one that writes the format and one that reads it.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-19-apache-ossie/pairwise_vs_shared_format.svg" width="760" height="320" class="zoomable" style="display: block; margin: 0 auto" alt="Two ways to connect dbt, Snowflake, Databricks, and Tableau. On the left, each tool is joined to the other three by two-way arrows: 6 pairs with 2 directions each, so 12 converters. On the right, each tool is joined only to an Ossie file in the middle: 4 tools with 2 directions each, so 8 converters.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The gap widens with every tool. For 10 tools, it is 90 converters against 20.</figcaption>
</figure>

Ossie is a specification, not an engine. It doesn't store data or run queries. The tools that read the file do that.

## What is in an Ossie file?

This is the shop in version `0.3.0.dev0`, the draft on the project's main branch:

```yaml
version: 0.3.0.dev0
name: shop
datasets:
  - name: orders
    source: shop.main.orders
    primary_key: [order_id]
    fields:
      - name: order_id
        expression:
          sql: order_id
      - name: customer_id
        expression:
          sql: customer_id
      - name: ordered_at
        datatype: Date
        expression:
          sql: ordered_at
      - name: status
        expression:
          sql: status
      - name: amount
        expression:
          sql: amount
    metrics:
      - name: revenue
        description: Amount of completed orders. Refunds don't count.
        expression:
          sql: SUM(amount) FILTER (WHERE status = 'completed')
      - name: completed_orders
        expression:
          sql: COUNT(*) FILTER (WHERE status = 'completed')
  - name: customers
    source: shop.main.customers
    primary_key: [customer_id]
    fields:
      - name: customer_id
        expression:
          sql: customer_id
      - name: country
        expression:
          sql: country
relationships:
  - name: orders_to_customers
    from: orders
    to: customers
    from_columns: [customer_id]
    to_columns: [customer_id]
metrics:
  - name: average_order_value
    expression:
      sql: AGG(orders.revenue) / AGG(orders.completed_orders)
```

It has four main parts:

- A **dataset** is a table or view, named by `source`.
- A **field** is a value that each row has, such as `status`. You group and filter by fields, and build metrics from them.
- A **relationship** says how two datasets join. By default, many `from` rows match one `to` row.
- A **metric** is a calculation over many rows. It sits inside a dataset if it needs only that dataset, and at the end of the file otherwise. `AGG(orders.revenue)` reuses a metric that is already defined.

The formulas are written in a [subset of SQL](https://github.com/apache/ossie/blob/main/core-spec/expression_language.md) that the specification defines in detail, down to how rounding works, because databases differ. Any part can also have an `ai_context` with synonyms, instructions, and sample questions for AI agents.

## How do I get one?

**From dbt.** Since version 1.12, dbt writes `target/osi_document.json` [whenever it parses a project](https://docs.getdbt.com/reference/artifacts/sl-manifest) that has metrics. I didn't have to set anything up: the file was already there after `dbt build` in the Semantic Layer note. This is its entry for `revenue`:

```json
{
  "name": "revenue",
  "expression": {
    "dialects": [
      {
        "dialect": "ANSI_SQL",
        "expression": "SUM(case when status = 'completed' then amount end)"
      }
    ]
  },
  "description": "Amount of completed orders. Refunds don't count."
}
```

It looks different from the file above because dbt uses the older version `0.1.1`. dbt 1.12 can also [read Ossie files](https://docs.getdbt.com/docs/build/ossie-semantic-models), from a folder called `osi/`.

**From Snowflake.** The function [`SYSTEM$READ_OSSIE_YAML_FROM_SEMANTIC_VIEW`](https://docs.snowflake.com/en/sql-reference/functions/system_read_ossie_yaml_from_semantic_view) exports a semantic view, and [`SYSTEM$CREATE_SEMANTIC_VIEW_FROM_OSSIE_YAML`](https://docs.snowflake.com/en/sql-reference/stored-procedures/system_create_semantic_view_from_ossie_yaml) creates one.

**From other tools.** The project's [converters repository](https://github.com/apache/ossie-converters) had 35 converters in December 2026, including ones for Cube, Databricks, and Tableau. Read the README of the one you need, since some are still marked as under development.

To check a file against the draft, run the validator from the main repository:

```bash
git clone https://github.com/apache/ossie.git
uv run --no-project ossie/validation/validate.py shop.ossie.yaml --report
```

```text
Validation PASSED: shop.ossie.yaml
Portability report:
  Fields: 7, sql 7, nonportable_dialects only 0
  Metrics: 3, sql 3, nonportable_dialects only 0
  nonportable_extensions: none
```

The report counts the formulas that have a portable `sql` version. Here, all of them do.

## Which version should I use?

As of December 2026, there are two, and they aren't compatible:

| | 0.1.1 | 0.3.0.dev0 |
| --- | --- | --- |
| Status | Released in December 2025 | Draft that can still change |
| Models in a file | One or more, in a list | Exactly one |
| Formulas | One for each SQL dialect | One portable `sql`, plus optional dialects |
| Metrics inside a dataset | No | Yes |
| Keys and joins refer to | Columns | Fields |
| dbt 1.12 can read it | Yes | No |

Use `0.1.1` to exchange files today. The [specification](https://github.com/apache/ossie/blob/main/core-spec/spec.md) says not to depend on the draft in production. Read the draft to see where the format is going: the next release is planned as 0.3.0, and there won't be a 0.2.0.

## What should I watch out for?

- **Tools may read different versions.** dbt 1.12.8 stopped with `semantic_model field required` when I gave it the file above. In the other direction, the draft's validator rejected dbt's export. Check which version both tools support before you plan an exchange.
- **Changing the version number isn't enough.** I moved dbt's export to the new layout, and the validator still found four errors. dbt had named a field `order`, while the key and the join used the column name, `order_id` or `customer_id`.
- **A tool may not read its own export.** dbt wrote the source as `"shop"."main"."orders"`, with quotes. When I put that file in a second dbt project with the same tables, dbt couldn't match it to a model, because it compares the names with the quotes included. I used dbt 1.12.8 with DuckDB, and other databases may differ.
- **Some definitions get lost.** dbt leaves out conversion metrics, and it exports cumulative metrics without their time window. It reports both as warnings, so read the build output.
- **A valid file can still give a different number.** The validator checks the structure and the SQL syntax, and never sees your data. After an import, run the same question in both tools. For the shop, November revenue has to be 300 in each.
- **Not everything in a file is portable.** Formulas under `nonportable_dialects` and settings under `nonportable_extensions` are meant for one tool, and others can ignore them.

## When is it worth it?

Use Ossie when the same metrics have to exist in two tools, and both can read and write the same version. Keep one tool as the place where definitions are edited, generate the Ossie file from it, and treat the copies as output.

If one semantic layer already serves all your tools, you don't need Ossie yet. When you choose a new tool, ask whether it can export Ossie, since that makes it easier to leave later.
