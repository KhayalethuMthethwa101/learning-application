import os
from dotenv import load_dotenv
from course_generator.services.agents import IngestionAgent, DeepThinkingAgent

load_dotenv()

def test_ingestion(topic='machine learning', limit=2):
    print(f"Starting ingestion test for topic: {topic}")
    try:
        agent = IngestionAgent()
        print("IngestionAgent initialized. Searching papers...")
        papers = agent.search_papers(topic, limit=limit)
        print('IngestionAgent returned papers:')
        for p in papers:
            print(f"- {p.get('title')} ({p.get('publication_date')})")
    except Exception as e:
        print(f"IngestionAgent failed: {e}")

def test_deep_thinking():
    print("\nStarting DeepThinkingAgent test...")
    try:
        agent = DeepThinkingAgent()
        # Mock profile object with required attributes
        class MockProfile:
            role = 'Student'
            experience_level = 'Beginner'
            qualifications = 'None'
        context = {
            'lesson_title': 'Introduction to AI',
            'course_topic': 'Artificial Intelligence',
            'profile': MockProfile(),
            'related_papers': []
        }
        print("Generating content...")
        content = agent.generate(context)
        print('DeepThinkingAgent generated content (first 200 chars):')
        print(content[:200])
    except Exception as e:
        print(f"DeepThinkingAgent failed: {e}")

if __name__ == '__main__':
    # test_ingestion()
    test_deep_thinking()
