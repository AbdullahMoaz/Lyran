# Lyran AI

Lyran AI is a Django-based movie review generation system powered by a fine-tuned GPT-2 language model.

The system generates short movie reviews based on a movie title and description, providing users with AI-generated review content through a web-based interface.

## Features

- User Registration and Authentication
- User Profile Management
- AI-Powered Movie Review Generation
- Review History Storage
- Responsive User Interface
- Django Backend Architecture
- GPT-2 Language Model Integration

## Technology Stack

### Backend
- Python
- Django

### Frontend
- HTML
- CSS
- JavaScript

### AI & Machine Learning
- GPT-2
- Hugging Face Transformers
- PyTorch

### Database
- SQLite

## Installation

```bash
git clone https://github.com/AbdullahMoaz/Lyran.git
cd Lyran/ly

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt

python manage.py migrate
python manage.py runserver

## Project structure
ly/
├── ly/
├── lyran/
├── manage.py
├── requirements.txt
└── README.md

