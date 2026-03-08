FROM node:20-alpine

WORKDIR /app

COPY package.json package-lock.json* ./

# Check if package.json exists and install, else just wait (for initial setup)
RUN if [ -f package.json ]; then npm install; fi

COPY . .

# Run dev server if package.json has a dev script, else just keep alive so we can initialize
CMD if [ -f package.json ]; then npm run dev; else sleep infinity; fi
