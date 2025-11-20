from django.contrib import admin
from .models import LearnerProfile, Course, Module, Lesson, ResearchPaper

@admin.register(LearnerProfile)
class LearnerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'experience_level')
    search_fields = ('user__username', 'role')

class ModuleInline(admin.StackedInline):
    model = Module
    extra = 0

class ResearchPaperInline(admin.StackedInline):
    model = ResearchPaper
    extra = 0

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('topic', 'user', 'created_at', 'get_progress')
    list_filter = ('created_at',)
    search_fields = ('topic', 'user__username')
    inlines = [ResearchPaperInline, ModuleInline]

    def get_progress(self, obj):
        return f"{obj.calculate_progress()}%"
    get_progress.short_description = 'Progress'

class LessonInline(admin.StackedInline):
    model = Lesson
    extra = 0

@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'week_number')
    list_filter = ('course',)
    inlines = [LessonInline]

@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ('title', 'module', 'order', 'is_completed', 'generated_at')
    list_filter = ('is_completed', 'module__course')
    search_fields = ('title',)

@admin.register(ResearchPaper)
class ResearchPaperAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'authors', 'publication_date')
    list_filter = ('course',)
