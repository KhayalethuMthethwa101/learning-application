from rest_framework import serializers
from .models import LearnerProfile, Course, Module, Lesson, ResearchPaper

class LearnerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = LearnerProfile
        fields = ['role', 'experience_level', 'qualifications', 'interests']

class ResearchPaperSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResearchPaper
        fields = ['title', 'authors', 'abstract', 'url', 'publication_date']

class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = ['id', 'title', 'order', 'is_completed', 'content', 'generated_at']

class ModuleSerializer(serializers.ModelSerializer):
    lessons = LessonSerializer(many=True, read_only=True)

    class Meta:
        model = Module
        fields = ['week_number', 'title', 'description', 'lessons']

class CourseSerializer(serializers.ModelSerializer):
    modules = ModuleSerializer(many=True, read_only=True)
    research_papers = ResearchPaperSerializer(many=True, read_only=True)
    progress = serializers.IntegerField(source='calculate_progress', read_only=True)

    class Meta:
        model = Course
        fields = ['id', 'topic', 'created_at', 'progress', 'modules', 'research_papers']

class CourseRequestSerializer(serializers.Serializer):
    topic = serializers.CharField(required=True, help_text="The topic you want to learn about.")
