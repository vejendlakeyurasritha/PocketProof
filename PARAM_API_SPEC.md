# BharatGen Param 2 Embedding API Spec

## Endpoint & Authentication
- Method: `POST`
- URL: `https://api-3cf4b59f.bharatgen.com/v1/embeddings`
- Headers:
  - `Authorization: Bearer <REDACTED>`
  - `Content-Type: application/json`
- Model ID: `param2-embedding`

## Reference cURL Example
```bash
curl https://api-3cf4b59f.bharatgen.com/v1/embeddings \
  -H "Authorization: Bearer $PARAM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"param2-embedding","input":"Namaste from Param Embedding"}'
```

## Request Format (Verified Live)
- JSON object with:
  - `"model"`: `"param2-embedding"`
  - `"input"`: string or list of strings (batching verified live: 4 texts embedded in 1 request)
- Note: Do not send unsupported extra fields such as `"input_type"`.

## Response Format & Limits (Verified Live)
- Response format: `/v1/embeddings` JSON payload (`data[i].embedding`, `data[i].index`).
- Detected embedding dimension: `2048` (float32, L2-normalized locally before cosine similarity).
- Query / document prefixes: None required.
- Max batch size / rate limits: Conservative batching (`PARAM_BATCH_SIZE=16`) with `429 Retry-After` and exponential backoff handling.
