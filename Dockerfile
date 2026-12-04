FROM node:22-alpine AS frontend-build
WORKDIR /app
RUN corepack enable && corepack prepare pnpm@10.28.0 --activate
COPY package.json pnpm-lock.yaml vite.config.ts tsconfig.json ./
COPY frontend ./frontend
RUN pnpm install --frozen-lockfile && pnpm build

FROM python:3.12-slim AS runtime
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend:/app/services/hackathon-api/tools \
    FRONTEND_DIST_DIR=/app/frontend-dist \
    HACKATHON_SCRAPER_URL=http://127.0.0.1:8080 \
    HACKATHON_SCRAPER_APP_DIR=/app/services/hackathon-api/tools
COPY backend/requirements.txt ./backend/requirements.txt
COPY services/hackathon-api/tools/requirements.txt ./services/hackathon-api/tools/requirements.txt
RUN python -m pip install --no-cache-dir -r backend/requirements.txt -r services/hackathon-api/tools/requirements.txt
COPY backend/app ./backend/app
COPY backend/run_services.py ./backend/run_services.py
COPY services/hackathon-api/tools ./services/hackathon-api/tools
COPY --from=frontend-build /app/frontend/dist ./frontend-dist
EXPOSE 3000
CMD ["python", "backend/run_services.py"]
