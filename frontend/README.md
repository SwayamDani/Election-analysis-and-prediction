# Political Election Form

A React frontend application for managing political election data with MongoDB integration.

## Features

- **Party Selection**: Dropdown populated from MongoDB collection `election_db.parties` (field: `partyName`)
- **Election Type**: Choose between "Lok Sabha" or "Vidhan Sabha"
- **State Selection**: Conditional dropdown (only for Vidhan Sabha) populated from MongoDB collection `election_db.states` (field: `stateName`)

## Prerequisites

- Node.js (v18 or higher)
- MongoDB running on `localhost:27017`
- MongoDB database named `election_db` with collections:
  - `parties` with field `partyName`
  - `states` with field `stateName`

## Setup Instructions

### 1. Frontend Setup
```bash
# Install frontend dependencies
npm install

# Start the React development server
npm run dev
```

### 2. Backend Setup (Optional - for MongoDB connection)
```bash
# Install backend dependencies
npm install express mongodb cors nodemon

# Start the backend server (in a separate terminal)
node server.js
```

### 3. MongoDB Data Setup
Make sure your MongoDB has the following structure:

```javascript
// Database: election_db
// Collection: parties
[
  { "_id": "1", "partyName": "Bharatiya Janata Party (BJP)" },
  { "_id": "2", "partyName": "Indian National Congress (INC)" },
  { "_id": "3", "partyName": "Aam Aadmi Party (AAP)" }
]

// Collection: states
[
  { "_id": "1", "stateName": "Uttar Pradesh" },
  { "_id": "2", "stateName": "Maharashtra" },
  { "_id": "3", "stateName": "Bihar" }
]
```

## Development

- Frontend runs on: `http://localhost:5173`
- Backend API runs on: `http://localhost:3001`

## API Endpoints

- `GET /api/parties` - Fetch all political parties
- `GET /api/states` - Fetch all states
- `GET /api/health` - Health check

## Form Behavior

1. **Party Dropdown**: Always visible, populated from MongoDB
2. **Election Type**: Choose between "loksabha" or "vidhan sabha"
3. **State Dropdown**: Only appears when "Vidhan Sabha" is selected

## Fallback Data

If the backend is not running, the form will display fallback data for demonstration purposes.+ Vite

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Babel](https://babeljs.io/) for Fast Refresh
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/) for Fast Refresh

## Expanding the ESLint configuration

If you are developing a production application, we recommend using TypeScript with type-aware lint rules enabled. Check out the [TS template](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts) for information on how to integrate TypeScript and [`typescript-eslint`](https://typescript-eslint.io) in your project.
