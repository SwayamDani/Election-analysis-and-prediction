// server.js - Simple Express server to connect to MongoDB
// Run this separately: node server.js

import express from 'express';
import { MongoClient } from 'mongodb';
import cors from 'cors';

const app = express();
const port = 3001;

// MongoDB connection string
const MONGODB_URI = 'mongodb://localhost:27017';
const DB_NAME = 'election_db';

// Enable CORS for React frontend
app.use(cors());
app.use(express.json());

let db;

// Connect to MongoDB
MongoClient.connect(MONGODB_URI)
  .then(client => {
    console.log('Connected to MongoDB');
    db = client.db(DB_NAME);
  })
  .catch(error => console.error('MongoDB connection error:', error));

// API endpoint to get all parties
app.get('/api/parties', async (req, res) => {
  try {
    console.log('Fetching parties from collection: parties');
    const parties = await db.collection('parties_data').find({}).toArray();
    console.log('Parties found:', parties);
    res.json(parties);
  } catch (error) {
    console.error('Error fetching parties:', error);
    res.status(500).json({ error: 'Failed to fetch parties' });
  }
});

// API endpoint to get all states
app.get('/api/states', async (req, res) => {
  try {
    console.log('Fetching states from collection: states');
    const states = await db.collection('states').find({}).toArray();
    console.log('States found:', states);
    res.json(states);
  } catch (error) {
    console.error('Error fetching states:', error);
    res.status(500).json({ error: 'Failed to fetch states' });
  }
});

// Health check endpoint
app.get('/api/health', (req, res) => {
  res.json({ status: 'Server is running', timestamp: new Date().toISOString() });
});

app.listen(port, () => {
  console.log(`Server running at http://localhost:${port}`);
  console.log('Make sure MongoDB is running on localhost:27017');
  console.log('Database: election_db');
  console.log('Collections: parties (field: partyName), states (field: stateName)');
});

export default app;
