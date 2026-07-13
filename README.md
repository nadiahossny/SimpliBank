# SimpliBank — Software Quality Assurance & Testing Suite

SimpliBank is a full-stack, simulated online banking platform developed as a controlled environment for a comprehensive software testing suite. The system exposes core banking mechanics—registration, authentication, deposits, withdrawals, and inter-account transfers—and is rigorously validated across five professional testing disciplines.

## 🌐 Deployment

Live demo: [https://auraleaf.vercel.app/](https://simplibank.onrender.com/)

## 🏗️ System Architecture

The project is structured around a clear separation of concerns, ensuring that banking logic, API routing, and the user interface remain modular and highly testable.

| Layer | Component | Description |
| :--- | :--- | :--- |
| **Core Logic** | `simplibank.py` | The absolute source of truth for the system. Manages `Account` state, transaction histories, and `UserAuth` (including SHA-256 hashing, session tokens, and brute-force lockouts). |
| **API/Server** | `app.py` | A Flask-based REST API that securely interfaces between the frontend and the core logic. Implements business rules such as a 0.1% dynamic transfer fee. |
| **Client** | `index.html` / `app.js` | A single-page application (SPA) with zero client-side banking logic. All actions are strictly validated against the Python backend. |

## 🚀 Getting Started

### Prerequisites
Ensure you have Python 3 installed, then install the required dependencies:
```bash
pip install flask pytest
