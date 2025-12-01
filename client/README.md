# React Client

Modern React TypeScript frontend for CityAirQ air quality monitoring system.

## Purpose

Web interface providing:
- User authentication (mock for current phase)
- User management dashboard
- Statistics visualization
- Responsive design with dark mode support

## Tech Stack

- React 18 with TypeScript
- Vite - Fast build tool and dev server
- Tailwind CSS - Utility-first styling
- Axios - HTTP client for API calls
- Nginx - Production web server

## Features

### Current Phase

- Login page with form validation
- User list table with pagination support
- Statistics dashboard (total users, active users, role distribution)
- Responsive design (mobile, tablet, desktop)
- Dark mode support
- Mock authentication for testing

### Future Enhancements

- Keycloak OAuth2 integration
- JWT token management
- Protected routes
- Real-time air quality dashboard
- WebSocket updates
- Advanced user management (CRUD)
- Role-based UI rendering

## Commands

### Development

```bash
cd client

# Install dependencies
npm install

# Start dev server (http://localhost:3000)
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Lint code
npm run lint
```

### Docker

```bash
# Build image
docker build -t cityairq-react-client:latest .

# Run container
docker run -p 3000:80 cityairq-react-client:latest

# Access at http://localhost:3000
```

### Test Login

Credentials for current phase (mock auth):
- Email: admin@cityairq.com
- Password: test123

Any email works with password "test123".

## Project Structure

```
client/
├── src/
│   ├── components/
│   │   ├── Login.tsx          # Login form
│   │   └── UserList.tsx       # User management table
│   ├── services/
│   │   └── api.ts             # API client and endpoints
│   ├── App.tsx                # Main application component
│   ├── main.tsx               # Entry point
│   ├── index.css              # Global styles + Tailwind
│   └── vite-env.d.ts          # TypeScript declarations
├── public/                    # Static assets
├── index.html                 # HTML template
├── vite.config.ts             # Vite configuration
├── tailwind.config.js         # Tailwind theming
├── tsconfig.json              # TypeScript configuration
├── nginx.conf                 # Production server config
├── Dockerfile                 # Multi-stage build
└── package.json               # Dependencies
```

## Configuration

### Environment Variables

Create `.env` file:

```bash
VITE_API_URL=http://localhost:8001
VITE_ENV=development
```

### API Proxy

Development server proxies `/api/*` to Gateway service:

```typescript
// vite.config.ts
proxy: {
  '/api': {
    target: 'http://gateway:8001',
    changeOrigin: true,
    rewrite: (path) => path.replace(/^\/api/, '')
  }
}
```

## Components

### Login Component

Features:
- Email and password inputs
- Form validation
- Loading state during authentication
- Error message display
- Test credentials shown for convenience

### UserList Component

Features:
- User table with avatar, name, email, role, status
- Statistics cards (total users, active users, by role)
- Role badges with color coding (admin=red, editor=blue, viewer=gray)
- Active/Inactive status indicators
- Last login timestamp
- Responsive design

### App Component

Features:
- Navigation bar with user info
- Logout functionality
- Conditional rendering (login vs dashboard)
- Clean layout structure

## API Integration

### Endpoints Used

```typescript
// User management
GET  /users                    // List all users
GET  /statistics               // User statistics
GET  /users/keycloak/:id       // Get user by Keycloak ID

// Health check
GET  /health                   // Service health
```

### API Service

Located in `src/services/api.ts`:

```typescript
import { getUsers, getUserStats } from './services/api';

// Fetch users
const users = await getUsers();

// Get statistics  
const stats = await getUserStats();
```

## Styling

### Tailwind Configuration

Custom theme in `tailwind.config.js`:

```javascript
colors: {
  primary: {
    500: '#0ea5e9',  // Sky blue
    600: '#0284c7',
    700: '#0369a1',
  }
}
```

### Custom Utility Classes

Defined in `src/index.css`:

```css
.btn-primary     /* Primary button style */
.btn-secondary   /* Secondary button style */
.input-field     /* Form input style */
.card            /* Card container style */
```

### Dark Mode

Automatically detects system preference using Tailwind's `dark:` variants.

## Production Build

### Multi-Stage Dockerfile

**Stage 1: Build**
- Uses Node.js 20 Alpine
- Installs dependencies
- Builds production bundle with Vite

**Stage 2: Serve**
- Uses Nginx 1.25 Alpine
- Copies built files from stage 1
- Serves on port 80

### Nginx Configuration

Features in `nginx.conf`:
- SPA routing (all routes → index.html)
- Gzip compression
- Static asset caching (1 year)
- Security headers
- API proxy to Gateway service
- Health check endpoint

### Build Optimization

Production build:
- Minified JavaScript
- Tree-shaking (removes unused code)
- Code splitting
- Asset optimization
- Source maps disabled

Bundle size:
- Uncompressed: ~500KB
- Gzipped: ~150KB

## Development

### Adding New Component

```typescript
// src/components/NewComponent.tsx
import React from 'react';

interface NewComponentProps {
  data: string;
}

const NewComponent: React.FC<NewComponentProps> = ({ data }) => {
  return (
    <div className="card">
      <h2 className="text-xl font-bold">{data}</h2>
    </div>
  );
};

export default NewComponent;
```

### Adding API Endpoint

```typescript
// src/services/api.ts
export const getCustomData = async (): Promise<CustomData> => {
  const response = await api.get('/custom-endpoint');
  return response.data;
};
```

## Testing

### Manual Testing

```bash
# Start all services
cd ../..
./scripts/start.sh

# Access frontend
open http://localhost:3000

# Test login with test credentials
# Verify user list loads
# Check statistics display
```

### Future: Automated Tests

```bash
# Unit tests (to be added)
npm run test

# E2E tests with Playwright (to be added)
npm run test:e2e
```

## Monitoring

### View Logs

```bash
# Docker Compose
docker compose -f deploy/docker-compose.dev.yml logs react-client -f

# Docker Swarm
docker service logs cityairq_react-client -f
```

### Nginx Access Logs

```bash
docker exec cityairq-react-client cat /var/log/nginx/access.log
docker exec cityairq-react-client cat /var/log/nginx/error.log
```

## Troubleshooting

### Dev server won't start

```bash
# Check port 3000 is free
sudo lsof -i :3000

# Clear node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

### Build errors

```bash
# Check TypeScript errors
npm run build

# Clear cache
rm -rf node_modules/.vite
npm run dev
```

### API calls failing

```bash
# Verify VITE_API_URL in .env
cat .env

# Check Gateway is running
curl http://localhost:8001/health

# Check browser console for CORS errors
```

### White screen in production

```bash
# Check Nginx logs
docker logs cityairq-react-client

# Verify build files exist
docker exec cityairq-react-client ls /usr/share/nginx/html

# Test build locally
npm run build
npm run preview
```

### Port 3000 conflict

```bash
# Find process
sudo lsof -i :3000

# Kill process
kill -9 PID

# Or use different port
npm run dev -- --port 3001
```

## Performance

### Lighthouse Score

Target metrics:
- Performance: 95+
- Accessibility: 95+
- Best Practices: 95+
- SEO: 90+

### Optimization Tips

1. Lazy load components with React.lazy()
2. Implement pagination for large lists
3. Use React.memo for expensive components
4. Optimize images (WebP format)
5. Enable HTTP/2 in production

## Browser Support

- Chrome/Edge (last 2 versions)
- Firefox (last 2 versions)
- Safari (last 2 versions)
- Mobile browsers (iOS Safari, Chrome Mobile)

## Dependencies

### Production

```json
{
  "react": "^18.2.0",
  "react-dom": "^18.2.0",
  "axios": "^1.6.2"
}
```

### Development

```json
{
  "@vitejs/plugin-react": "^4.2.1",
  "typescript": "^5.2.2",
  "vite": "^5.0.8",
  "tailwindcss": "^3.3.6",
  "autoprefixer": "^10.4.16",
  "postcss": "^8.4.32"
}
```

## References

- React Documentation: https://react.dev
- TypeScript: https://www.typescriptlang.org
- Vite: https://vitejs.dev
- Tailwind CSS: https://tailwindcss.com
- Axios: https://axios-http.com
