import React from 'react';
import './StrategyDisplay.css';

const StrategyDisplay = ({ strategyData, formData, onBack }) => {
  return (
    <div className="strategy-display-container">
      <div className="strategy-display">
        <div className="strategy-header">
          <h2>Election Strategy Generated</h2>
          <button className="back-btn" onClick={onBack}>
            ← Back to Form
          </button>
        </div>

        {/* Form Summary */}
        <div className="form-summary">
          <h3>Campaign Details</h3>
          <div className="summary-grid">
            <div className="summary-item">
              <span className="label">Party:</span>
              <span className="value">{formData.partyName}</span>
            </div>
            <div className="summary-item">
              <span className="label">Election Type:</span>
              <span className="value">{formData.electionType === 'loksabha' ? 'Lok Sabha' : 'Vidhan Sabha'}</span>
            </div>
            {formData.electionType === 'vidhan sabha' && (
              <div className="summary-item">
                <span className="label">State:</span>
                <span className="value">{formData.state}</span>
              </div>
            )}
          </div>
        </div>

        {/* Strategy Content */}
        <div className="strategy-content">
          <h3>Generated Strategy</h3>
          <div className="strategy-text">
            {strategyData ? (
              <div>
                {strategyData.status === 'success' ? (
                  <div>
                    <div className="strategy-header-info">
                      <p><strong>Status:</strong> {strategyData.message}</p>
                      {strategyData.output_file && (
                        <p><strong>Output File:</strong> {strategyData.output_file}</p>
                      )}
                    </div>
                    
                    {strategyData.roadmap_data && (
                      <div className="roadmap-content">
                        {typeof strategyData.roadmap_data === 'object' ? (
                          <div>
                            {Object.entries(strategyData.roadmap_data).map(([key, value]) => (
                              <div key={key} className="roadmap-section">
                                <h4>{key.replace(/_/g, ' ').toUpperCase()}</h4>
                                <div className="roadmap-value">
                                  {typeof value === 'object' ? (
                                    <pre>{JSON.stringify(value, null, 2)}</pre>
                                  ) : (
                                    <p>{value}</p>
                                  )}
                                </div>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <p>{strategyData.roadmap_data}</p>
                        )}
                      </div>
                    )}
                    
                    {strategyData.generation_summary && (
                      <div className="generation-summary">
                        <h4>Generation Summary</h4>
                        <pre>{JSON.stringify(strategyData.generation_summary, null, 2)}</pre>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="error-content">
                    <h4>Error generating strategy</h4>
                    <p><strong>Message:</strong> {strategyData.message}</p>
                    {strategyData.error && (
                      <p><strong>Error:</strong> {strategyData.error}</p>
                    )}
                  </div>
                )}
              </div>
            ) : (
              <div className="loading-strategy">
                <div className="strategy-spinner"></div>
                <p>Generating your election strategy...</p>
                <p className="loading-detail">This may take a few minutes...</p>
              </div>
            )}
          </div>
        </div>

        {/* Action Buttons */}
        <div className="strategy-actions">
          <button className="action-btn primary" onClick={() => window.print()}>
            Print Strategy
          </button>
          <button className="action-btn secondary" onClick={onBack}>
            Create New Strategy
          </button>
        </div>
      </div>
    </div>
  );
};

export default StrategyDisplay;
