FROM node:22-bookworm-slim

WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
ARG CACHEMIND_GATEWAY_URL=http://cachemind-gateway:8000
ENV CACHEMIND_GATEWAY_URL=${CACHEMIND_GATEWAY_URL}

COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build && npm prune --omit=dev && chown -R node:node .next

ENV NODE_ENV=production
USER node
EXPOSE 3000
CMD ["npm", "start", "--", "--hostname", "0.0.0.0"]
