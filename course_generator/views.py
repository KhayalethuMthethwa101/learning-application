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
    courses = Course.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'course_generator/course_list.html', {'courses': courses})

@login_required
def course_dashboard(request):
    # For MVP, we'll just show the latest course
    active_course = Course.objects.filter(user=request.user).order_by('-created_at').first()
    return render(request, 'course_generator/dashboard.html', {'active_course': active_course})

@login_required
def request_course(request):
    if request.method == 'POST':
        topic = request.POST.get('topic')
        user = request.user
        
        try:
            profile = user.learner_profile
        except LearnerProfile.DoesNotExist:
            messages.error(request, "Please complete your profile first.")
            return redirect('profile_setup')

        # 1. Ingestion Agent
        ingestion_agent = IngestionAgent()
        resources = ingestion_agent.search_papers(topic)
        
        # Create Course
        course = Course.objects.create(
            user=user,
            topic=topic,
            ingested_resources=resources
        )
        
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

        # 2. Roadmap Agent
        roadmap_agent = RoadmapAgent()
        roadmap_data = roadmap_agent.generate({
            'topic': topic,
            'profile': profile,
            'resources': resources
        })
        
        # Save Modules and Lessons
        for week in roadmap_data.get('weeks', []):
            module = Module.objects.create(
                course=course,
                week_number=week.get('week_number'),
                title=week.get('title'),
                description=week.get('description')
            )
            
            for lesson_data in week.get('lessons', []):
                Lesson.objects.create(
                    module=module,
                    title=lesson_data.get('title'),
                    order=lesson_data.get('order')
                )
                
        messages.success(request, f"Course '{topic}' generated successfully!")
        return redirect('course_dashboard')
    
    return redirect('course_dashboard')

@login_required
def lesson_detail(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id, module__course__user=request.user)
    
    if lesson.content and len(lesson.content) > 50:
        # Content already exists, just return it
        pass
    else:
        # 3. Deep Thinking Agent (Just-in-Time Generation)
        deep_thinking_agent = DeepThinkingAgent()
        
        # Gather context
        course = lesson.module.course
        profile = course.user.learner_profile
        related_papers = course.research_papers.all()[:3] # Limit context for now
        
        print(f"DEBUG: Triggering DeepThinkingAgent for lesson {lesson_id}")
        content_md = deep_thinking_agent.generate({
            'lesson_title': lesson.title,
            'course_topic': course.topic,
            'profile': profile,
            'related_papers': related_papers
        })
        
        print("DEBUG: Converting Markdown to HTML")
        html_content = markdown.markdown(
            content_md, 
            extensions=['fenced_code', 'codehilite', 'tables', 'nl2br', 'sane_lists']
        )
        
        lesson.content = html_content
        lesson.is_completed = True # Mark as viewed/completed
        lesson.save()
        print("DEBUG: Lesson content saved to DB")
        
    return render(request, 'course_generator/lesson.html', {'lesson': lesson})

@login_required
def export_course_pdf(request, course_id):
    course = get_object_or_404(Course, id=course_id, user=request.user)
    
    # Ensure all lessons have content before generating PDF
    deep_thinking_agent = DeepThinkingAgent()
    profile = course.user.learner_profile
    related_papers = course.research_papers.all()[:3]
    
    print("DEBUG: Checking for missing lesson content before PDF export...")
    for module in course.modules.all():
        for lesson in module.lessons.all():
            if not lesson.content or len(lesson.content) < 50:
                print(f"DEBUG: Generating content for PDF - Lesson: {lesson.title}")
                try:
                    content_md = deep_thinking_agent.generate({
                        'lesson_title': lesson.title,
                        'course_topic': course.topic,
                        'profile': profile,
                        'related_papers': related_papers
                    })
                    
                    # Convert to HTML
                    html_content = markdown.markdown(
                        content_md, 
                        extensions=['fenced_code', 'codehilite', 'tables', 'nl2br', 'sane_lists']
                    )
                    
                    lesson.content = html_content
                    lesson.is_completed = True
                    lesson.save()
                except Exception as e:
                    print(f"ERROR: Failed to generate content for lesson {lesson.id}: {e}")
                    lesson.content = "<p>Error generating content for this lesson.</p>"
                    lesson.save()

    pdf_service = PDFService()
    pdf_content = pdf_service.generate_course_pdf(course)
    
    response = HttpResponse(pdf_content, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{course.topic.replace(" ", "_")}_Report.pdf"'
    return response

@login_required
def ask_lesson_question(request, lesson_id):
    if request.method == 'POST':
        question = request.POST.get('question')
        lesson = get_object_or_404(Lesson, id=lesson_id, module__course__user=request.user)
        
        # Simple agent call (could be moved to a service)
        agent = DeepThinkingAgent()
        context = {
            'lesson_title': lesson.title,
            'course_topic': lesson.module.course.topic,
            'profile': lesson.module.course.user.learner_profile,
            'related_papers': lesson.module.course.research_papers.all()[:3]
        }
        
        # We'll reuse the agent but with a specific Q&A prompt
        prompt = f"""
        Act as an expert tutor. The student is asking a question about the lesson "{lesson.title}" in the course "{context['course_topic']}".
        Student Question: "{question}"
        
        Provide a clear, concise, and helpful answer. 
        If the answer is technical, include a code snippet.
        """
        
        answer = agent.llm_client.generate_text(prompt)
        
        # Return HTML fragment for HTMX
        return render(request, 'course_generator/partials/qa_response.html', {'answer': answer, 'question': question, 'lesson': lesson})
    
    return HttpResponse(status=400)

@login_required
def append_explanation(request, lesson_id):
    if request.method == 'POST':
        lesson = get_object_or_404(Lesson, id=lesson_id, module__course__user=request.user)
        explanation = request.POST.get('explanation')
        question = request.POST.get('question')
        
        if explanation:
            # Append to lesson content
            new_content = f"""
            <div class="mt-8 p-4 bg-indigo-50 rounded-lg border border-indigo-100">
                <h3 class="text-lg font-semibold text-indigo-900 mb-2">Q: {question}</h3>
                <div class="prose prose-indigo">
                    {markdown.markdown(explanation)}
                </div>
            </div>
            """
            lesson.content += new_content
            lesson.save()
            return HttpResponse('<span class="text-green-600 font-medium">Explanation added to lesson!</span>')
            
    return HttpResponse(status=400)
