# Code Dance - Conversational AI for Time-Series Forecasting

[![Open in Visual Studio Code](https://classroom.github.com/assets/open-in-vscode-2e0aaae1b6195c2367325f4f02e2d04e9abb55f0b24a779b69b11b9e10269abc.svg)](https://classroom.github.com/online_ide?assignment_repo_id=19724772&assignment_repo_type=AssignmentRepo)

A web application that democratizes predictive analytics through conversational AI, allowing users to ask natural language questions about their time-series data and receive accurate, math-backed forecasting insights.

## Project Overview

This project will develop a responsive web application that allows Building Managers to upload time-series data and quickly obtain business forecasting and analysis results through natural language queries. The system will integrate Data Cruiser's forecasting API and LLM model interfaces, providing intuitive data trend charts and textual explanations. The deliverable does not include self-built forecasting algorithms, does not involve fine-grained user role permission management, and focuses on simple and user-friendly experience.

### Client
- **Alicia Dudek** (CEO, DataCruiser)
- **Co-Supervisors**: Flora Salim (CTO, UNSW Professor), Hao Xue (Chief Engineer, UNSW Lecturer)

### Team Members
- **Jingfei Chen** (z5521668) - Team Leader, AI Developer
- **Haotian Deng** (z5449610) - Project Owner, Backend Developer
- **Shengyi Ding** (z5453739) - Backend Developer
- **Zizhen Liu** (z5237506) - Frontend Developer
- **Ciayi Chang** (z5467129) - Frontend Developer
- **Yuchen Bian** (z5468765) - AI Developer

## Features

### Current Frontend Implementation
- **User Authentication System** - Login and registration functionality
- **Data Upload Interface** - Support for CSV/Excel file uploads with time-series data
- **Conversational Query Interface** - Natural language question input with animated UI
- **Results Display** - Interactive results presentation with follow-up questioning
- **User Settings Management** - Personalized user preferences
- **Responsive Design** - Modern UI with dark/light mode support
- **Real-time Animations** - Smooth transitions and loading states

### Planned Backend Integration (In Development)
- Time-series data ingestion and normalization
- LLM integration for natural language processing
- Statistical forecasting algorithms
- API integration capabilities
- Secure data handling

## Tech Stack

### Frontend
- **React** + **Vite** - Modern development setup
- **Tailwind CSS** - Utility-first CSS framework
- **React Router** - Client-side routing
- **Papa Parse** - CSV file parsing
- **React Context** - State management

### Backend
- **Python** Flask - Backend services
- **LLM APIs** OpenAI - Natural language processing
- **Time-series Analysis Libraries** - Forecasting capabilities
- **Database** - Data storage and management

## Getting Started

### Prerequisites
- Node.js (v14 or higher)
- npm or yarn package manager

### Installation
1. Clone the repository:
   ```bash
   git clone [repository-url]
   cd capstone-project-25t2-9900-f16a-bread2
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm run dev
   ```

4. Open your browser and navigate to `http://localhost:5173`

## Project Structure

```
src/
├── App.jsx              # Main application component
├── Login.jsx            # Authentication interface
├── UploadData.jsx       # Data upload functionality
├── AskQuestion.jsx      # Conversational query interface
├── Result.jsx           # Results display and visualization
├── UserSetting.jsx     # User preferences management
├── Sidebar.jsx          # Navigation sidebar
├── UserContext.jsx     # Global state management
└── assets/              # Static assets
```

## Core Functionality

### 1. Data Ingestion
- Upload structured time-series datasets (CSV/Excel)
- Automatic detection and normalization of temporal variables
- Data validation and preprocessing

### 2. Natural Language Querying
- Ask questions about trends, seasonality, and future projections
- Examples:
  - "What are the sales trends over the past 3 months?"
  - "Will inventory run low next week?"
  - "Show me seasonal patterns in customer bookings"

### 3. Intelligent Responses
- Clear, plain-English responses using LLM outputs
- Statistical confidence intervals
- Visual data representations

### 4. API Integration (Optional)
- Weather data integration
- Calendar events
- External data sources for enriched forecasts

## Development Status

### ✅ Completed
- Frontend UI/UX implementation
- User authentication flow
- Data upload interface
- Conversational query interface
- Results display system
- Responsive design with animations

### 🚧 In Progress
- Backend API development
- LLM integration
- Time-series analysis algorithms
- Database design and implementation

### 📋 Planned
- Backend-frontend integration
- Advanced forecasting models
- API data enrichment
- Production deployment
- User testing and validation

## Collaboration

This project is developed in collaboration with:
- **DataCruiser engineers** - Technical guidance and domain expertise
- **Real SME stakeholders** - Validation and feedback
- **UNSW supervisors** - Academic oversight and support

## Expected Deliverables

- ✅ User Experience storyboards and documentation
- ✅ Technical design diagrams
- 🚧 Full-stack functional web app prototype (UI + backend)
- 🚧 LLM integration with forecasting outputs
- 📋 Technical documentation
- 📋 Deployment and user instructions
- 📋 Final presentation/demo with SME feedback

## Contributing (Git commands)

### Initial setup
1. Clone the project (`git clone git@…/<your-org>/<project>.git`)
2. Create a feature branch if you dont have (`git checkout -b frontend/backend`)
3. Add changed file(s) (`git add <file>` or `git add .` for all files changed)
4. Commit your changes (`git commit -m 'Add some feature...'`)
5. Push to the branch (`git push origin frontend/backend`)
6. Open a Pull Request

### After main branch changed
1. Switch to the main branch and pull the latest (`git checkout main` and `git pull origin develop`)
2. Switch back to your branch (`git checkout frontend/backend`)
3. Merge updates from the main branch into your branch (`git merge main`)
4. Add changed file(s) (`git add <file>` or `git add .` for all files changed)
5. Commit your changes (`git commit -m 'Add some feature...'`)
6. Push to the branch (`git push origin frontend/backend`)
7. Open a Pull Request

## License

This project is developed as part of COMP9900 capstone project in collaboration with DataCruiser.

---

**Note**: This is an active development project. 
