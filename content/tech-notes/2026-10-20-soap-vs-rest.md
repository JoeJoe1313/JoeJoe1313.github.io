---
Title: SOAP vs. REST
Date: 2026-10-20 07:00
Modified: 2026-12-01 17:20
Category: Computer Science
Tags: cs, api, http, soap, rest, tech-notes
Slug: soap-vs-rest
Status: published
---

**SOAP is a messaging protocol; REST is an architectural style.** Both let applications communicate through APIs. SOAP standardizes the message: an XML envelope with rules for processing it. REST (Representational State Transfer) organizes an API around *resources*, such as an order, and transfers representations of them. See the [SOAP specification](https://www.w3.org/TR/soap12-part1/) and [REST's original definition](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm).

## What does the same request look like in each?

A shopping app asks for order `123`. SOAP puts the operation and the order ID inside an XML envelope. REST over HTTP uses the method and the URL.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-20-soap-vs-rest/same_request.svg" width="760" height="452" class="zoomable" style="display: block; margin: 0 auto" alt="The same order lookup in SOAP and in REST over HTTP. In SOAP, the operation, order ID, and result are in XML envelopes sent to one URL, and an unknown order returns HTTP 400 with a Fault. In REST, the method is the operation, the URL holds the order ID, the body holds the result, and an unknown order returns HTTP 404.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Simplified messages. The full versions are below.</figcaption>
</figure>

### SOAP: send a message

```http
POST /OrderService HTTP/1.1
Host: api.example.com
Content-Type: application/soap+xml; charset=utf-8

<soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope"
               xmlns:ord="https://example.com/orders">
  <soap:Body>
    <ord:GetOrder>
      <ord:Id>123</ord:Id>
    </ord:GetOrder>
  </soap:Body>
</soap:Envelope>
```

`Envelope` and `Body` belong to SOAP. `GetOrder` belongs to this application. The reply is another envelope. If the order doesn't exist, the body contains a `Fault`, and the HTTP status is `400` when the fault blames the sender:

```http
HTTP/1.1 400 Bad Request
Content-Type: application/soap+xml; charset=utf-8

<soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope">
  <soap:Body>
    <soap:Fault>
      <soap:Code><soap:Value>soap:Sender</soap:Value></soap:Code>
      <soap:Reason>
        <soap:Text xml:lang="en">Order 123 not found</soap:Text>
      </soap:Reason>
    </soap:Fault>
  </soap:Body>
</soap:Envelope>
```

SOAP can also carry documents that aren't function calls. [SOAP primer](https://www.w3.org/TR/soap12-part0/) and [HTTP binding](https://www.w3.org/TR/soap12-part2/)

### REST over HTTP: request a resource

```http
GET /orders/123 HTTP/1.1
Host: api.example.com
Accept: application/json
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "id": 123,
  "status": "shipped"
}
```

The JSON is a *representation* of the order. If the order doesn't exist, the response is `404 Not Found`. Other actions use other methods on the same resources:

```text
GET    /orders/123  → Read the order
POST   /orders      → Create an order (201 Created)
PATCH  /orders/123  → Update part of the order
DELETE /orders/123  → Delete the order
```

These follow standard [HTTP method semantics](https://www.rfc-editor.org/rfc/rfc9110.html#section-9) and the [PATCH specification](https://www.rfc-editor.org/rfc/rfc5789.html). `POST` can do other processing too.

## How do they compare?

| Aspect | SOAP | REST over HTTP |
| --- | --- | --- |
| Format | XML envelope | Any; often JSON |
| What you call | Operations, or document messages | Resources, through HTTP methods |
| Errors | `Fault` in the envelope, with HTTP 400 or 500 | HTTP status codes such as 404 |
| Caching | Calls are usually `POST`, so responses are rarely cached | `GET` responses are cacheable by default |
| Interface description | Commonly [WSDL](https://www.w3.org/TR/wsdl.html) and XML Schema | Often [OpenAPI](https://spec.openapis.org/oas/latest.html) |
| Transport | HTTP or another protocol binding | HTTP, for web APIs |

## What is easy to get wrong?

- **REST does not mean JSON.** XML, HTML, and other representations are possible.
- **Stateless does not mean no database.** Each request carries everything the server needs to understand it, but the server still stores orders. [REST's constraints](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm#sec_5_1)
- **Resource URLs alone don't make an API RESTful.** REST also expects responses to include links that tell the client what it can do next, called *hypermedia*. [Fielding's explanation](https://roy.gbiv.com/untangled/2008/rest-apis-must-be-hypertext-driven)
- **SOAP is not automatically more secure.** Both can use HTTPS. SOAP also has [WS-Security](https://docs.oasis-open.org/wss/v1.1/wss-v1.1-spec-os-SOAPMessageSecurity.pdf) for signing and encrypting messages, but you still have to implement and configure it.

## Which should I use?

Start with REST for new web, mobile, and public APIs. Use SOAP when a partner or enterprise system already requires its contract or its messaging standards.
