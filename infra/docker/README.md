# Docker notes

The deployable image is the root [`Dockerfile`](../../Dockerfile). It builds the React studio and
serves it from FastAPI in one container.

```bash
# from the repository root
docker build -t gigbid .
docker run --rm -p 8000:8000 gigbid
```

`infra/docker-compose.yml` wraps the same image for a one-command local run:

```bash
docker compose -f infra/docker-compose.yml up --build
```