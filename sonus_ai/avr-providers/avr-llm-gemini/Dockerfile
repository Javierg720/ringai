FROM node:18-slim

WORKDIR /app

COPY package.json .
RUN npm install --production

COPY index.js .

ENV PORT=6003
ENV GEMINI_MODEL=gemini-2.0-flash-exp
ENV TEMPERATURE=0.7
ENV MAX_TOKENS=150

EXPOSE 6003

CMD ["npm", "start"]
