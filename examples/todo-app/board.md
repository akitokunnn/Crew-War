# Board (append only)

| # | From | To | What |
|---|---|---|---|
| 1 | lead | all | Interfaces frozen: `GET /lists/{id}/changes?since=<rev>`, `POST /lists/{id}/changes`. Change shape in plan section 3. |
| 2 | sync | app | `rev` is a server-assigned integer; the app must not invent one offline. Use a client id per queued change instead. |
| 3 | app | sync | Need `415` vs `409` distinguished in the error body so the app can show "update the app" vs "retry". |
| 4 | sync | app | Done for #3: error body has `code` and `detail`. See commit in the sync block's delivery. |
| 5 | test line | sync | The offline test found duplicates when the same queued change is sent twice. Must fix: idempotency by client id. |
