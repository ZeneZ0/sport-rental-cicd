FROM nginx:stable-alpine@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3

LABEL org.opencontainers.image.title="Sport Rental API Reverse Proxy"
LABEL org.opencontainers.image.description="Nginx reverse proxy for Sport Rental API"

COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
