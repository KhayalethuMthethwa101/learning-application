import json
from typing import List, Dict, Any
from scholarly import scholarly
import matplotlib
matplotlib.use('Agg') # Fix for "main thread is not in main loop" error
import matplotlib.pyplot as plt
import seaborn as sns
import io
import base64
from datetime import datetime
from .interfaces import ResearchProvider, ContentGenerator, LLMClient
from .gemini_client import GeminiClient

class BaseAgent:
    def __init__(self, llm_client: LLMClient = None):
        self.llm_client = llm_client or GeminiClient()

class IngestionAgent(BaseAgent, ResearchProvider):
    def search_papers(self, topic: str, limit: int = 5) -> List[Dict[str, str]]:
        results = []
        current_year = datetime.now().year
        cutoff_year = current_year - 5
        
        try:
            # Append "since {year}" to query to help, though we filter manually too
            search_query = scholarly.search_pubs(f"{topic} after:{cutoff_year}")
            
            # We might need to scan more to find enough recent ones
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
            print(f"Error searching papers: {e}")
            # Fallback to LLM simulation if scholarly fails or is blocked
            return self._fallback_search(topic, limit)
            
        # If we didn't find enough via scholarly, fill the rest with LLM
        if len(results) < limit:
            remaining = limit - len(results)
            print(f"Only found {len(results)} recent papers via Scholar. Generating {remaining} via LLM.")
            fallback_results = self._fallback_search(topic, remaining)
            results.extend(fallback_results)
            
        return results

    def _fallback_search(self, topic: str, limit: int) -> List[Dict[str, str]]:
        current_year = datetime.now().year
        cutoff_year = current_year - 5
        prompt = f"""
        Act as a research engine. Identify {limit} high-quality academic resources or papers for the topic: '{topic}'.
        CRITICAL: Only include papers published in or after {cutoff_year}.
        Return a JSON list of objects with keys: title, authors, abstract, url, publication_date.
        """
        return self.llm_client.generate_json(prompt)

class RoadmapAgent(BaseAgent, ContentGenerator):
    def generate(self, context: Dict[str, Any]) -> Dict[str, Any]:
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
                {{
                    "week_number": 1,
                    "title": "Week Title",
                    "description": "Overview",
                    "lessons": [
                        {{ "order": 1, "title": "Lesson Title" }},
                        ...
                    ]
                }},
                ...
            ]
        }}
        """
        return self.llm_client.generate_json(prompt)

class DeepThinkingAgent(BaseAgent, ContentGenerator):
    def generate(self, context: Dict[str, Any]) -> str:
        lesson_title = context.get('lesson_title')
        course_topic = context.get('course_topic')
        profile = context.get('profile')
        related_papers = context.get('related_papers', [])
        
        # Build papers context with APA citation info
        papers_context = "\n".join([
            f"Paper: {p.title}\nAuthors: {p.authors}\nYear: {p.publication_date}\nAbstract: {p.abstract}" 
            for p in related_papers
        ])
        
        # Get user profile details
        role = profile.role if profile.role else "PhD-level professional"
        experience = profile.get_experience_level_display() if hasattr(profile, 'get_experience_level_display') else profile.experience_level
        qualifications = profile.qualifications if profile.qualifications else "advanced degree"
        
        prompt = f"""
        Act as an Expert Tutor for a {experience} {role} with the following qualifications: {qualifications}.
        
        Topic: {course_topic}
        Lesson: {lesson_title}
        
        Use the following research papers as your primary sources:
        {papers_context}
        
        Generate a comprehensive, PhD-level lesson in Markdown format. The content should be tailored to someone with {experience} experience in {role}.
        
        CRITICAL REQUIREMENTS:
        1. Use APA 7th Edition citation style throughout:
           - In-text citations: (Author, Year) or Author (Year)
           - For multiple authors: (Author1 & Author2, Year) or (Author1 et al., Year) for 3+ authors
           - Include a "References" section at the end with full APA 7th edition citations
        
        2. Structure your lesson with:
           - Introduction (with learning objectives)
           - Deep dive explanation with academic rigor
           - Advanced code snippets (if technical) with detailed comments
           - Real-world application relevant to {role}
           - Critical analysis and current debates in the field
           - A 'Check for Understanding' section with challenging questions
        
        3. If a data visualization would enhance understanding, include a Python code block labeled '```python:plot' using matplotlib/seaborn.
        
        4. Cite the provided research papers throughout the lesson using APA 7th edition in-text citations.
        
        5. End with a properly formatted "References" section listing all cited works in APA 7th edition format.
        """
        
        print(f"DEBUG: Generating content for lesson: {lesson_title}")
        print(f"DEBUG: Profile - Role: {role}, Experience: {experience}, Qualifications: {qualifications[:50]}...")
        
        try:
            content = self.llm_client.generate_text(prompt)
            print(f"DEBUG: Raw content generated (first 100 chars): {content[:100]}...")
            processed_content = self._process_content(content)
            print("DEBUG: Content processed successfully.")
            return processed_content
        except Exception as e:
            print(f"ERROR in DeepThinkingAgent: {e}")
            return "Error generating content. Please try again."

    def _process_content(self, content: str) -> str:
        # Here we could parse for ```python:plot blocks, execute them, and replace with image tags.
        # For MVP, we will just leave the code block or implement a simple executor if time permits.
        # Let's implement a simple executor for the 'plot' blocks.
        import re
        
        def replace_plot(match):
            code = match.group(1)
            try:
                # Execute code in a safe-ish scope
                local_scope = {'plt': plt, 'sns': sns}
                exec(code, {}, local_scope)
                
                buf = io.BytesIO()
                plt.savefig(buf, format='png')
                plt.close()
                buf.seek(0)
                img_str = base64.b64encode(buf.read()).decode('utf-8')
                return f"![Generated Plot](data:image/png;base64,{img_str})"
            except Exception as e:
                return f"```python\n# Error generating plot: {e}\n{code}\n```"

        return re.sub(r'```python:plot\n(.*?)\n```', replace_plot, content, flags=re.DOTALL)
