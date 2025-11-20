# AI-Powered Learning Platform

A Django-based intelligent learning platform that generates personalized, month-long PhD-level courses using Google Gemini AI. The system ingests academic research, creates structured roadmaps, and generates comprehensive lessons with proper APA citations.

## 🌟 Features

- **Personalized Course Generation**: AI creates custom courses based on your professional profile, role, experience level, and qualifications
- **Research-Backed Content**: Automatically ingests recent academic papers (last 5 years) from Google Scholar
- **Interactive Q&A**: Ask questions about any lesson and get AI-powered explanations that can be added to your notes
- **APA 7th Edition Citations**: All lessons include proper in-text citations and reference lists
- **Progress Tracking**: Visual course dashboard with progress indicators
- **PDF Export**: Download complete courses with all lessons as PDF reports
- **REST API**: Full API with Swagger/OpenAPI documentation
- **Admin Interface**: Comprehensive Django admin for data management

## 🏗️ Architecture

The application follows **OOP and SOLID principles** with a clean separation of concerns:

- **Agents**: AI-powered services (Ingestion, Roadmap, DeepThinking)
- **Models**: Django ORM models for User, Profile, Course, Module, Lesson, ResearchPaper
- **Views**: Web and API views for user interaction
- **Services**: Reusable business logic (PDF generation, LLM client)

## 📋 Prerequisites

- Python 3.12+
- Google Gemini API Key ([Get one here](https://makersuite.google.com/app/apikey))
- Git

## 🚀 Installation & Setup

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd learning-application
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```bash
cp .env.example .env
```

Edit `.env` and add your Google API key:

```
GOOGLE_API_KEY=your_actual_api_key_here
```

### 5. Run Migrations

```bash
python manage.py migrate
```

### 6. Create Superuser (Admin)

```bash
python manage.py createsuperuser
```

Follow the prompts to create an admin account.

### 7. Run the Development Server

```bash
python manage.py runserver
```

The application will be available at `http://localhost:8000/`

## 📖 Usage Guide

### First-Time Setup

1. **Visit the application**: Navigate to `http://localhost:8000/`
2. **Create an account**: Register or log in
3. **Set up your profile**: Go to Profile and fill in:
   - Professional Role (e.g., "Software Engineer")
   - Experience Level (Junior, Mid-level, Senior, Expert)
   - Qualifications (e.g., "MSc Computer Science, 5 years industry experience")
   - Interests (topics you want to learn about)

### Generating a Course

1. **Request a course**: Click "Create Course" on the dashboard
2. **Enter a topic**: e.g., "Machine Learning for Healthcare"
3. **Wait for generation**: The system will:
   - Search for recent academic papers (last 5 years)
   - Generate a 4-week roadmap with daily lessons
   - Create a structured curriculum

### Learning from Lessons

1. **Navigate to a lesson**: Click on any lesson from the course dashboard
2. **Content generation**: First visit triggers AI content generation (cached for future visits)
3. **Ask questions**: Use the Q&A section at the bottom to ask about specific concepts
4. **Add explanations**: If an AI answer is helpful, add it to your lesson notes

### Exporting Your Course

1. **Download PDF**: Click "Export PDF" on the course dashboard
2. **Complete generation**: The system will generate any missing lesson content
3. **Get your report**: Download a comprehensive PDF with all lessons and references

## 🔧 API Documentation

Access the interactive API documentation at:

- **Swagger UI**: `http://localhost:8000/api/docs/`
- **ReDoc**: `http://localhost:8000/api/redoc/`

### Key Endpoints

- `POST /api/generate-course/`: Generate a new course
- `GET /api/lesson/{id}/`: Retrieve lesson content
- `POST /lesson/{id}/ask/`: Ask a question about a lesson
- `GET /course/{id}/export-pdf/`: Export course as PDF

## 🗂️ Project Structure

```
learning-application/
├── config/                 # Django settings
│   ├── settings.py
│   └── urls.py
├── course_generator/       # Main application
│   ├── models.py          # Data models
│   ├── views.py           # Web views
│   ├── api_views.py       # REST API views
│   ├── serializers.py     # API serializers
│   ├── admin.py           # Admin configuration
│   ├── services/          # Business logic
│   │   ├── agents.py      # AI agents
│   │   ├── gemini_client.py
│   │   ├── pdf_service.py
│   │   └── interfaces.py
│   └── templates/         # HTML templates
├── .env                   # Environment variables (not in git)
├── .env.example          # Example env file
├── requirements.txt      # Python dependencies
└── manage.py            # Django management script
```

## 🧪 Key Technologies

- **Backend**: Django 5.1.7
- **AI**: Google Gemini API (gemini-2.5-flash-preview-09-2025)
- **Research**: Google Scholar (via `scholarly` library)
- **PDF Generation**: xhtml2pdf (fallback from WeasyPrint)
- **API**: Django REST Framework + drf-spectacular
- **Frontend**: Tailwind CSS + HTMX

## 🔐 Security Notes

- Never commit your `.env` file
- Keep your `GOOGLE_API_KEY` secret
- Use strong passwords for admin accounts
- In production, set `DEBUG=False` in settings.py
- Configure `ALLOWED_HOSTS` for production deployment

## 🐛 Troubleshooting

### "No module named 'google.generativeai'"
```bash
pip install google-generativeai
```

### "429 Quota Exceeded" from Gemini API
- The system has built-in retry logic with exponential backoff
- Check your API quota at [Google AI Studio](https://makersuite.google.com/)

### Profile page syntax error
- Ensure the template has spaces around `==` in Django template tags
- Run: `python fix_profile_template.py` (if available)

### Matplotlib threading errors
- The system uses `matplotlib.use('Agg')` to prevent GUI issues
- If errors persist, restart the server

## 📝 Development

### Running Tests
```bash
python manage.py test
```

### Creating Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### Accessing Admin Panel
Navigate to `http://localhost:8000/admin/` and log in with your superuser credentials.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- Google Gemini API for AI capabilities
- Google Scholar for academic research access
- Django community for the excellent framework
