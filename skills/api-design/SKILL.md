---
name: api-design
tags: [api, rest, design]
---

# API Design

- Resources as nouns, plural: `GET /api/v1/users/:id`
- Consistent response: `{data, meta, errors}`
- Consistent error: `{error: {code, message, details, requestId}}`
- Paginate lists, support filter/sort/fields
- Version via URL prefix or header
- Document with OpenAPI 3.x
- Rate limit + auth enforced
- ETags for caching
