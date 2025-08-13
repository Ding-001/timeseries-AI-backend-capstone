# Frontend Project

A React-based frontend application for the capstone project.

## Testing

### Test Framework
- **Vitest**: Main testing framework
- **React Testing Library**: Component testing utilities
- **@testing-library/jest-dom**: Additional DOM matchers

### Test Scripts
```bash
npm test          # Run tests in watch mode
npm run test:run  # Run all tests with coverage report
npm run test:ui   # Launch test UI interface
```

### Test Files Location
```
src/
├── *.test.tsx          # Component test files
├── *.test.ts           # Utility function test files
├── test-history-api.js # History API test script
└── test/
    └── setupTests.js   # Test environment configuration
```

### Test Coverage
- Tests cover API utilities, React components, and user interactions
- Mock strategies for external dependencies (API calls, localStorage, Worker)
- Component testing includes form validation, user interactions, and error handling

### Running Tests
1. Install dependencies: `npm install`
2. Run tests: `npm test`
3. Generate coverage report: `npm run test:run`
4. View test UI: `npm run test:ui`

## Development

### Setup
```bash
npm install
npm run dev
```

### Build
```bash
npm run build
npm run preview
```

## Project Structure
- React components in `src/`
- API utilities and testing in `src/`
- Configuration files in root directory
- Docker configuration for containerization
