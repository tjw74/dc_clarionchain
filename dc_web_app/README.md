# ClarionChain Web App

Next.js data analytics frontend for ClarionChain Bitcoin metrics.

## Features

- Dark mode UI
- Drawer navigation
- Real-time Bitcoin price data visualization
- MVRV ratio and Z-score analysis
- Responsive design

## Development

```bash
npm install
npm run dev
```

## Docker

The app is containerized and runs as part of the Docker Compose stack. Access it at `/web-app` through the Nginx reverse proxy.

## Environment Variables

- `DB_HOST`: PostgreSQL host (default: postgres)
- `DB_PORT`: PostgreSQL port (default: 5432)
- `DB_NAME`: Database name (default: clarionchain)
- `DB_USER`: Database user (default: postgres)
- `DB_PASSWORD`: Database password (default: postgres)
