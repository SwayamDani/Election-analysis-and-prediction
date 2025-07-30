# Copilot Instructions

<!-- Use this file to provide workspace-specific custom instructions to Copilot. For more details, visit https://code.visualstudio.com/docs/copilot/copilot-customization#_use-a-githubcopilotinstructionsmd-file -->

This is a React frontend application for political election data management. The project includes:

- React components for election forms
- MongoDB integration for fetching political party data, election types, and state information
- Form components with dropdowns for:
  - Party names (from MongoDB collection: election_db.parties.partyName)
  - Election types (Lok Sabha or Vidhan Sabha)
  - States (conditional dropdown for Vidhan Sabha elections from MongoDB collection: election_db.states)

When working with this project:
- Use functional components with React hooks
- Follow modern React patterns and best practices
- Ensure proper error handling for API calls
- Use axios for HTTP requests to the backend
- Maintain responsive design principles
