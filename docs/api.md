# API Contract

- `GET /health`
- `GET /metrics/latest`
- `GET /metrics/history?limit=100&offset=0`
- `GET /processes/top?limit=10`
- `GET /alerts?limit=100&offset=0&status=open`
- `POST /alerts/acknowledge`
- `GET /model/status`
- `GET /pipeline/status`

History and alert endpoints support bounded pagination. Inputs are validated by FastAPI/Pydantic. Administrative interfaces remain local-only by default. The dashboard is read-oriented; acknowledgement is the only mutation.
