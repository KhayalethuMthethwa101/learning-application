import json
import logging
from typing import List, Dict, Any
from scholarly import scholarly
import matplotlib
matplotlib.use('Agg')  # Fix for "main thread is not in main loop" error
import matplotlib.pyplot as plt
import seaborn as sns
import io
import base64
from datetime import datetime
from .interfaces import ResearchProvider, ContentGenerator, LLMClient
from .gemini_client import GeminiClient

# Configure module-level logger
logger = logging.getLogger(__name__)

class BaseAgent:
    def __init__(self, llm_client: LLMClient = None):
        self.llm_client = llm_client or GeminiClient()

class IngestionAgent(BaseAgent, ResearchProvider):
    def search_papers(self, topic: str, limit: int = 5) -> List[Dict[str, str]]:
        logger.info("IngestionAgent.search_papers called with topic=%s, limit=%s", topic, limit)
        results = []
        current_year = datetime.now().year
        cutoff_year = current_year - 5
        try:
            search_query = scholarly.search_pubs(f"{topic} after:{cutoff_year}")
            max_scan = 20
            scanned = 0
            while len(results) < limit and scanned < max_scan:
                try:
                    pub = next(search_query)
                    scanned += 1
                    pub_year = pub.get('bib', {}).get('pub_year', '0')
                    try:
                        pub_year_int = int(pub_year)
                    except ValueError:
                        pub_year_int = 0
                    if pub_year_int >= cutoff_year:
                        results.append({
                            'title': pub.get('bib', {}).get('title', 'Unknown Title'),
                            'authors': ', '.join(pub.get('bib', {}).get('author', [])),
                            'abstract': pub.get('bib', {}).get('abstract', 'No abstract available.'),
                            'url': pub.get('pub_url', ''),
                            'publication_date': str(pub_year)
                        })
                except StopIteration:
                    break
        except Exception as e:
            logger.error("Error during scholarly search: %s", e)
            return self._fallback_search(topic, limit)
        if len(results) < limit:
            remaining = limit - len(results)
            logger.warning("Only found %d recent papers via Scholar. Generating %d via LLM.", len(results), remaining)
            fallback_results = self._fallback_search(topic, remaining)
            results.extend(fallback_results)
        logger.info("IngestionAgent.search_papers returning %d results", len(results))
        return results

    def _fallback_search(self, topic: str, limit: int) -> List[Dict[str, str]]:
        logger.info("IngestionAgent._fallback_search called with topic=%s, limit=%s", topic, limit)
        current_year = datetime.now().year
        cutoff_year = current_year - 5
        prompt = f"""
        Act as a research engine. Identify {limit} high-quality academic resources or papers for the topic: '{topic}'.
        CRITICAL: Only include papers published in or after {cutoff_year}.
        Return a JSON list of objects with keys: title, authors, abstract, url, publication_date.
        """
        try:
            return self.llm_client.generate_json(prompt)
        except Exception as e:
            logger.error("Fallback search failed: %s", e)
            return []

class RoadmapAgent(BaseAgent, ContentGenerator):
    def generate(self, context: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("RoadmapAgent.generate called with context keys=%s", list(context.keys()))
        topic = context.get('topic')
        profile = context.get('profile')
        resources = context.get('resources', [])
        resource_context = "\n".join([f"- {r['title']} by {r['authors']}" for r in resources])
        prompt = f"""
        Act as a Senior Curriculum Designer. Create a 4-week course roadmap for a '{profile.role}' with '{profile.experience_level}' experience.
        Topic: {topic}
        Incorporate insights from these resources where relevant:
        {resource_context}
        Return a JSON object with this structure:
        {{
            "weeks": [
                {{"week_number": 1, "title": "Week Title", "description": "Overview", "lessons": [{{"order": 1, "title": "Lesson Title"}}]}}
            ]
        }}
        """
        try:
            result = self.llm_client.generate_json(prompt)
            logger.info("RoadmapAgent.generate succeeded")
            return result
        except Exception as e:
            logger.error("RoadmapAgent.generate failed: %s", e)
            return {}

class DeepThinkingAgent(BaseAgent, ContentGenerator):
    def generate(self, context: Dict[str, Any]) -> str:
        logger.info("DeepThinkingAgent.generate called with context keys=%s", list(context.keys()))
        lesson_title = context.get('lesson_title')
        course_topic = context.get('course_topic')
        profile = context.get('profile')
        related_papers = context.get('related_papers', [])
        papers_context = "\n".join([
            f"Paper: {p.title}\nAuthors: {p.authors}\nYear: {p.publication_date}\nAbstract: {p.abstract}" for p in related_papers
        ])
        role = getattr(profile, 'role', 'PhD-level professional')
        experience = getattr(profile, 'experience_level', 'Beginner')
        qualifications = getattr(profile, 'qualifications', 'advanced degree')
        prompt = f"""
        Act as an Expert Tutor for a {experience} {role} with the following qualifications: {qualifications}.
        Topic: {course_topic}
        Lesson: {lesson_title}
        Use the following research papers as your primary sources:
        {papers_context}
        Generate a comprehensive, PhD-level lesson in Markdown format.
        CRITICAL REQUIREMENTS:
        1. Use APA 7th Edition citation style throughout.
        2. Structure your lesson with Introduction, Deep dive, Code snippets, Real-world application, Critical analysis, Check for Understanding.
        3. Include Python plot code blocks labeled ```python:plot if needed.
        4. Cite papers throughout.
        5. End with References section.
        """
        try:
            raw_content = self.llm_client.generate_text(prompt)
            logger.debug("Raw content generated (first 200 chars): %s", raw_content[:200])
            processed = self._process_content(raw_content)
            logger.info("DeepThinkingAgent.generate succeeded")
            return processed
        except Exception as e:
            logger.error("DeepThinkingAgent.generate failed: %s", e)
            return "Error generating content. Please try again."

    def _process_content(self, content: str) -> str:
        logger.debug("Processing content for plot blocks")
        import re
        def replace_plot(match):
            code = match.group(1)
            try:
                local_scope = {'plt': plt, 'sns': sns}
                exec(code, {}, local_scope)
                buf = io.BytesIO()
                plt.savefig(buf, format='png')
                plt.close()
                buf.seek(0)
                img_str = base64.b64encode(buf.read()).decode('utf-8')
                return f"![Generated Plot](data:image/png;base64,{img_str})"
            except Exception as e:
                logger.error("Plot generation error: %s", e)
                return f"```python\n# Error generating plot: {e}\n{code}\n```"
        return re.sub(r'```python:plot\n(.*?)\n```', replace_plot, content, flags=re.DOTALL)
