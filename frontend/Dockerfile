# ──────────────────────────────────────────────────────────────
# Stage 1: Build — compile React app
# ──────────────────────────────────────────────────────────────
FROM node:20-alpine AS builder

WORKDIR /app

# Vite inlines import.meta.env.* at BUILD time — these cannot be supplied as
# runtime container env vars, they have to be build args. Without them the
# bundle bakes the dev fallback (http://localhost:8000) and every call from a
# real host fails.
#
# The default points at this image's own nginx, which reverse-proxies /api/ to
# the backend (see nginx.conf). Same-origin, so no CORS and no hostname baked
# into the bundle. Override only when the API lives on a different origin.
ARG VITE_API_URL=/api
ARG VITE_GOOGLE_CLIENT_ID=placeholder
ENV VITE_API_URL=$VITE_API_URL
ENV VITE_GOOGLE_CLIENT_ID=$VITE_GOOGLE_CLIENT_ID

# Install dependencies first (layer caching)
COPY package.json package-lock.json* ./
RUN npm ci --silent

# Copy source and build
COPY . .
RUN npm run build

# ──────────────────────────────────────────────────────────────
# Stage 2: Serve — nginx for static files
# ──────────────────────────────────────────────────────────────
FROM nginx:alpine

# Remove default nginx config
RUN rm /etc/nginx/conf.d/default.conf

# Copy custom nginx config
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy built assets from builder
COPY --from=builder /app/dist /usr/share/nginx/html

# Non-root nginx (optional — nginx:alpine runs as root by default for port 80)
RUN chown -R nginx:nginx /usr/share/nginx/html && \
    chown -R nginx:nginx /var/cache/nginx && \
    chown -R nginx:nginx /var/log/nginx && \
    touch /var/run/nginx.pid && \
    chown -R nginx:nginx /var/run/nginx.pid

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost:80/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
