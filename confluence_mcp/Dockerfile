FROM node:20-alpine

RUN apk add --no-cache socat

WORKDIR /app

RUN npm install -g @answerai/confluence-mcp
COPY entrypoint.sh .
RUN chmod +x entrypoint.sh

EXPOSE 8080

CMD ["./entrypoint.sh"]
