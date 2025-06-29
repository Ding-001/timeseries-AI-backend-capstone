# React + Vite Login App

[![Open in Visual Studio Code](https://classroom.github.com/assets/open-in-vscode-2e0aaae1b6195c2367325f4f02e2d04e9abb55f0b24a779b69b11b9e10269abc.svg)](https://classroom.github.com/online_ide?assignment_repo_id=19724772&assignment_repo_type=AssignmentRepo)

This is a React login application built with Vite, featuring user authentication, data upload functionality, and a modern UI with Tailwind CSS.

## Features

- User login and registration system
- Data upload with CSV support
- Question asking interface
- User settings management
- Responsive sidebar navigation
- Modern UI with Tailwind CSS

## Tech Stack

- React + Vite
- Tailwind CSS
- React Router
- Papa Parse (for CSV handling)
- React Icons

## Getting Started

1. Clone the repository
2. Install dependencies: `npm install`
3. Start the development server: `npm run dev`

## Project Structure

- `src/Login.jsx` - Login and registration functionality
- `src/UploadData.jsx` - Data upload interface
- `src/AskQuestion.jsx` - Question asking interface
- `src/UserSetting.jsx` - User settings management
- `src/Sidebar.jsx` - Navigation sidebar
- `src/Result.jsx` - Results display

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Babel](https://babeljs.io/) for Fast Refresh
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/) for Fast Refresh

## Expanding the ESLint configuration

If you are developing a production application, we recommend using TypeScript with type-aware lint rules enabled. Check out the [TS template](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts) for information on how to integrate TypeScript and [`typescript-eslint`](https://typescript-eslint.io) in your project.
