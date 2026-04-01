FROM node:20-alpine AS build

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .

ARG VITE_API_URL=
ARG VITE_API_TIMEOUT_MS=120000
ARG VITE_LLM_REQUEST_TIMEOUT_MS=180000
ENV VITE_API_URL=${VITE_API_URL}
ENV VITE_API_TIMEOUT_MS=${VITE_API_TIMEOUT_MS}
ENV VITE_LLM_REQUEST_TIMEOUT_MS=${VITE_LLM_REQUEST_TIMEOUT_MS}

RUN npm run build

FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 5173

CMD ["nginx", "-g", "daemon off;"]
