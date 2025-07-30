import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './ElectionForm.css';
import StrategyDisplay from './StrategyDisplay';

const ElectionForm = () => {
  // State management
  const [parties, setParties] = useState([]);
  const [states, setStates] = useState([]);
  const [formData, setFormData] = useState({
    partyName: '',
    electionType: '',
    state: ''
  });
  const [loading, setLoading] = useState(true); // Start with loading true
  const [error, setError] = useState(null);
  const [showStrategy, setShowStrategy] = useState(false);
  const [strategyData, setStrategyData] = useState(null);

  // Fetch both parties and states data on component mount
  useEffect(() => {
    console.log('Component mounted - fetching initial data...');
    fetchInitialData();
  }, []);

  // Fetch both parties and states data
  const fetchInitialData = async () => {
    try {
      setLoading(true);
      setError(null);
      console.log('Starting API requests...');
      
      // Fetch both parties and states in parallel
      const [partiesResponse, statesResponse] = await Promise.all([
        axios.get('http://localhost:3001/api/parties'),
        axios.get('http://localhost:3001/api/states')
      ]);
      
      console.log('API responses received:', { 
        parties: partiesResponse.data, 
        states: statesResponse.data 
      });
      
      // Debug: Check the structure of the first few items
      if (partiesResponse.data.length > 0) {
        console.log('First party structure:', partiesResponse.data[0]);
      }
      if (statesResponse.data.length > 0) {
        console.log('First state structure:', statesResponse.data[0]);
      }
      
      setParties(partiesResponse.data);
      setStates(statesResponse.data);
    } catch (error) {
      console.error('Error fetching data:', error);
      setError('Failed to fetch data from server. Please ensure the backend is running and MongoDB is connected.');
    } finally {
      setLoading(false);
      console.log('Data loading completed');
    }
  };

  // Handle form input changes
  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prevData => ({
      ...prevData,
      [name]: value,
      // Reset state when election type changes
      ...(name === 'electionType' && value !== 'vidhan sabha' ? { state: '' } : {})
    }));
  };

  // Handle form submission
  const handleSubmit = async (e) => {
    e.preventDefault();
    console.log('Form submitted:', formData);
    
    try {
      // Prepare the data payload
      const payload = {
        party: formData.partyName,
        election: formData.electionType === 'loksabha' ? 'loksabha' : 'vidhansabha'
      };

      // Add state for vidhansabha, or 'India' for loksabha
      if (formData.electionType === 'loksabha') {
        payload.state = 'India';
      } else if (formData.electionType === 'vidhan sabha') {
        payload.state = formData.state;
      }
      
      console.log('Sending payload to API:', payload);
      
      // Show strategy page immediately
      setShowStrategy(true);
      setStrategyData(null); // Reset strategy data
      
      // Send POST request to the specified endpoint with timeout
      const response = await axios.post('http://localhost:8000/prompt', payload, {
        headers: {
          'Content-Type': 'application/json'
        },
        timeout: 300000, // 5 minutes timeout
        maxContentLength: Infinity,
        maxBodyLength: Infinity
      });
      
      console.log('API Response:', response.data);
      setStrategyData(response.data);
      
    } catch (error) {
      console.error('Error submitting form:', error);
      
      let errorMessage = 'Unknown error occurred';
      
      if (error.code === 'ECONNREFUSED') {
        errorMessage = 'Cannot connect to the strategy generation server. Please ensure the backend server is running on http://localhost:8000';
      } else if (error.code === 'ECONNABORTED') {
        errorMessage = 'Request timeout. The strategy generation is taking longer than expected. Please try again.';
      } else if (error.response) {
        // Server responded with error status
        errorMessage = `Server error: ${error.response.status} - ${error.response.data?.message || error.response.statusText}`;
      } else if (error.request) {
        // Request was made but no response received
        errorMessage = 'No response from server. Please check if the backend server is running and accessible.';
      } else {
        errorMessage = error.message;
      }
      
      setStrategyData({
        status: 'error',
        message: 'Failed to generate strategy',
        error: errorMessage
      });
    }
  };

  // Handle back to form
  const handleBackToForm = () => {
    setShowStrategy(false);
    setStrategyData(null);
  };

  return (
    <>
      {showStrategy ? (
        <StrategyDisplay 
          strategyData={strategyData}
          formData={formData}
          onBack={handleBackToForm}
        />
      ) : (
        <div className="election-form-container">
          <div className="election-form">
            <h2>Election Form</h2>
        
        {/* Loading Screen */}
        {loading ? (
          <div className="loading-container">
            <div className="loading-spinner"></div>
            <p className="loading-text">Loading election data...</p>
            <p className="loading-subtext">Fetching parties and states from database</p>
          </div>
        ) : (
          <>
            {error && (
              <div className="error-message">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit}>
              {/* Party Name Dropdown */}
              <div className="form-group">
                <label htmlFor="partyName">Party Name:</label>
                <select
                  id="partyName"
                  name="partyName"
                  value={formData.partyName}
                  onChange={handleInputChange}
                  required
                >
                  <option value="">Select a party</option>
                  {parties.map((party) => (
                    <option key={party._id} value={party.partyName}>
                      {party.partyName}
                    </option>
                  ))}
                </select>
              </div>

              {/* Election Type Dropdown */}
              <div className="form-group">
                <label htmlFor="electionType">Election Type:</label>
                <select
                  id="electionType"
                  name="electionType"
                  value={formData.electionType}
                  onChange={handleInputChange}
                  required
                >
                  <option value="">Select election type</option>
                  <option value="loksabha">Lok Sabha</option>
                  <option value="vidhansabha">Vidhan Sabha</option>
                </select>
              </div>

              {/* State Dropdown (only shown for Vidhan Sabha) */}
              {formData.electionType === 'vidhansabha' && (
                <div className="form-group">
                  <label htmlFor="state">State:</label>
                  <select
                    id="state"
                    name="state"
                    value={formData.state}
                    onChange={handleInputChange}
                    required
                  >
                    <option value="">Select a state</option>
                    {states.map((state) => (
                      <option key={state._id} value={state.name}>
                        {state.name}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              {/* Submit Button */}
              <div className="form-group">
                <button 
                  type="submit" 
                  className="submit-btn"
                >
                  Submit
                </button>
              </div>
            </form>

            {/* Display current form data */}
            <div className="form-data-display">
              <h3>Current Selection:</h3>
              <p><strong>Party:</strong> {formData.partyName || 'Not selected'}</p>
              <p><strong>Election Type:</strong> {formData.electionType || 'Not selected'}</p>
              {formData.electionType === 'vidhan sabha' && (
                <p><strong>State:</strong> {formData.state || 'Not selected'}</p>
              )}
            </div>
          </>
        )}
          </div>
        </div>
      )}
    </>
  );
};

export default ElectionForm;
