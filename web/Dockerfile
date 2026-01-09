# Build stage
FROM node:22 as build-stage
WORKDIR /app
COPY package*.json ./
# Use taobao registry for faster install in China (optional but recommended for Ruoyi)
RUN npm install --registry=https://registry.npmmirror.com
COPY . .
RUN npm run build:prod

# Production stage
FROM nginx:stable-alpine as production-stage
COPY --from=build-stage /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 5002
CMD ["nginx", "-g", "daemon off;"]
