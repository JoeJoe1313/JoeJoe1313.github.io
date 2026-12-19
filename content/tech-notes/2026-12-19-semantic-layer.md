---
Title: Semantic Layer
Date: 2026-12-19 08:00
Category: Computer Science
Tags: cs, sql, ai, llm, tech-notes
Slug: semantic-layer
Status: published
---

**A semantic layer is a shared set of business definitions, such as what "revenue" means and how orders link to customers, that sits between your data and the tools that query it.** A tool asks for a metric by name, and the layer works out the SQL. The examples use MetricFlow, the open-source engine behind the [dbt Semantic Layer](https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-sl).

## What problem does it solve?

Your online shop has an `orders` table in its data warehouse:

```text
order_id  customer_id  ordered_at  status     amount
--------  -----------  ----------  ---------  ------
     121            1  2026-11-03  completed      40
     122            1  2026-11-09  completed      60
     123            2  2026-11-12  refunded      200
     124            2  2026-11-20  completed      50
     125            3  2026-11-24  completed     150
     126            3  2026-12-02  completed      80
```

A `customers` table says that customers 1 and 2 are in Bulgaria and customer 3 is in Portugal.

What was the revenue in November? The finance report adds up completed orders and shows 300. The marketing dashboard adds up the whole `amount` column and shows 500, because it includes order `123`, which was refunded. Both queries run without errors, and nothing in the table says which one is right. An AI agent that writes its own SQL has to guess.

A semantic layer moves that decision out of the individual queries and into one place.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-19-semantic-layer/own_sql_vs_semantic_layer.svg" width="760" height="350" class="zoomable" style="display: block; margin: 0 auto" alt="Two ways for a finance report, a marketing dashboard, and an AI agent to get November revenue. On the left, each writes its own SQL against the warehouse: the report sums completed orders and shows 300, the dashboard sums all orders and shows 500, and the agent makes a new guess each time and shows 300 or 500. On the right, all three ask a semantic layer for revenue, defined as the sum of completed orders. It generates the SQL, and all three show 300.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The warehouse tables are the same on both sides. Only the place where "revenue" is defined changes.</figcaption>
</figure>

## How do I define a metric?

You describe your tables with three kinds of definitions:

- A **metric** is a number you want to track, with its formula: `revenue`.
- A **dimension** is something you group or filter by: `country`, `ordered_at`.
- An **entity** is a thing that tables have in common, identified by a key: `customer`. Entities tell the engine how to join.

In dbt, they go in a YAML file next to the *dbt models*, which are the tables and views that dbt builds:

```yaml
models:
  - name: orders
    semantic_model:
      enabled: true
    agg_time_dimension: ordered_at
    columns:
      - name: order_id
        entity:
          type: primary
          name: order
      - name: customer_id
        entity:
          type: foreign
          name: customer
      - name: ordered_at
        granularity: day
        dimension:
          type: time
    metrics:
      - name: revenue
        description: Amount of completed orders. Refunds don't count.
        type: simple
        agg: sum
        expr: case when status = 'completed' then amount end
      - name: completed_orders
        type: simple
        agg: count
        expr: case when status = 'completed' then order_id end
      - name: average_order_value
        type: ratio
        numerator: revenue
        denominator: completed_orders

  - name: customers
    semantic_model:
      enabled: true
    columns:
      - name: customer_id
        entity:
          type: primary
          name: customer
      - name: country
        dimension:
          type: categorical
```

This is the [YAML format of dbt 1.12 and later](https://docs.getdbt.com/docs/build/latest-metrics-spec). The project also needs a [time spine](https://docs.getdbt.com/docs/build/metricflow-time-spine), a table with one row per day, or dbt stops with a parsing error. I ran the examples with dbt Core 1.12.8, `dbt-metricflow` 0.16.0, and a local DuckDB database.

## How do I query it?

Name the metrics and the dimensions, and leave out the tables, joins, and formulas. `customer__country` is the `country` dimension of the `customer` entity, joined by two underscores:

```bash
mf query --metrics revenue,average_order_value \
  --group-by customer__country \
  --start-time 2026-11-01 --end-time 2026-11-30
```

```text
customer__country      revenue    average_order_value
-------------------  ---------  ---------------------
Bulgaria                   150                     50
Portugal                   150                    150
```

Add `--explain` to see the SQL instead of the result. For `revenue` alone, MetricFlow wrote this:

```sql
SELECT
  customers_src_10000.country AS customer__country
  , SUM(subq_3.__revenue) AS revenue
FROM (
  SELECT
    customer_id AS customer
    , case when status = 'completed' then amount end AS __revenue
  FROM "shop"."main"."orders" orders_src_10000
  WHERE DATE_TRUNC('day', ordered_at) BETWEEN '2026-11-01' AND '2026-11-30'
) subq_3
LEFT OUTER JOIN
  "shop"."main"."customers" customers_src_10000
ON
  subq_3.customer = customers_src_10000.customer_id
GROUP BY
  customers_src_10000.country
```

The join comes from the shared `customer` entity, and the refund rule from the definition of `revenue`. Dashboards and agents don't run `mf` themselves. They connect through an API, or through the [dbt MCP server](https://docs.getdbt.com/docs/dbt-ai/about-mcp) for AI tools. In dbt, the Semantic Layer APIs are [part of the paid plans](https://docs.getdbt.com/docs/use-dbt-semantic-layer/sl-architecture), while MetricFlow itself is free.

## Why not just create a view?

A view can hold the refund rule too, but it also fixes the grouping. Suppose a view stores the average order value per country: 50 for Bulgaria and 150 for Portugal. Someone who needs the total averages the two rows and gets 100. The correct value is 75, which is 300 divided by 4 completed orders.

A metric stores the formula instead of the result. When you ask for `average_order_value` without a country, the engine divides the two totals again and returns 75. One definition works for every grouping, so you don't need a view for each.

## Does it help AI agents?

It makes their task smaller. The agent picks a metric and dimensions, and the engine writes the SQL, so the same choice always gives the same query.

dbt Labs [compared the two approaches](https://docs.getdbt.com/blog/semantic-layer-vs-text-to-sql-2026) in April 2026, on 11 questions asked 20 times each. Claude Sonnet 4.6 was right 90.0% of the time when it wrote SQL and 98.2% through the semantic layer. For GPT-5.3 Codex, it was 84.1% and 100%. This is a small test by a vendor of its own product, and three dbt models had to be added before the layer could answer every question.

Written definitions help even without an engine. In a [preprint from the same month](https://arxiv.org/abs/2604.25149), three LLMs answered 100 questions about a retail database. Adding a 4 KB document that explained the measures and conventions raised accuracy by 17 to 23 percentage points, to about 68%.

## Which tools have one?

| Tool | Where the definitions live | Who can query them |
| --- | --- | --- |
| [dbt Semantic Layer](https://docs.getdbt.com/docs/build/about-metricflow) | YAML in a dbt project | The command line, or other tools through APIs |
| [Cube](https://docs.cube.dev/docs/introduction) | YAML or JavaScript files | Other tools, through SQL, REST, and GraphQL APIs |
| [Snowflake semantic views](https://docs.snowflake.com/en/user-guide/views-semantic/overview) | An object in the database | SQL queries and Snowflake's agents |
| [Databricks metric views](https://docs.databricks.com/aws/en/uc-semantics/metric-views/) | An object in Unity Catalog | SQL queries, dashboards, agents, and BI tools |
| [Looker](https://docs.cloud.google.com/looker/docs/what-is-lookml) | LookML files in a project | Looker, which builds its SQL from them |

## What should I watch out for?

- **It only answers what you've defined.** Grouping `revenue` by `customer__city` fails, and the error lists the dimensions that exist. That is better than a wrong number, but people need a way to ask for new definitions, or they'll go back to writing their own SQL.
- **Some groupings are refused on purpose.** Each customer can have several orders, so joining `customers` to `orders` and counting rows gives 6 customers instead of 3. MetricFlow [doesn't allow joins that repeat rows](https://docs.getdbt.com/docs/build/join-logic) like this one. Define a metric on `orders` instead.
- **Nothing forces people to use it.** Anyone who can read `orders` can still run `SUM(amount)`. Connect dashboards and agents to the layer, and limit who can query the raw tables.
- **A wrong definition is wrong everywhere.** One edit to `revenue` changes every report. Keep the definitions in Git, review changes, and compare the numbers before and after.
- **An agent can still pick the wrong metric.** If `revenue` and `gross_revenue` both exist, the name alone may not be enough. Write descriptions that say what is included and what isn't.
- **Not every layer writes the SQL itself.** As of December 2026, Snowflake's documentation says that Cortex Agents read the semantic view and generate SQL against the physical tables directly. There, the definitions guide the agent but don't replace its SQL.
- **Definitions don't move easily between tools.** Each tool has its own format. [Apache Ossie](https://ossie.apache.org/), formerly Open Semantic Interchange, is a shared format still in the Apache Incubator, and dbt 1.12 [reads only versions 0.1.0 and 0.1.1](https://docs.getdbt.com/docs/build/ossie-semantic-models) of it.

## When is it worth it?

Use a semantic layer when several tools, teams, or agents report the same numbers, or when people already argue about whose number is right. Start with the few metrics that cause the arguments, and use the layer that comes with your warehouse or BI tool if it has one. Choose a separate one, such as dbt or Cube, when the definitions have to serve several tools.

If you have one dashboard and one team, a view with a clear name and a comment is enough.
