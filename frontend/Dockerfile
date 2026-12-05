# ==============================================================================
# MAFlightTracker Frontend — Multi-stage Vite Build -> Unprivileged Nginx
# ==============================================================================

FROM node:22-alpine AS builder
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY index.html vite.config.js postcss.config.js tailwind.config.js ./
COPY public ./public
COPY src ./src

ARG VITE_BASE_PATH=/
ARG VITE_DEMO_MODE=false
ENV VITE_BASE_PATH=${VITE_BASE_PATH} \
    VITE_DEMO_MODE=${VITE_DEMO_MODE}

RUN npm run build

# ------------------------------------------------------------------------------
# Production Runtime (Non-Root Nginx on Port 8080)
# ------------------------------------------------------------------------------
FROM nginxinc/nginx-unprivileged:1.31-alpine AS runtime

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=5s --start-period=3s --retries=3 \
  CMD wget -qO- http://127.0.0.1:8080/ >/dev/null 2>&1 || exit 1

CMD ["nginx", "-g", "daemon off;"]
