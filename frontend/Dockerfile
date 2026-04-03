# Base image
FROM node:18-alpine

WORKDIR /app

# Copy and install dependencies
COPY package*.json ./
RUN npm install

# Copy all files
COPY . .

# Expose Vite's default dev port
EXPOSE 3000

# Start Vite to serve assets
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "3000"]
