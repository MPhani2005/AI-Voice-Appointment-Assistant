# AI Voice Appointment Booking Assistant

An AI-powered voice appointment booking application built using Python, Streamlit, LangGraph, Ollama, Faster-Whisper, and SQLite.

## Project Overview

The AI Voice Appointment Booking Assistant allows users to book, manage, cancel, and reschedule appointments using a conversational voice interface or manual forms.

The application uses speech recognition and a locally hosted language model to understand appointment requests and extract relevant information.

## Features

- Voice-based appointment interaction
- Speech-to-text using Faster-Whisper
- Local AI processing using Ollama and Llama 3.2
- Appointment information extraction and validation
- Manual appointment booking
- Appointment cancellation and rescheduling
- SQLite database integration
- Booking ID generation
- OTP-based demo verification
- Admin dashboard
- Admin approval workflow
- Text-to-speech responses
- Automated tests

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Streamlit | User interface |
| Ollama | Local language model |
| Llama 3.2 | Natural language understanding |
| Faster-Whisper | Speech recognition |
| LangGraph | AI workflow orchestration |
| Pydantic | Data validation |
| SQLite | Database |
| Pytest | Testing |

## Project Structure

```text
AI_Voice_Appointment_Assistant/
├── ai/
│   └── appointment_agent.py
├── database/
│   └── db.py
├── security/
│   └── otp_service.py
├── tests/
│   ├── test_database.py
│   └── test_otp_service.py
├── voice/
│   ├── speech_to_text.py
│   └── text_to_speech.py
├── admin_auth.py
├── app.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd AI_Voice_Appointment_Assistant
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Install Ollama

Install Ollama and download the model:

```bash
ollama pull llama3.2:3b
```

Make sure Ollama is running before starting the application.

### 6. Configure environment variables

Create a `.env` file in the project root and configure the admin credentials required by the application:

```env
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your_strong_password
```

Do not upload your `.env` file to GitHub.

### 7. Run the application

```bash
python -m streamlit run app.py
```

The application will open in your browser.

## Running Tests

Run the test suite:

```bash
python -m pytest tests -v
```

## Security Notes

- OTP verification currently uses a local demo implementation.
- Demo OTP values are not sent through SMS.
- Configure strong admin credentials before running the application.
- This project is a portfolio/demo implementation and requires additional security hardening before production deployment.

## Future Improvements

- Real SMS OTP integration
- Stronger user identity verification
- Production-grade authentication and authorization
- Cloud database integration
- Appointment reminders
- Deployment to a cloud platform

## Author

Developed as an AI-powered appointment automation project using Python and open-source AI technologies.


## Application Screenshots

### 1. Home Page
![Home Page](screenshots/home.png)

### 2. Book Appointment
![Book Appointment](screenshots/booking.png)

### 3. Voice Assistant
![Voice Assistant](screenshots/voice-assistant.png)

### 4. Manage Appointment
![Manage Appointment](screenshots/manage-appointment.png)

### 5. Admin Dashboard
![Admin Dashboard](screenshots/admin-dashboard.png)
