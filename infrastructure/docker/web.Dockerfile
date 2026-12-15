FROM node:22-alpine AS deps
WORKDIR /app/apps/web
COPY apps/web/package.json apps/web/package-lock.json* ./
RUN npm ci 2>/dev/null || npm install

FROM node:22-alpine AS build
WORKDIR /app/apps/web
COPY --from=deps /app/apps/web/node_modules ./node_modules
COPY apps/web .
RUN npm run build

FROM node:22-alpine AS run
WORKDIR /app/apps/web
COPY --from=build /app/apps/web ./
EXPOSE 3000
CMD ["npm", "run", "start"]
