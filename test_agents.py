import os
import django
from django.conf import settings
from dotenv import load_dotenv

# Setup Django environment
load_dotenv()
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from course_generator.services.agents import IngestionAgent, RoadmapAgent
from course_generator.models import LearnerProfile

def test_agents():
    print("Testing IngestionAgent...")
    agent = IngestionAgent()
    topic = "Introduction to Python"
    try:
        resources = agent.search_papers(topic)
        print(f"Found {len(resources)} resources.")
        for r in resources:
            print(f" - {r.get('title', 'No Title')}")
    except Exception as e:
        print(f"IngestionAgent failed: {e}")
        resources = []

    print("\nTesting RoadmapAgent...")
    roadmap_agent = RoadmapAgent()
    # Mock profile
    class MockProfile:
        role = "Student"
        experience_level = "Beginner"
    
    profile = MockProfile()
    
    try:
        roadmap_data = roadmap_agent.generate({
            'topic': topic,
            'profile': profile,
            'resources': resources
        })
        print("Roadmap generated.")
        print(roadmap_data)
    except Exception as e:
        print(f"RoadmapAgent failed: {e}")

if __name__ == "__main__":
    test_agents()
