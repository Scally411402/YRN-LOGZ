# Bank-LOGZ Online Grabber

A comprehensive Node.js/TypeScript application for aggregating, managing, and retrieving bank account data from multiple sources. This project provides a RESTful API for handling bank account information, customer details, and financial records.

## Features

- 📊 **Data Management**: CRUD operations for bank account records
- 🔍 **Advanced Search**: Search across names, emails, and phone numbers
- 📈 **Analytics**: Statistical overview of data (by state, employment status, amount requested)
- 🔐 **Type-Safe**: Built with TypeScript for robust development
- 📱 **RESTful API**: Modern Express.js API with comprehensive endpoints
- 💾 **MySQL Database**: Persistent storage with optimized queries and indexing
- 🚀 **Production-Ready**: Configured for development and deployment

## Project Structure

```
bank-logz/
├── src/
│   ├── api/              # API routes and controllers
│   ├── database/         # Database connection and initialization
│   ├── models/           # TypeScript interfaces and types
│   ├── services/         # Business logic layer
│   ├── utils/            # Utility functions
│   ├── config/           # Configuration files
│   └── index.ts          # Application entry point
├── db/                   # Database schema and migrations
├── tests/                # Test files
├── .env.example          # Environment variables template
├── package.json          # Project dependencies
├── tsconfig.json         # TypeScript configuration
└── README.md            # This file
```

## Prerequisites

- Node.js v16+ 
- npm or yarn
- MySQL v5.7+

## Installation

1. **Clone or create the project**
   ```bash
   cd bank-logz
   ```

2. **Install dependencies**
   ```bash
   npm install
   ```

3. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your database credentials
   ```

4. **Initialize the database**
   ```bash
   npm run db:init
   ```

## Usage

### Development Mode

```bash
npm run dev
```

Starts the application with hot-reload using `ts-node`.

### Production Build

```bash
npm run build
npm start
```

### Build only

```bash
npm run build
```

Compiles TypeScript to JavaScript in the `dist/` directory.

## API Endpoints

### Bank Data Management

#### Get All Bank Logs
```
GET /api/bank-data
Query Parameters:
  - state: Filter by state code
  - employment_status: Filter by employment status
  - min_amount: Minimum amount requested
  - max_amount: Maximum amount requested
  - city: Filter by city (partial match)
  - ip_addr: Filter by IP address
  - email: Filter by email (partial match)
  - limit: Results per page (default: 50)
  - offset: Pagination offset (default: 0)

Example:
GET /api/bank-data?state=TX&employment_status=employed&limit=20
```

#### Get Bank Log by ID
```
GET /api/bank-data/:id

Example:
GET /api/bank-data/1
```

#### Add New Bank Log
```
POST /api/bank-data
Content-Type: application/json

Body: { ...bankLogEntry }

Example:
POST /api/bank-data
{
  "ip_addr": "192.168.1.1",
  "firstname": "John",
  "lastname": "Doe",
  "ssn": "123456789",
  "dob": "1990-01-01",
  ...
}
```

#### Update Bank Log
```
PUT /api/bank-data/:id
Content-Type: application/json

Body: { ...updatedFields }

Example:
PUT /api/bank-data/1
{
  "employment_status": "self-employed",
  "net_income": 5000
}
```

#### Delete Bank Log
```
DELETE /api/bank-data/:id

Example:
DELETE /api/bank-data/1
```

#### Get Statistics
```
GET /api/bank-data/stats/overview

Response:
{
  "total_records": 1000,
  "total_amount": 500000,
  "average_amount": 500,
  "by_state": { "TX": 150, "CA": 200, ... },
  "by_employment": { "employed": 800, "benefits": 200 }
}
```

#### Search Bank Logs
```
GET /api/bank-data/search/:query

Example:
GET /api/bank-data/search/john@email.com
```

### Health Check

```
GET /health

Response: { "status": "ok", "timestamp": "2024-01-01T00:00:00.000Z" }
```

## Database Schema

The application uses a MySQL table `logz` with the following fields:

- **Personal Information**: firstname, lastname, ssn, dob, gender
- **Contact Information**: email, phone_home, phone_cell, phone_work, phone_work2
- **Address**: address1, address2, city, state, zip
- **License Information**: dl_number, dl_state
- **Employment**: employment_status, employer_name, job_title, net_income
- **Financial**: amount_requested, bank_name, account_type, account_no, routing_no
- **Residence**: residence_type, residence_length
- **References**: reference1_*, reference2_* (name, relationship, phone)
- **Other**: ip_addr, military_active, direct_deposit, contact_time

Indexes are created on: `email`, `state`, `ip_addr`, `employment_status`

## Environment Variables

```env
DB_HOST=localhost          # MySQL host
DB_USER=root              # MySQL user
DB_PASSWORD=password      # MySQL password
DB_NAME=bank_logz         # Database name
DB_PORT=3306              # MySQL port

API_PORT=3000             # Express server port
NODE_ENV=development      # Environment (development/production)
```

## Development

### Linting

```bash
npm run lint
```

### Running Tests

```bash
npm test
```

## Troubleshooting

### Database Connection Failed
- Check MySQL is running
- Verify credentials in `.env`
- Ensure database exists: `npm run db:init`

### Port Already in Use
- Change `API_PORT` in `.env`
- Or kill process: `lsof -i :3000` then `kill -9 <PID>`

### Dependencies Issues
- Clear node_modules: `rm -rf node_modules && npm install`
- Update npm: `npm install -g npm@latest`

## License

MIT

## Security Note

⚠️ **IMPORTANT**: This application handles sensitive financial and personal information. When deploying to production:

- Use environment variables for all sensitive data
- Implement proper authentication and authorization
- Use HTTPS/TLS for all communications
- Implement rate limiting and input validation
- Regular security audits and updates
- Follow GDPR/CCPA compliance requirements
- Never commit `.env` or sensitive files to version control

## Support

For issues or questions, please refer to the project documentation or contact the development team.
