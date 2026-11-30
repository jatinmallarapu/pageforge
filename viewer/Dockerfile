FROM node:22.16.0-bookworm-slim
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY viewer ./viewer
RUN npm run viewer:build
USER node
CMD ["npm", "run", "viewer:start"]
