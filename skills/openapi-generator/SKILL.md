---
name: openapi-generator
tags: [openapi, api-documentation]
---

# OpenAPI 3.x

## Flow
1. Metadata: title, version, servers
2. Reusable components: schemas, parameters, security
3. Paths with operations, request bodies, responses
4. Tags for logical grouping
5. Security requirements
6. Validate: `openapi-spec-validator` + `spectral`

## Rules
- `$ref` to reduce duplication
- Keep in sync with implementation
- Example values for all schemas
- Error responses for each endpoint
- All referenced schemas exist
