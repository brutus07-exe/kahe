FROM node:22-alpine AS frontend-build
WORKDIR /app
RUN corepack enable && corepack prepare pnpm@10.28.0 --activate
COPY package.json pnpm-lock.yaml vite.config.ts tsconfig.json ./
COPY frontend ./frontend
RUN pnpm install --frozen-lockfile && pnpm build

FROM golang:1.26-alpine AS scraper-build
WORKDIR /src
COPY services/hackathon-api/go.mod services/hackathon-api/go.sum ./
RUN go mod download
COPY services/hackathon-api/ ./
RUN CGO_ENABLED=0 go build -trimpath -ldflags='-s -w' -o /out/hackathon-api ./cmd/server/main.go

FROM python:3.12-slim AS runtime
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend \
    FRONTEND_DIST_DIR=/app/frontend-dist \
    HACKATHON_SCRAPER_URL=http://127.0.0.1:8080 \
    HACKATHON_SCRAPER_BIN=/usr/local/bin/hackathon-api
COPY backend/requirements.txt ./backend/requirements.txt
RUN python -m pip install --no-cache-dir -r backend/requirements.txt
COPY backend/app ./backend/app
COPY backend/run_services.py ./backend/run_services.py
COPY --from=frontend-build /app/frontend/dist ./frontend-dist
COPY --from=scraper-build /out/hackathon-api /usr/local/bin/hackathon-api
COPY services/hackathon-api/LICENSE ./licenses/hackathon-api-MIT.txt
EXPOSE 3000
CMD ["python", "backend/run_services.py"]
