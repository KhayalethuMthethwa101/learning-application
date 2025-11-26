import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from .models import LearnerProfile, Course, Module, Lesson, ResearchPaper
from .services.agents import IngestionAgent, RoadmapAgent, DeepThinkingAgent
from .services.pdf_service import PDFService
import markdown

@login_required
def profile_setup(request):
    logging.info("Entered profile_setup for user %s", request.user.id)
    profile, created = LearnerProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        profile.role = request.POST.get('role')
        profile.experience_level = request.POST.get('experience_level')
        profile.qualifications = request.POST.get('qualifications')
        profile.interests = request.POST.get('interests')
        profile.save()
        messages.success(request, "Profile updated successfully!")
        return redirect('course_dashboard')

    return render(request, 'course_generator/profile_setup.html', {
        'profile': profile,
        'experience_levels': LearnerProfile.EXPERIENCE_LEVELS
    })

@login_required
def course_list(request):
    logging.info("Fetching course list for user %s", request.user.id)
    courses = Course.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'course_generator/course_list.html', {'courses': courses})

@login_required
def course_dashboard(request):
    logging.info("Rendering dashboard for user %s with course_id=%s", request.user.id, request.GET.get('course_id'))
    # Show selected course if 'course_id' is provided, otherwise fallback to latest
    course_id = request.GET.get('course_id')
    if course_id:
        active_course = get_object_or_404(Course, id=course_id, user=request.user)
    else:
        active_course = Course.objects.filter(user=request.user).order_by('-created_at').first()
    logging.debug("Active course: %s", active_course.id if active_course else "None")
    return render(request, 'course_generator/dashboard.html', {'active_course': active_course})

@login_required
def request_course(request):
    logging.info("Request to generate course received from user %s", request.user.id)
    if request.method == 'POST':
        topic = request.POST.get('topic')
        user = request.user
        logging.debug("Topic: %s", topic)

        try:
            profile = user.learner_profile
        except LearnerProfile.DoesNotExist:
            messages.error(request, "Please complete your profile first.")
            logging.warning("User %s missing profile", request.user.id)
            return redirect('profile_setup')

        # 1. Ingestion Agent
        ingestion_agent = IngestionAgent()
        resources = ingestion_agent.search_papers(topic)
        logging.debug("Ingestion returned %d resources", len(resources))

        # Create Course
        course = Course.objects.create(
            user=user,
            topic=topic,
            ingested_resources=resources
        )
        logging.info("Created course %s for user %s", course.id, user.id)

        # Save Research Papers
        for res in resources:
            ResearchPaper.objects.create(
                course=course,
                title=res.get('title'),
                authors=res.get('authors'),
                abstract=res.get('abstract'),
                url=res.get('url'),
                publication_date=res.get('publication_date')
            )
        logging.debug("Saved research papers for course %s", course.id)

        # 2. Roadmap Agent
        roadmap_agent = RoadmapAgent()
        roadmap_data = roadmap_agent.generate({
            'topic': topic,
            'profile': profile,
            'resources': resources
        })
        logging.debug("Roadmap generated with %d weeks", len(roadmap_data.get('weeks', [])))

        # Save Modules and Lessons
        for week in roadmap_data.get('weeks', []):
            module = Module.objects.create(
                course=course,
                week_number=week.get('week_number'),
                title=week.get('title'),
                description=week.get('description')
            )
            logging.info("Created module %s for week %s", module.id, week.get('week_number'))

            for lesson_data in week.get('lessons', []):
                lesson = Lesson.objects.create(
                    module=module,
                    title=lesson_data.get('title'),
                    order=lesson_data.get('order')
                )
                logging.info("Created lesson %s in module %s", lesson.id, module.id)

        messages.success(request, f"Course '{topic}' generated successfully!")
        return redirect('course_dashboard')

    return redirect('course_dashboard')

@login_required
def lesson_detail(request, lesson_id):
    logging.info("Fetching lesson %s for user %s", lesson_id, request.user.id)
    lesson = get_object_or_404(Lesson, id=lesson_id, module__course__user=request.user)

    if lesson.content and len(lesson.content) > 50:
        logging.debug("Lesson content already present, length %d", len(lesson.content))
        # Content already exists, just return it
        pass
    else:
        logging.info("Generating content for lesson %s via DeepThinkingAgent", lesson_id)
        deep_thinking_agent = DeepThinkingAgent()
        course = lesson.module.course
        profile = course.user.learner_profile
        related_papers = course.research_papers.all()[:3]
        logging.debug("Triggering DeepThinkingAgent for lesson %s", lesson_id)
        content_md = deep_thinking_agent.generate({
            'lesson_title': lesson.title,
            'course_topic': course.topic,
            'profile': profile,
            'related_papers': related_papers
        })
        logging.debug("Converting Markdown to HTML for lesson %s", lesson_id)
        html_content = markdown.markdown(
            content_md,
            extensions=['fenced_code', 'codehilite', 'tables', 'nl2br', 'sane_lists']
        )
        lesson.content = html_content
        lesson.is_completed = True
        lesson.save()
        logging.info("Lesson %s content saved", lesson_id)

    return render(request, 'course_generator/lesson.html', {'lesson': lesson})

@login_required
def export_course_pdf(request, course_id):
    logging.info("Export PDF requested for course %s by user %s", course_id, request.user.id)
    course = get_object_or_404(Course, id=course_id, user=request.user)
    deep_thinking_agent = DeepThinkingAgent()
    profile = course.user.learner_profile
    related_papers = course.research_papers.all()[:3]
    logging.debug("Checking for missing lesson content before PDF export...")
    for module in course.modules.all():
        for lesson in module.lessons.all():
            if not lesson.content or len(lesson.content) < 50:
                logging.debug("Generating content for PDF - Lesson: %s", lesson.title)
                try:
                    content_md = deep_thinking_agent.generate({
                        'lesson_title': lesson.title,
                        'course_topic': course.topic,
                        'profile': profile,
                        'related_papers': related_papers
                    })
                    html_content = markdown.markdown(
                        content_md,
                        extensions=['fenced_code', 'codehilite', 'tables', 'nl2br', 'sane_lists']
                    )
                    lesson.content = html_content
                    lesson.is_completed = True
                    lesson.save()
                    logging.info("Lesson %s content generated and saved for PDF", lesson.id)
                except Exception as e:
                    logging.error("Failed to generate content for lesson %s: %s", lesson.id, e)
                    lesson.content = "<p>Error generating content for this lesson.</p>"
                    lesson.save()
    pdf_service = PDFService()
    pdf_content = pdf_service.generate_course_pdf(course)
    response = HttpResponse(pdf_content, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{course.topic.replace(" ", "_")}_Report.pdf"'
    logging.info("PDF generated for course %s", course.id)
    return response

@login_required
def ask_lesson_question(request, lesson_id):
    logging.info("User %s asked a question for lesson %s", request.user.id, lesson_id)
    if request.method == 'POST':
        question = request.POST.get('question')
        lesson = get_object_or_404(Lesson, id=lesson_id, module__course__user=request.user)
        agent = DeepThinkingAgent()
        context = {
            'lesson_title': lesson.title,
            'course_topic': lesson.module.course.topic,
            'profile': lesson.module.course.user.learner_profile,
            'related_papers': lesson.module.course.research_papers.all()[:3]
        }
        prompt = f"""
        Act as an expert tutor. The student is asking a question about the lesson \"{lesson.title}\" in the course \"{context['course_topic']}\".
        Student Question: \"{question}\"
        
        Provide a clear, concise, and helpful answer. 
        If the answer is technical, include a code snippet.
        """
        answer = agent.llm_client.generate_text(prompt)
        logging.debug("Generated answer for lesson %s", lesson_id)
        return render(request, 'course_generator/partials/qa_response.html', {'answer': answer, 'question': question, 'lesson': lesson})
    logging.warning("Invalid request method for ask_lesson_question: %s", request.method)
    return HttpResponse(status=400)

@login_required
def append_explanation(request, lesson_id):
    logging.info("User %s appending explanation to lesson %s", request.user.id, lesson_id)
    if request.method == 'POST':
        lesson = get_object_or_404(Lesson, id=lesson_id, module__course__user=request.user)
        explanation = request.POST.get('explanation')
        question = request.POST.get('question')
        if explanation:
            new_content = f"""
            <div class=\"mt-8 p-4 bg-indigo-50 rounded-lg border border-indigo-100\">
                <h3 class=\"text-lg font-semibold text-indigo-900 mb-2\">Q: {question}</h3>
                <div class=\"prose prose-indigo\">{markdown.markdown(explanation)}</div>
            </div>
            """
            lesson.content += new_content
            lesson.save()
            logging.debug("Explanation appended to lesson %s", lesson_id)
            return HttpResponse('<span class=\"text-green-600 font-medium\">Explanation added to lesson!</span>')
    logging.warning("Invalid request or missing explanation for append_explanation on lesson %s", lesson_id)
    return HttpResponse(status=400)

