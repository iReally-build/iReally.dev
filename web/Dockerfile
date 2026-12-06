# Production image for the website: build the static files with Node, then
# serve them with Caddy. Node is not part of the final image.

FROM node:22-alpine AS build
WORKDIR /web
# Dependencies first, so this layer is cached until package files change.
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Vite bakes this into the JavaScript at build time. A relative URL means
# "the same site that served the page"; Caddy forwards /api/* to the API.
ENV VITE_API_URL=/api/v1
RUN npm run build

FROM caddy:2-alpine
COPY --from=build /web/dist /srv
# The Caddyfile is mounted by deploy/docker-compose.prod.yml.
