FROM node:18-slim

WORKDIR /app

COPY package.json .
RUN npm install --production

COPY index.js .

ENV PORT=6012
ENV VOICE=aura-asteria-en

EXPOSE 6012

CMD ["npm", "start"]
