# Bank-LOGZ Deployment & Optimization Guide

This document outlines the complete production deployment strategy, security hardening, performance optimization, and testing framework for the Bank-LOGZ application.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Security Implementation](#security-implementation)
3. [Performance Optimization](#performance-optimization)
4. [Containerization](#containerization)
5. [CI/CD Pipeline](#cicd-pipeline)
6. [Testing Strategy](#testing-strategy)
7. [Deployment Checklist](#deployment-checklist)
8. [Troubleshooting](#troubleshooting)

---

## Quick Start

### Prerequisites

- Node.js 20.x
- npm 10.x
- Docker & Docker Compose (for containerization)
- PostgreSQL 16 (or Supabase connection string)
- Redis 7 (optional, for caching)
- GitHub account (for CI/CD)

### Local Development Setup

1. **Install Dependencies**
   ```bash
   npm install
   ```

2. **Build TypeScript**
   ```bash
   npm run build
   ```

3. **Initialize Database**
   ```bash
   npm run db:init
   ```

4. **Start Development Server**
   ```bash
   npm run dev
   ```
   Server runs on `http://localhost:3000`

5. **Run Tests**
   ```bash
   npm test                    # Run all tests
   npm test -- --coverage      # With coverage report
   npm test -- --watch         # Watch mode
   ```

6. **Local Docker Environment**
   ```bash
   docker-compose up
   ```
   This starts:
   - API on `http://localhost:3000`
   - PostgreSQL on `localhost:5432`
   - Redis on `localhost:6379`

---

## Security Implementation

### 1. Input Validation (Joi)

All incoming requests are validated using Joi schemas defined in `src/models/validation.ts`:

- **GET /api/bank-data**: Validates `limit`, `offset`, `state`, `employment_status`, `min_amount`, `max_amount`
- **POST /api/bank-data**: Validates required fields for new bank log entries
- **PUT /api/bank-data/:id**: Validates update payload
- **GET /api/bank-data/search/:query**: Validates search query length and format

**To integrate validation:**

```typescript
// In src/api/routes.ts
import { bankLogFilterSchema } from '../models/validation';

router.get('/', async (req, res) => {
  const { error, value } = await bankLogFilterSchema.validateAsync(req.query);
  if (error) return res.status(400).json({ success: false, error: error.message });
  
  const data = await BankDataService.getAllBankLogs(value);
  res.json({ success: true, data });
});
```

### 2. Rate Limiting

Configured in `src/middleware/security.ts`:

- **API Limiter**: 100 requests per 15 minutes per IP
- **Strict Limiter**: 5 requests per 15 minutes per IP (for sensitive endpoints)

**Usage:**
```typescript
app.use(apiLimiter);  // Apply to all routes
app.post('/api/bank-data', strictLimiter, (req, res) => { ... });  // Apply to POST
```

### 3. Security Headers

Implemented via middleware:
- X-Frame-Options: DENY (prevents clickjacking)
- X-Content-Type-Options: nosniff (prevents MIME sniffing)
- Strict-Transport-Security (HSTS): 1 year max-age
- Content-Security-Policy (CSP): Restricts resource loading
- X-XSS-Protection: 1; mode=block

### 4. CORS Hardening

Whitelist-based CORS configuration:

```typescript
const getCorsOptions = () => ({
  origin: process.env.ALLOWED_ORIGINS?.split(',') || ['http://localhost:3000'],
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'DELETE'],
  allowedHeaders: ['Content-Type', 'Authorization'],
  maxAge: 3600,
});
```

**Set `ALLOWED_ORIGINS` env var:**
```bash
ALLOWED_ORIGINS=https://app.example.com,https://admin.example.com
```

### 5. Request Logging

Morgan middleware logs all HTTP requests in development/staging:

```
GET /api/bank-data 200 12.34 ms - 1234
POST /api/bank-data 201 45.67 ms - 456
```

### 6. SQL Injection Prevention

All database queries use parameterized statements:

```typescript
// ❌ UNSAFE: Don't do this
query(`SELECT * FROM logz WHERE email = '${email}'`);

// ✅ SAFE: Use parameterized queries
query(`SELECT * FROM logz WHERE email = $1`, [email]);
```

---

## Performance Optimization

### 1. Redis Caching Layer

Cache utilities in `src/lib/cache.ts` provide TTL-based caching:

```typescript
import { getCache, setCache, invalidateCache } from '../lib/cache';

// GET with cache
async function getStatistics() {
  const cached = await getCache('stats:overview');
  if (cached) return cached;
  
  const stats = await queryDatabase();
  await setCache('stats:overview', stats, 3600);  // 1 hour TTL
  return stats;
}

// POST with cache invalidation
async function addBankLog(entry) {
  const result = await insertDatabase(entry);
  await invalidateCache('stats:overview');  // Invalidate on mutation
  return result;
}
```

**To integrate into BankDataService:**

1. Import cache utilities
2. In `getStatistics()`: Check cache first, then query, then cache result
3. In `searchBankLogs(query)`: Cache results with key `search:${query}` (5 min TTL)
4. In `addBankLog()`, `updateBankLog()`, `deleteBankLog()`: Call `invalidateCache()` after mutations

**Cache hits avoid database roundtrips:**
- Typical query: 50-200ms
- Cache hit: <5ms
- Expected improvement: ~100x faster for frequently accessed data

### 2. Database Query Optimization

- **Connection Pooling**: Max 10 connections via `pg.Pool`
- **Indexes**: Added on frequently queried columns (`email`, `state`, `ip_addr`, `employment_status`)
- **Field Selection**: Use `SELECT field1, field2` instead of `SELECT *` to reduce payload
- **Pagination**: Always use `limit` and `offset` to avoid loading entire dataset

### 3. Compression & Gzip

Add gzip compression middleware:

```typescript
import compression from 'compression';
app.use(compression());  // Compress responses >1KB
```

### 4. Response Time Tracking

Already implemented via Morgan logging. Monitor endpoint performance:

```bash
npm run dev  # Watch terminal for response times
```

---

## Containerization

### Docker Build

**Multi-stage build** in `Dockerfile`:
1. **Builder stage**: Compiles TypeScript
2. **Runtime stage**: Runs production code with Alpine Linux (20MB smaller)

**Build and run locally:**

```bash
# Build image
docker build -t bank-logz:latest .

# Run container
docker run -p 3000:3000 \
  -e DB_HOST=aws-0-us-west-2.pooler.supabase.com \
  -e DB_USER=postgres.xxx \
  -e DB_PASSWORD=xxx \
  -e DB_PORT=6543 \
  -e DB_NAME=postgres \
  -e REDIS_URL=redis://redis:6379 \
  bank-logz:latest
```

### Docker Compose (Local Development)

Orchestrates three services: API, PostgreSQL, Redis

```bash
# Start all services
docker-compose up

# In another terminal, test the API
curl http://localhost:3000/api/bank-data

# View logs
docker-compose logs -f api

# Stop all services
docker-compose down
```

**Service details:**
- **api**: Node.js application on port 3000
- **postgres**: Database on port 5432 (data persisted to `postgres_data/` volume)
- **redis**: Cache on port 6379 (optional; API gracefully handles unavailability)

---

## CI/CD Pipeline

GitHub Actions workflow in `.github/workflows/deploy.yml` automates:

### 1. Build & Test (All Branches)
- Install dependencies
- Run ESLint
- Run TypeScript compiler
- Run Jest test suite
- Generate coverage report
- Fail if coverage < 50%

### 2. Security Scan (All Branches)
- Run `npm audit` for known vulnerabilities
- Optional: Snyk integration for advanced scanning

### 3. Docker Build (All Branches)
- Build Docker image
- Push to GitHub Container Registry (GHCR)
- Tag with commit SHA and `latest`

### 4. Deploy to Staging (develop branch only)
- Triggered on push to `develop`
- Requires `AZURE_PUBLISH_PROFILE_STAGING` secret
- Deploys to Azure App Service (staging environment)

### 5. Deploy to Production (main branch only)
- Triggered on push to `main`
- Requires manual approval (optional GitHub environment)
- Deploys to Azure App Service (production environment)
- Sends Slack notification on success/failure

### Setup GitHub Secrets

Add these secrets to your GitHub repository:

1. **AZURE_PUBLISH_PROFILE_STAGING**
   - Get from Azure App Service (Staging) → Download publish profile
   - Paste entire XML content

2. **AZURE_PUBLISH_PROFILE_PROD**
   - Get from Azure App Service (Production) → Download publish profile
   - Paste entire XML content

3. **SNYK_TOKEN** (optional)
   - Get from Snyk.io after creating account
   - Enables advanced security scanning

4. **SLACK_WEBHOOK** (optional)
   - Get from Slack workspace settings → Custom Integrations → Incoming Webhooks
   - Enables deployment notifications

**To add secrets:**
1. Go to GitHub repo → Settings → Secrets and variables → Actions
2. Click "New repository secret"
3. Add name (e.g., `AZURE_PUBLISH_PROFILE_STAGING`) and value
4. Click "Add secret"

---

## Testing Strategy

### Unit Tests

File: `tests/BankDataService.test.ts`

Tests the service layer with mocked database connections:

```bash
npm test -- BankDataService.test.ts
```

**Coverage includes:**
- `getAllBankLogs()` with and without filters
- `getBankLogById()` with existing and non-existent records
- `addBankLog()` with valid entry
- `updateBankLog()` and `deleteBankLog()`
- `getStatistics()` aggregation
- `searchBankLogs()` with query string

### Integration Tests

File: `tests/routes.test.ts`

Tests HTTP endpoints with Express test client (supertest):

```bash
npm test -- routes.test.ts
```

**Coverage includes:**
- GET /api/bank-data (listing, filtering, pagination)
- GET /api/bank-data/:id (single record retrieval)
- GET /api/bank-data/stats/overview (statistics)
- GET /api/bank-data/search/:query (search functionality)
- POST /api/bank-data (record creation)
- PUT /api/bank-data/:id (record update)
- DELETE /api/bank-data/:id (record deletion)
- GET /health (health check endpoint)

### Running Tests

```bash
# Run all tests
npm test

# Run with coverage report
npm test -- --coverage

# Run single file
npm test -- BankDataService.test.ts

# Watch mode (re-run on file changes)
npm test -- --watch

# Update snapshots (if using snapshots)
npm test -- --updateSnapshot
```

### Coverage Goals

- **Branches**: ≥50%
- **Functions**: ≥50%
- **Lines**: ≥50%
- **Statements**: ≥50%

View coverage report:
```bash
npm test -- --coverage
# Opens coverage/lcov-report/index.html in browser
```

---

## Deployment Checklist

### Pre-Deployment

- [ ] All tests pass: `npm test`
- [ ] No lint errors: `npm run lint`
- [ ] TypeScript compiles: `npm run build`
- [ ] All secrets added to GitHub
- [ ] Environment variables documented in `.env.example`
- [ ] CORS `ALLOWED_ORIGINS` configured for production domain
- [ ] Database migrations applied: `npm run db:init`
- [ ] Redis URL configured if using caching
- [ ] Rate limit thresholds reviewed and adjusted if needed

### Deployment

1. **Push to develop** (staging deployment)
   ```bash
   git checkout develop
   git merge feature-branch
   git push origin develop
   ```
   - CI/CD runs automatically
   - Monitor: GitHub Actions tab
   - Test: https://staging.example.com/api/bank-data

2. **Push to main** (production deployment)
   ```bash
   git checkout main
   git merge develop
   git push origin main
   ```
   - CI/CD runs automatically
   - Manual approval required (if configured)
   - Monitor: GitHub Actions tab
   - Test: https://example.com/api/bank-data

### Post-Deployment

- [ ] Monitor API uptime: `curl https://example.com/health`
- [ ] Check error logs in Azure/AWS console
- [ ] Verify database connectivity
- [ ] Test key endpoints manually
- [ ] Check Slack notifications for deployment status

---

## Troubleshooting

### Common Issues

#### 1. npm install fails
```bash
# Clear npm cache
npm cache clean --force

# Delete node_modules and package-lock.json
rm -rf node_modules package-lock.json

# Reinstall
npm install
```

#### 2. TypeScript compilation errors
```bash
# Check for missing types
npm install --save-dev @types/missing-package

# Clear build artifacts
rm -rf dist/

# Rebuild
npm run build
```

#### 3. Database connection fails
```bash
# Verify .env file exists with correct credentials
cat .env

# Test Postgres connection
psql -h aws-0-us-west-2.pooler.supabase.com -U postgres.xxx -d postgres

# Check connection pooler mode
# If using Supabase, verify "transaction" mode is enabled
```

#### 4. Tests fail with "Cannot find module 'jest'"
```bash
# Jest is in devDependencies, install first
npm install

# Run tests
npm test
```

#### 5. Docker build fails
```bash
# Check Docker version
docker --version  # Should be 20.x+

# Build with verbose output
docker build -t bank-logz . --progress=plain

# Check for Dockerfile syntax errors
docker build --no-cache -t bank-logz .
```

#### 6. docker-compose fails to start Postgres
```bash
# Check if port 5432 is already in use
lsof -i :5432

# Stop existing Postgres container
docker-compose down

# Remove volumes to reset database
docker-compose down -v

# Restart
docker-compose up
```

#### 7. Slow API responses
```bash
# Check if Redis is running
docker ps | grep redis

# Clear Redis cache
redis-cli FLUSHALL

# Monitor query times
npm run dev  # Watch terminal for response times

# Enable slow query logging in PostgreSQL
# (requires admin access to database)
```

#### 8. GitHub Actions CI/CD fails
```bash
# Check workflow syntax
# .github/workflows/deploy.yml should be valid YAML

# View workflow logs
# Go to GitHub repo → Actions → Latest workflow run

# Common causes:
# - Missing GitHub secrets (AZURE_PUBLISH_PROFILE_STAGING)
# - Test failures (npm test fails in CI environment)
# - Docker build errors (check Dockerfile syntax)
# - Insufficient permissions on GitHub secrets
```

### Getting Help

1. **Check application logs**
   ```bash
   # Local development
   npm run dev  # See terminal output
   
   # Docker container
   docker-compose logs api
   
   # Azure/AWS production
   # Check Azure Portal or AWS CloudWatch
   ```

2. **Verify connectivity**
   ```bash
   # Test API endpoint
   curl http://localhost:3000/health
   
   # Test database
   npm run dev  # Logs connection status on startup
   
   # Test Redis
   redis-cli ping  # Should return "PONG"
   ```

3. **Review documentation**
   - README.md: Project overview and API endpoints
   - DEPLOYMENT.md: This file (deployment strategy)
   - .env.example: Required environment variables

---

## Summary

The Bank-LOGZ application is now configured for production deployment with:

✅ **Security**: Input validation, rate limiting, security headers, SQL injection prevention, CORS hardening
✅ **Performance**: Redis caching, connection pooling, database indexes, query optimization
✅ **Containerization**: Docker multi-stage build, docker-compose orchestration
✅ **CI/CD**: GitHub Actions automation (build, test, security scan, deploy)
✅ **Testing**: Jest unit tests, supertest integration tests, coverage tracking

**Next Steps:**
1. Run `npm install && npm run build && npm test`
2. Test locally with `docker-compose up`
3. Add GitHub secrets for CI/CD deployments
4. Push to `develop` branch to trigger staging deployment
5. Monitor logs and verify endpoints are responding

For questions or issues, refer to the troubleshooting section above.
