from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from django.shortcuts import get_object_or_404
from .models import Course, Lesson, Module, ResearchPaper, LearnerProfile
from .serializers import CourseSerializer, CourseRequestSerializer, LessonSerializer
from .services.agents import IngestionAgent, RoadmapAgent, DeepThinkingAgent
import markdown

class CourseGenerationAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=CourseRequestSerializer,
        responses={201: CourseSerializer},
        summary="Generate a new course",
        description="""
        Triggers the AI agents to generate a full course based on the provided topic and the user's profile.
        
        **Process:**
        1. **Ingestion Agent**: Searches for relevant research papers.
        2. **Roadmap Agent**: Creates a 4-week curriculum structure.
        3. **Database**: Saves the course, modules, and lesson shells.
        
        **Required Parameters:**
        - `topic`: string (e.g., "Advanced Machine Learning")
        
        **Returns:**
        - The created Course object with empty lessons (content generated on demand).
        """
    )
    def post(self, request):
        serializer = CourseRequestSerializer(data=request.data)
        if serializer.is_valid():
            topic = serializer.validated_data['topic']
            user = request.user
            
            try:
                profile = user.learner_profile
            except LearnerProfile.DoesNotExist:
                return Response({"error": "Learner profile not found. Please setup profile first."}, status=status.HTTP_400_BAD_REQUEST)

            # 1. Ingestion
            ingestion_agent = IngestionAgent()
            resources = ingestion_agent.search_papers(topic)
            
            course = Course.objects.create(
                user=user,
                topic=topic,
                ingested_resources=resources
            )
            
            for res in resources:
                ResearchPaper.objects.create(
                    course=course,
                    title=res.get('title'),
                    authors=res.get('authors'),
                    abstract=res.get('abstract'),
                    url=res.get('url'),
                    publication_date=res.get('publication_date')
                )

            # 2. Roadmap
            roadmap_agent = RoadmapAgent()
            roadmap_data = roadmap_agent.generate({
                'topic': topic,
                'profile': profile,
                'resources': resources
            })
            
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
            
            return Response(CourseSerializer(course).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LessonDetailAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        responses={200: LessonSerializer},
        summary="Get or Generate Lesson Content",
        description="""
        Retrieves the content of a specific lesson. 
        
        **Deep Thinking Agent Trigger:**
        If the lesson content does not exist yet, this endpoint triggers the **Deep Thinking Agent** to:
        1. Analyze the lesson title and course topic.
        2. Consult the ingested research papers.
        3. Generate detailed Markdown content (including code and quizzes).
        4. Generate Python visualizations if applicable.
        
        **Returns:**
        - The Lesson object including the generated HTML content.
        """
    )
    def get(self, request, lesson_id):
        lesson = get_object_or_404(Lesson, id=lesson_id, module__course__user=request.user)
        
        if lesson.content and len(lesson.content) > 50:
             # Content exists, return it
             pass
        else:
            deep_thinking_agent = DeepThinkingAgent()
            course = lesson.module.course
            profile = course.user.learner_profile
            related_papers = course.research_papers.all()[:3]
            
            print(f"DEBUG: API triggering DeepThinkingAgent for lesson {lesson_id}")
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
            lesson.is_completed = True
            lesson.save()
            print(f"DEBUG: API saved content for lesson {lesson.id}")
            
        return Response(LessonSerializer(lesson).data)
