import re
import requests
from bs4 import BeautifulSoup
from ddgs import DDGS
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import time
import tiktoken
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib3

# Suppress SSL warnings globally
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configuration Constants
STATE_LANGUAGE_MAPPING = {
    # Hindi heartland states
    "Uttar Pradesh": {"primary": "hindi", "script": "devanagari", "domains": ["jagran.com", "amar-ujala.com", "patrika.com", "livehindustan.com"]},
    "Bihar": {"primary": "hindi", "script": "devanagari", "domains": ["prabhatkhabar.com", "jagran.com", "dainikbhaskar.com"]},
    "Madhya Pradesh": {"primary": "hindi", "script": "devanagari", "domains": ["patrika.com", "naidunia.com", "dainikbhaskar.com"]},
    "Rajasthan": {"primary": "hindi", "script": "devanagari", "domains": ["patrika.com", "rajasthanpatrika.com", "dainikbhaskar.com"]},
    "Haryana": {"primary": "hindi", "script": "devanagari", "domains": ["amar-ujala.com", "jagran.com", "tribuneindia.com"]},
    "Jharkhand": {"primary": "hindi", "script": "devanagari", "domains": ["prabhatkhabar.com", "jagran.com"]},
    "Chhattisgarh": {"primary": "hindi", "script": "devanagari", "domains": ["naidunia.com", "dainikbhaskar.com"]},
    "Himachal Pradesh": {"primary": "hindi", "script": "devanagari", "domains": ["divyahimachal.com", "amar-ujala.com"]},
    "Uttarakhand": {"primary": "hindi", "script": "devanagari", "domains": ["amar-ujala.com", "jagran.com"]},
    "Delhi": {"primary": "hindi", "script": "devanagari", "domains": ["jagran.com", "amar-ujala.com", "navbharattimes.com"]},
    
    # South Indian states
    "Tamil Nadu": {"primary": "tamil", "script": "tamil", "domains": ["dinamalar.com", "thanthi.com", "vikatan.com", "maalaimalar.com"]},
    "Karnataka": {"primary": "kannada", "script": "kannada", "domains": ["prajavani.net", "vijaykarnataka.com", "udayavani.com"]},
    "Andhra Pradesh": {"primary": "telugu", "script": "telugu", "domains": ["eenadu.net", "sakshi.com", "andhrajyothy.com"]},
    "Telangana": {"primary": "telugu", "script": "telugu", "domains": ["eenadu.net", "sakshi.com", "namaste-telangana.com"]},
    "Kerala": {"primary": "malayalam", "script": "malayalam", "domains": ["manoramaonline.com", "mathrubhumi.com", "madhyamam.com"]},
    
    # Western states
    "Maharashtra": {"primary": "marathi", "script": "devanagari", "domains": ["loksatta.com", "sakal.com", "maharashtratimes.com"]},
    "Gujarat": {"primary": "gujarati", "script": "gujarati", "domains": ["divyabhaskar.co.in", "gujaratsamachar.com", "sandesh.com"]},
    "Goa": {"primary": "konkani", "script": "devanagari", "domains": ["navhindtimes.in", "heraldgoa.in"]},
    
    # Eastern states
    "West Bengal": {"primary": "bengali", "script": "bengali", "domains": ["anandabazar.com", "eisamay.com", "bartamanpatrika.com"]},
    "Odisha": {"primary": "odia", "script": "odia", "domains": ["sambad.in", "pragativadi.com"]},
    "Assam": {"primary": "assamese", "script": "assamese", "domains": ["assamtribune.com", "pratidintime.com"]},
    
    # Northern states
    "Punjab": {"primary": "punjabi", "script": "gurmukhi", "domains": ["jagbani.com", "ajitweekly.com", "tribuneindia.com"]},
    "Jammu and Kashmir": {"primary": "kashmiri", "script": "devanagari", "domains": ["dailyexcelsior.com", "risingkashmir.com"]},
    
    # Other states with Hindi + local
    "Manipur": {"primary": "manipuri", "script": "bengali", "domains": ["thesangaiexpress.com", "imphalfreepressjournal.com"]},
    "Tripura": {"primary": "bengali", "script": "bengali", "domains": ["tripurainfo.com"]},
    "Meghalaya": {"primary": "english", "script": "latin", "domains": ["theshillongtimes.com"]},
    "Mizoram": {"primary": "mizo", "script": "latin", "domains": ["mizorampost.com"]},
    "Nagaland": {"primary": "english", "script": "latin", "domains": ["easternmirrornagaland.com"]},
    "Arunachal Pradesh": {"primary": "english", "script": "latin", "domains": ["arunachaltimes.in"]},
    "Sikkim": {"primary": "nepali", "script": "devanagari", "domains": ["sikkimexpress.com"]}
}

ENHANCED_NEWS_SOURCES = {
    "national_english": [
        "timesofindia.com", "hindustantimes.com", "indianexpress.com", "thehindu.com",
        "ndtv.com", "news18.com", "india.com", "indiatoday.in", "firstpost.com",
        "thequint.com", "scroll.in", "thewire.in", "newslaundry.com", "thenewsminute.com",
        "livemint.com", "business-standard.com", "economictimes.com", "moneycontrol.com"
    ],
    "national_hindi": [
        "jagran.com", "amar-ujala.com", "dainikbhaskar.com", "patrika.com",
        "livehindustan.com", "navbharattimes.com", "naidunia.com", "webdunia.com"
    ],
    "regional_specialized": [
        "theprint.in", "newsclick.in", "caravan.com", "outlook.in", "frontline.thehindu.com",
        "kafila.online", "sabrangindia.in", "roundtableindia.co.in", "forwardpress.in"
    ],
    "political_analysis": [
        "politicalanalysis.in", "electoral-politics.com", "politico.in", "thediplomat.com",
        "orfonline.org", "idsa.in", "cpsindia.org", "vifindia.org"
    ],
    "social_media_news": [
        "socialsamosa.com", "medianama.com", "trak.in", "yourstory.com", "inc42.com"
    ]
}

TOKEN_LIMITS = {
    "web_search_content": 1500,
    "historical_analysis": 800,
    "sentiment_analysis": 600,
    "events_analysis": 600,
    "demographic_analysis": 600,
    "slide_generation": 2500,
    "context_buffer": 800,
    "social_media_analysis": 1000,
    "influencer_analysis": 800,
    "hashtag_analysis": 600,
    "campaign_analysis": 800,
    "audience_analysis": 700,
    "regional_content": 1000,
    "multilingual_content": 1200
}


class WebSearchEngine:
    """Handles all web search operations with standardized interface"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5,hi;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
    
    def search(self, query: str, num_results: int = 4) -> List[Dict]:
        """Perform web search with error handling"""
        try:
            return list(DDGS().text(query, num_results=num_results))
        except Exception as e:
            print(f"Search failed for '{query}': {str(e)[:100]}")
            return []
    
    def fetch_content(self, url: str, timeout: int = 12) -> Optional[BeautifulSoup]:
        """Fetch and parse webpage content"""
        try:
            response = requests.get(url, timeout=timeout, headers=self.headers, verify=False)
            if response.status_code == 200:
                return BeautifulSoup(response.text, 'html.parser')
        except Exception as e:
            print(f"Failed to fetch {url}: {str(e)[:50]}")
        return None


class ContentExtractor:
    """Handles content extraction and cleaning operations"""
    
    def __init__(self):
        self.content_selectors = {
            'news': ['article', '.story-content', '.article-content', '.post-content', '.news-content'],
            'blog': ['.entry-content', '.post-body', '.article-text', '.main-article'],
            'generic': ['main', '.content', '#content', '.container', '.wrapper']
        }
    
    def extract_text_content(self, soup: BeautifulSoup, language: str = "english") -> str:
        """Extract clean text content from parsed HTML"""
        if not soup:
            return ""
        
        # Remove unwanted elements
        self._remove_unwanted_elements(soup)
        
        # Try language-specific selectors first
        content = self._extract_by_language(soup, language)
        if content:
            return self._clean_content(content)
        
        # Fallback to general extraction
        content = self._extract_paragraphs(soup, limit=4)
        return self._clean_content(content)
    
    def _remove_unwanted_elements(self, soup: BeautifulSoup):
        """Remove unwanted HTML elements"""
        unwanted_tags = ["script", "style", "nav", "footer", "header", "aside", "advertisement"]
        for tag in unwanted_tags:
            for element in soup.find_all(tag):
                element.decompose()
    
    def _extract_by_language(self, soup: BeautifulSoup, language: str) -> str:
        """Extract content using language-specific selectors"""
        if language in ["hindi", "marathi", "gujarati", "bengali"]:
            selectors = ['.story-content', '.news-content', '.article-content', '.content-body']
        elif language in ["tamil", "telugu", "kannada", "malayalam"]:
            selectors = ['.article-content', '.story-body', '.news-content', '.content-area']
        else:
            selectors = self.content_selectors['news']
        
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                return self._extract_paragraphs(elements[0], limit=3)
        
        return ""
    
    def _extract_paragraphs(self, element, limit: int = 4) -> str:
        """Extract text from paragraph elements"""
        paragraphs = element.find_all('p') if hasattr(element, 'find_all') else [element]
        content_paragraphs = [
            p.get_text().strip() 
            for p in paragraphs 
            if len(p.get_text().strip()) > 50
        ][:limit]
        
        return '\n'.join(content_paragraphs)
    
    def _clean_content(self, content: str) -> str:
        """Clean extracted content"""
        if not content:
            return ""
        
        # Remove HTML entities
        content = content.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&quot;', '"')
        content = content.replace('&lt;', '<').replace('&gt;', '>').replace('&apos;', "'")
        
        # Remove extra whitespace
        content = re.sub(r'\s+', ' ', content)
        content = re.sub(r'\n\s*\n', '\n\n', content)
        
        # Remove unwanted phrases
        unwanted_phrases = [
            'Subscribe to our newsletter', 'Follow us on', 'Share this article',
            'Read more:', 'Also read:', 'Download our app', 'Join our WhatsApp group',
            'Advertisement', 'ADVERTISEMENT', 'Sponsored content', 'Promoted content'
        ]
        
        for phrase in unwanted_phrases:
            content = content.replace(phrase, '')
        
        return content.strip()


class LanguageProcessor:
    """Handles multilingual processing and regional content"""
    
    def __init__(self):
        self.state_mapping = STATE_LANGUAGE_MAPPING
    
    def get_language_config(self, state: str) -> Dict:
        """Get language configuration for a state"""
        return self.state_mapping.get(state, {"primary": "english", "domains": []})
    
    def create_multilingual_queries(self, base_queries: List[str], state: str, party: str) -> List[str]:
        """Create enhanced multilingual queries"""
        config = self.get_language_config(state)
        language = config.get("primary", "english")
        
        enhanced_queries = []
        
        for query in base_queries[:4]:
            enhanced_queries.append(query)
            
            if state and language != "english":
                enhanced_queries.extend([
                    f"{query} {language}",
                    f"{query} {state} {language} regional",
                    f"{party} {state} {language} news"
                ])
        
        return enhanced_queries
    
    def prioritize_search_results(self, results: List[Dict], state: str) -> List[Dict]:
        """Prioritize search results based on regional relevance"""
        config = self.get_language_config(state)
        preferred_domains = config.get("domains", [])
        
        prioritized = []
        regular = []
        
        for result in results:
            url = result.get("href", "").lower()
            
            # Check priority criteria
            is_preferred = any(domain in url for domain in preferred_domains)
            is_credible = any(source in url for source in 
                           ENHANCED_NEWS_SOURCES["national_english"] + 
                           ENHANCED_NEWS_SOURCES["national_hindi"])
            is_state_specific = state and state.lower().replace(" ", "") in url
            
            if is_preferred or is_state_specific:
                prioritized.insert(0, result)
            elif is_credible:
                prioritized.append(result)
            else:
                regular.append(result)
        
        return prioritized + regular


class SocialMediaAnalyzer:
    """Handles social media intelligence collection and analysis"""
    
    def __init__(self, search_engine: WebSearchEngine):
        self.search_engine = search_engine
    
    def analyze_influencers(self, party: str, state: str) -> Dict:
        """Discover and analyze political influencers"""
        print(f"   🔍 Discovering influencers for {party} in {state or 'India'}...")
        
        queries = [
            f"political influencers {state or 'India'} {datetime.now().year}",
            f"political YouTube channels {state or 'India'} {party}",
            f"Twitter political {state or 'India'} influencers",
            f"political bloggers {state or 'India'} {party} analysis"
        ]
        
        influencers = self._discover_entities(queries, self._extract_influencer_info)
        
        return {
            "influencers": influencers[:10],
            "count": len(influencers),
            "analysis": self._generate_influencer_analysis(influencers, party, state)
        }
    
    def analyze_hashtags(self, party: str, state: str) -> Dict:
        """Discover and analyze trending hashtags"""
        print(f"   🔍 Discovering hashtags for {party} in {state or 'India'}...")
        
        queries = [
            f"trending political hashtags {state or 'India'} {datetime.now().year}",
            f"{party} hashtags trending social media",
            f"viral political hashtags {state or 'India'}",
            f"campaign hashtags {party} {state or 'India'}"
        ]
        
        hashtags = self._discover_entities(queries, self._extract_hashtags)
        
        return {
            "hashtags": hashtags[:15],
            "count": len(hashtags),
            "analysis": self._generate_hashtag_analysis(hashtags, party, state)
        }
    
    def analyze_demographics(self, party: str, state: str) -> Dict:
        """Analyze target demographics"""
        print(f"   🔍 Analyzing demographics for {party} in {state or 'India'}...")
        
        queries = [
            f"social media demographics {party} {state or 'India'} supporters",
            f"age group voting patterns {party} digital platforms",
            f"gender political engagement {party} social media",
            f"youth political engagement {party} online"
        ]
        
        insights = {
            "age_groups": {},
            "gender_patterns": {},
            "platform_preferences": {}
        }
        
        for query in queries:
            results = self.search_engine.search(query, num_results=2)
            for result in results:
                snippet = result.get("body", "")
                
                insights["age_groups"].update(self._extract_age_insights(snippet))
                insights["gender_patterns"].update(self._extract_gender_insights(snippet))
                insights["platform_preferences"].update(self._extract_platform_insights(snippet))
            
            time.sleep(0.5)
        
        return insights
    
    def _discover_entities(self, queries: List[str], extractor_func) -> List[str]:
        """Generic entity discovery method"""
        entities = {}
        
        for query in queries:
            results = self.search_engine.search(query, num_results=3)
            
            for result in results:
                text = f"{result.get('title', '')} {result.get('body', '')}"
                extracted = extractor_func(text)
                
                for entity in extracted:
                    entities[entity] = entities.get(entity, 0) + 1
            
            time.sleep(0.5)
        
        # Sort by frequency and return
        sorted_entities = sorted(entities.items(), key=lambda x: x[1], reverse=True)
        return [entity[0] for entity in sorted_entities]
    
    def _extract_influencer_info(self, text: str) -> List[str]:
        """Extract influencer names from text"""
        patterns = [
            r'@(\w+)',
            r'(\w+\s+\w+)\s+(?:influencer|youtuber|blogger|creator)',
            r'(?:influencer|creator|youtuber)\s+(\w+\s+\w+)',
            r'(\w+\s+\w+)\s+(?:has|have)\s+(?:\d+)?(?:k|K|million|M)?\s+(?:followers|subscribers)'
        ]
        
        influencers = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                clean_name = ' '.join(match) if isinstance(match, tuple) else match
                clean_name = clean_name.strip().title()
                
                if (3 < len(clean_name) < 30 and 
                    not any(word in clean_name.lower() for word in ['the', 'and', 'news', 'channel'])):
                    influencers.append(clean_name)
        
        return list(set(influencers))
    
    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from text"""
        hashtag_pattern = r'#(\w+)'
        hashtags = re.findall(hashtag_pattern, text)
        
        return [f"#{tag}" for tag in hashtags if 2 < len(tag) < 20 and not tag.isdigit()]
    
    def _extract_age_insights(self, text: str) -> Dict[str, int]:
        """Extract age-related insights"""
        patterns = [
            r'(\d{2}-\d{2})\s+(?:year|age)',
            r'(youth|young|millennial|gen z|gen x|senior|elderly)',
            r'(18-25|26-35|36-45|46-55|56-65|65\+)'
        ]
        
        insights = {}
        for pattern in patterns:
            matches = re.findall(pattern, text.lower())
            for match in matches:
                key = ' '.join(match) if isinstance(match, tuple) else match
                insights[key.strip()] = insights.get(key.strip(), 0) + 1
        
        return insights
    
    def _extract_gender_insights(self, text: str) -> Dict[str, int]:
        """Extract gender-related insights"""
        patterns = [
            r'(women|female|male|men)\s+(?:voters|supporters|engagement)',
            r'(working women|housewives|professional women)'
        ]
        
        insights = {}
        for pattern in patterns:
            matches = re.findall(pattern, text.lower())
            for match in matches:
                key = ' '.join(match) if isinstance(match, tuple) else match
                insights[key.strip()] = insights.get(key.strip(), 0) + 1
        
        return insights
    
    def _extract_platform_insights(self, text: str) -> Dict[str, int]:
        """Extract platform preference insights"""
        platforms = ['facebook', 'instagram', 'twitter', 'youtube', 'whatsapp', 'linkedin']
        insights = {}
        
        for platform in platforms:
            if platform in text.lower():
                insights[platform] = insights.get(platform, 0) + 1
        
        return insights
    
    def _generate_influencer_analysis(self, influencers: List[str], party: str, state: str) -> str:
        """Generate influencer analysis"""
        if not influencers:
            return "No significant political influencers identified."
        
        return f"""Based on {len(influencers)} identified influencers:
• Potential reach: High-impact political content creators
• Engagement opportunity: Direct collaboration potential
• Monitoring priority: Track sentiment and party alignment
• Strategic value: Message amplification through established networks"""
    
    def _generate_hashtag_analysis(self, hashtags: List[str], party: str, state: str) -> str:
        """Generate hashtag analysis"""
        if not hashtags:
            return "No significant trending hashtags identified."
        
        return f"""Based on {len(hashtags)} trending hashtags:
• Campaign integration: Immediate adoption potential
• Viral potential: High engagement trending topics
• Opposition monitoring: Counter-narrative opportunities
• Strategic timing: Optimal for campaign amplification"""


class PoliticalIntelligenceCrawler:
    """Main crawler class with clean architecture"""
    
    def __init__(self):
        self.search_engine = WebSearchEngine()
        self.content_extractor = ContentExtractor()
        self.language_processor = LanguageProcessor()
        self.social_analyzer = SocialMediaAnalyzer(self.search_engine)
        
        try:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        except:
            self.tokenizer = None
    
    def collect_intelligence(self, categories: Dict, party: str, state: str) -> Dict:
        """Main intelligence collection method using parallel processing"""
        print(f"🔍 Collecting intelligence for {party} in {state or 'National'}...")
        
        intelligence_data = {}
        
        # Use parallel processing for maximum efficiency
        with ThreadPoolExecutor(max_workers=12) as executor:
            future_to_category = {
                executor.submit(self._collect_category_intelligence, category, queries, party, state): category
                for category, queries in categories.items()
            }
            
            for future in as_completed(future_to_category):
                category = future_to_category[future]
                try:
                    result = future.result(timeout=30)
                    intelligence_data[category] = result
                    print(f"   ✅ {category.replace('_', ' ').title()}: {len(result)} chars")
                except Exception as e:
                    intelligence_data[category] = f"Intelligence collection failed: {str(e)[:100]}"
                    print(f"   ❌ {category.replace('_', ' ').title()}: Error")
        
        return intelligence_data
    
    def _collect_category_intelligence(self, category: str, queries: List[str], party: str, state: str) -> str:
        """Collect intelligence for a specific category"""
        
        # Handle social media categories specially
        if category in ["social_media_strategy", "influencer_intelligence", "hashtag_trends", 
                       "target_audience_analysis", "social_campaigns", "platform_analytics"]:
            return self._collect_social_media_intelligence(category, party, state)
        
        # Handle regional issues with enhanced processing
        if category == "regional_issues" and state:
            return self._collect_regional_intelligence(party, state)
        
        # Standard category processing
        return self._collect_standard_intelligence(category, queries, party, state)
    
    def _collect_social_media_intelligence(self, category: str, party: str, state: str) -> str:
        """Collect social media intelligence using specialized analyzer"""
        
        if category == "influencer_intelligence":
            result = self.social_analyzer.analyze_influencers(party, state)
            return self._format_influencer_report(result)
        
        elif category == "hashtag_trends":
            result = self.social_analyzer.analyze_hashtags(party, state)
            return self._format_hashtag_report(result)
        
        elif category == "target_audience_analysis":
            result = self.social_analyzer.analyze_demographics(party, state)
            return self._format_demographics_report(result)
        
        elif category == "social_campaigns":
            # Combine all social media intelligence for campaign generation
            influencers = self.social_analyzer.analyze_influencers(party, state)
            hashtags = self.social_analyzer.analyze_hashtags(party, state)
            demographics = self.social_analyzer.analyze_demographics(party, state)
            
            return self._format_campaign_report(influencers, hashtags, demographics, party, state)
        
        else:
            # Default social media analysis
            return self._collect_standard_intelligence(category, [], party, state)
    
    def _collect_regional_intelligence(self, party: str, state: str) -> str:
        """Collect regional intelligence with dynamic issue discovery"""
        
        # First, discover current regional issues
        discovery_queries = [
            f"{state} political issues trending {datetime.now().year}",
            f"{state} current controversies {datetime.now().year}",
            f"{state} policy debates latest",
            f"{state} government criticism recent"
        ]
        
        current_issues = self._discover_regional_issues(state, discovery_queries)
        
        # Generate targeted queries based on discovered issues
        targeted_queries = []
        for issue in current_issues[:6]:
            targeted_queries.extend([
                f"{issue} {state} {party} position {datetime.now().year}",
                f"{party} {issue} {state} response latest"
            ])
        
        # Collect intelligence using targeted queries
        return self._collect_standard_intelligence("regional_issues", targeted_queries, party, state)
    
    def _collect_standard_intelligence(self, category: str, queries: List[str], party: str, state: str) -> str:
        """Standard intelligence collection method"""
        
        # Create multilingual queries if needed
        if state:
            enhanced_queries = self.language_processor.create_multilingual_queries(queries, state, party)
        else:
            enhanced_queries = queries
        
        # Collect content using parallel search
        content_segments = []
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            future_to_query = {
                executor.submit(self._search_and_extract, query, state): query
                for query in enhanced_queries[:6]
            }
            
            for future in as_completed(future_to_query):
                try:
                    result = future.result(timeout=12)
                    if result and len(result.strip()) > 100:
                        content_segments.append(result)
                except:
                    pass
        
        # Combine and format results
        combined_content = "\n\n---INTELLIGENCE BREAK---\n\n".join(content_segments)
        
        if combined_content.strip():
            return combined_content
        else:
            config = self.language_processor.get_language_config(state)
            language = config.get("primary", "english")
            language_note = f" in {language}" if language != "english" else ""
            return f"Limited {category.replace('_', ' ')} intelligence{language_note} - monitoring for updates."
    
    def _search_and_extract(self, query: str, state: str = None) -> str:
        """Search and extract content for a single query"""
        try:
            # Enhance query with temporal context
            current_date = datetime.now().strftime('%Y %B')
            enhanced_query = f"{query} latest news {current_date}"
            
            # Perform search
            results = self.search_engine.search(enhanced_query, num_results=3)
            if not results:
                return ""
            
            # Prioritize results based on regional relevance
            prioritized_results = self.language_processor.prioritize_search_results(results, state)
            
            # Extract content from top results
            content_segments = []
            for result in prioritized_results[:2]:
                content = self._extract_from_result(result, state)
                if content:
                    content_segments.append(content)
            
            return "\n\n---SOURCE BREAK---\n\n".join(content_segments)
            
        except Exception as e:
            return f"Search error for '{query}': {str(e)[:100]}"
    
    def _extract_from_result(self, result: Dict, state: str = None) -> str:
        """Extract content from a single search result"""
        url = result.get("href", "")
        title = result.get("title", "")
        snippet = result.get("body", "")
        
        # Get language configuration
        config = self.language_processor.get_language_config(state)
        language = config.get("primary", "english")
        
        # Try to extract full content from URL
        soup = self.search_engine.fetch_content(url)
        if soup:
            extracted_content = self.content_extractor.extract_text_content(soup, language)
            if extracted_content:
                return self._format_content(title, extracted_content, url, language, "FULL")
        
        # Fallback to snippet
        return self._format_content(title, snippet, url, language, "SNIPPET")
    
    def _format_content(self, title: str, content: str, url: str, language: str, content_type: str) -> str:
        """Format content with metadata"""
        source_domain = url.split('/')[2] if len(url.split('/')) > 2 else url
        language_marker = f"[{language.upper()}-{content_type}]" if language != "english" else f"[{content_type}]"
        
        return f"{language_marker} {title}\nSource: {source_domain}\n\n{content}"
    
    def _discover_regional_issues(self, state: str, discovery_queries: List[str]) -> List[str]:
        """Discover current regional political issues"""
        print(f"   🔍 Discovering current {state} political issues...")
        
        issue_keywords = set()
        
        for query in discovery_queries:
            try:
                results = self.search_engine.search(query, num_results=3)
                
                for result in results:
                    text = f"{result.get('title', '')} {result.get('body', '')}"
                    extracted_issues = self._extract_political_issues(text)
                    issue_keywords.update(extracted_issues)
                
                time.sleep(0.5)
                
            except Exception as e:
                print(f"     ⚠️ Issue discovery failed for: {query[:50]}")
                continue
        
        # Convert to clean issue phrases
        discovered_issues = [
            keyword for keyword in list(issue_keywords)[:8] 
            if len(keyword) > 5 and keyword.replace(' ', '').replace('-', '').isalnum()
        ]
        
        print(f"   📋 Discovered {len(discovered_issues)} current regional issues")
        return discovered_issues
    
    def _extract_political_issues(self, text: str) -> List[str]:
        """Extract political issue keywords using pattern matching"""
        
        political_patterns = [
            # Core political issues
            r'(\w+\s+crisis)', r'(\w+\s+shortage)', r'(\w+\s+scarcity)',
            r'(\w+\s+protests?)', r'(\w+\s+agitation)', r'(\w+\s+movement)',
            r'(\w+\s+controversy)', r'(\w+\s+row)', r'(\w+\s+debate)',
            
            # Policy and governance
            r'(\w+\s+policy)', r'(\w+\s+scheme)', r'(\w+\s+program)',
            r'(law\s+and\s+order)', r'(governance\s+\w+)', r'(corruption\s+\w+)',
            
            # Social issues
            r'(women\s+safety)', r'(crime\s+\w+)', r'(unemployment\s+\w+)',
            r'(caste\s+\w+)', r'(reservation\s+\w+)', r'(quota\s+\w+)',
            
            # Economic issues
            r'(price\s+rise)', r'(inflation\s+\w+)', r'(economic\s+\w+)',
            r'(\w+\s+development)', r'(industrial\s+\w+)',
            
            # Infrastructure and utilities
            r'(water\s+\w+)', r'(power\s+\w+)', r'(transport\s+\w+)',
            r'(infrastructure\s+\w+)', r'(\w+\s+dispute)',
            
            # Agricultural issues
            r'(farmer\s+\w+)', r'(agriculture\s+\w+)', r'(crop\s+\w+)',
            r'(rural\s+\w+)', r'(irrigation\s+\w+)', r'(land\s+\w+)',
            
            # Language and cultural issues
            r'(\w+\s+language\s+\w+)', r'(\w+\s+imposition)', r'(linguistic\s+\w+)',
            r'(cultural\s+\w+)', r'(\w+\s+identity)', r'(heritage\s+\w+)'
        ]
        
        extracted_issues = []
        
        for pattern in political_patterns:
            matches = re.findall(pattern, text.lower(), re.IGNORECASE)
            for match in matches:
                clean_issue = ' '.join(match.split()) if isinstance(match, str) else ' '.join(match)
                clean_issue = clean_issue.strip().lower()
                
                # Validate the issue
                if (8 < len(clean_issue) < 50 and
                    not any(generic in clean_issue for generic in ['the', 'and', 'for', 'with']) and
                    any(political in clean_issue for political in 
                        ['crisis', 'issue', 'dispute', 'protest', 'policy', 'scheme', 'controversy',
                         'language', 'caste', 'farmer', 'water', 'reservation', 'development'])):
                    extracted_issues.append(clean_issue)
        
        return list(set(extracted_issues))[:6]
    
    # Report formatting methods
    def _format_influencer_report(self, result: Dict) -> str:
        """Format influencer intelligence report"""
        influencers = result.get("influencers", [])
        analysis = result.get("analysis", "")
        
        if not influencers:
            return "Limited influencer intelligence - expanding monitoring scope."
        
        influencer_list = '\n'.join(f"• {inf}" for inf in influencers[:8])
        
        return f"""**INFLUENCER INTELLIGENCE ANALYSIS**

**Key Political Influencers Identified:**
{influencer_list}

**Strategic Assessment:**
{analysis}

**Recommended Actions:**
• Identify top 3-5 influencers for collaboration
• Develop content partnership programs  
• Monitor influencer sentiment and engagement
• Create influencer-specific campaign materials
• Track reach and conversion metrics"""
    
    def _format_hashtag_report(self, result: Dict) -> str:
        """Format hashtag trends report"""
        hashtags = result.get("hashtags", [])
        analysis = result.get("analysis", "")
        
        if not hashtags:
            return "Limited hashtag intelligence - monitoring for trending topics."
        
        hashtag_list = '\n'.join(f"• {tag}" for tag in hashtags[:10])
        
        return f"""**HASHTAG TRENDS ANALYSIS**

**Trending Political Hashtags:**
{hashtag_list}

**Strategic Assessment:**
{analysis}

**Recommended Strategy:**
• Adopt top-performing hashtags for campaign content
• Create party-specific branded hashtags
• Monitor hashtag sentiment and usage patterns
• Develop counter-hashtag strategies for opposition
• Schedule hashtag campaigns around key events"""
    
    def _format_demographics_report(self, result: Dict) -> str:
        """Format demographics analysis report"""
        age_groups = result.get("age_groups", {})
        gender_patterns = result.get("gender_patterns", {})
        platform_preferences = result.get("platform_preferences", {})
        
        age_list = '\n'.join(f"• {age}: Target demographic" for age in list(age_groups.keys())[:5])
        gender_list = '\n'.join(f"• {gender}: Engagement focus" for gender in list(gender_patterns.keys())[:3])
        platform_list = '\n'.join(f"• {platform}: High engagement potential" for platform in list(platform_preferences.keys())[:5])
        
        return f"""**TARGET AUDIENCE ANALYSIS**

**Priority Age Groups:**
{age_list or "• Comprehensive demographic analysis needed"}

**Gender Engagement Patterns:**
{gender_list or "• Cross-gender engagement strategy required"}

**Platform Preferences:**
{platform_list or "• Multi-platform strategy recommended"}

**Strategic Recommendations:**
• Customize content for each demographic segment
• Develop platform-specific messaging strategies
• Create targeted advertising campaigns
• Monitor engagement patterns by demographic
• Optimize content timing and format by audience"""
    
    def _format_campaign_report(self, influencers: Dict, hashtags: Dict, demographics: Dict, party: str, state: str) -> str:
        """Format comprehensive social media campaign report"""
        
        # Extract top items from each category
        top_influencers = influencers.get("influencers", [])[:3]
        top_hashtags = hashtags.get("hashtags", [])[:5]
        top_demographics = list(demographics.get("age_groups", {}).keys())[:3]
        
        influencer_campaigns = '\n'.join(f"• {inf}: Strategic collaboration opportunity" for inf in top_influencers)
        hashtag_campaigns = '\n'.join(f"• {tag}: Viral content theme" for tag in top_hashtags)
        demographic_campaigns = '\n'.join(f"• {demo}: Targeted messaging strategy" for demo in top_demographics)
        
        return f"""**COMPREHENSIVE SOCIAL MEDIA CAMPAIGN STRATEGY**

**Influencer Collaboration Campaigns:**
{influencer_campaigns or "• Identify key influencers for partnerships"}

**Hashtag Campaign Themes:**
{hashtag_campaigns or "• Develop trending hashtag strategy"}

**Demographic-Targeted Campaigns:**
{demographic_campaigns or "• Create audience-specific content"}

**Implementation Roadmap:**
• Phase 1: Influencer outreach and partnership agreements
• Phase 2: Hashtag campaign launch with content calendar
• Phase 3: Demographic-targeted content rollout  
• Phase 4: Cross-platform campaign amplification
• Phase 5: Performance monitoring and optimization

**Success Metrics:**
• Reach: Total audience exposure across platforms
• Engagement: Likes, shares, comments, and interactions
• Conversion: Support, sign-ups, and participation rates
• Sentiment: Positive vs negative response tracking
• Viral Coefficient: Content sharing and amplification rate"""
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text"""
        if self.tokenizer:
            return len(self.tokenizer.encode(text))
        else:
            return len(text) // 4  # Rough estimation
    
    def collect_comprehensive_data(self, party: str, election: str, state: str = None) -> Dict:
        """Comprehensive real-time political intelligence collection with survey integration"""
        print("🔍 COMPREHENSIVE POLITICAL INTELLIGENCE COLLECTION")
        print("=" * 60)
        
        current_year = datetime.now().strftime("%Y")
        current_month = datetime.now().strftime("%B %Y")
        print(f"📅 Current Year: {current_year}, Month: {current_month}")
        print(f"🎯 Target: {party} | Election: {election} | State: {state or 'National'}")
        
        # Comprehensive intelligence categories for parallel processing
        intelligence_categories = {
            "recent_developments": [
                f"{party} latest announcements declarations {current_month}",
                f"{party} recent policy changes {state or 'India'} {current_year}",
                f"{party} leadership statements {state or 'India'} latest news",
                f"{party} new schemes launched {current_year}",
                f"{party} alliance updates coalition changes {current_year}"
            ],
            "current_controversies": [
                f"{party} recent controversies issues {state or 'India'} {current_year}",
                f"{party} opposition attacks criticism latest",
                f"{party} policy backlash public reaction {current_year}",
                f"protests against {party} {state or 'India'} recent",
                f"{party} damage control recent statements"
            ],
            "electoral_dynamics": [
                f"{election} election {state or 'India'} latest updates {current_year}",
                f"candidate selection {party} {state or 'India'} {current_year}",
                f"seat sharing negotiations {party} latest news",
                f"{election} election dates schedule {state or 'India'} {current_year}",
                f"polling predictions {party} {state or 'India'} latest"
            ],
            "policy_announcements": [
                f"{party} manifesto promises {state or 'India'} {current_year}",
                f"{party} budget announcements schemes {current_year}",
                f"{party} welfare programs launched {state or 'India'} recent",
                f"{party} economic policy changes {current_year}",
                f"{party} social policy initiatives {current_year}"
            ],
            "ground_sentiment": [
                f"public opinion {party} {state or 'India'} latest surveys",
                f"voter sentiment {party} {state or 'India'} recent polls",
                f"caste community response {party} {state or 'India'} {current_year}",
                f"youth opinion {party} {state or 'India'} recent feedback",
                f"rural urban divide {party} {state or 'India'} current trends"
            ],
            "opposition_activities": [
                f"opposition parties strategy against {party} {state or 'India'} {current_year}",
                f"rival candidates {party} {state or 'India'} latest announcements",
                f"opposition alliance formation {state or 'India'} {current_year}",
                f"attack campaigns against {party} recent examples",
                f"opposition policy alternatives {party} {current_year}"
            ],
            "demographic_intelligence": [
                f"women voters {party} {state or 'India'} trends {current_year}",
                f"youth voting patterns {party} {state or 'India'} latest",
                f"first time voters {party} appeal {current_year}",
                f"urban women professionals {party} support {current_year}",
                f"college students political preferences {state or 'India'} {current_year}"
            ],
            "education_sentiment": [
                f"education policy criticism {party} {state or 'India'} {current_year}",
                f"teacher protests {party} response {state or 'India'} recent",
                f"student issues {party} stance {current_year}",
                f"education budget {party} promises {state or 'India'} {current_year}",
                f"exam reforms {party} position latest"
            ],
            "media_landscape": [
                f"media coverage {party} {state or 'India'} bias analysis {current_year}",
                f"social media influencers {party} {state or 'India'} support",
                f"news channel coverage {party} recent trends",
                f"digital media strategy {party} effectiveness {current_year}",
                f"content viral trends {party} {state or 'India'} analysis",
                f"emerging media platforms {party} {state or 'India'} presence {current_year}"
            ],
            "social_media_strategy": [
                f"social media strategy {party} {state or 'India'} effectiveness {current_year}",
                f"digital campaign success {party} {state or 'India'} case studies",
                f"social media reach {party} {state or 'India'} engagement metrics",
                f"platform specific strategy {party} Twitter Facebook Instagram",
                f"viral political content {party} {state or 'India'} analysis"
            ],
            "influencer_intelligence": [
                f"political influencers {state or 'India'} supporting {party} {current_year}",
                f"social media influencers {state or 'India'} political opinions {current_year}",
                f"YouTube political channels {state or 'India'} {party} coverage",
                f"Instagram political influencers {state or 'India'} follower demographics",
                f"Twitter political influencers {state or 'India'} engagement rates",
                f"regional influencers {state or 'India'} political endorsements {current_year}",
                f"celebrity endorsements {party} {state or 'India'} social media impact"
            ],
            "hashtag_trends": [
                f"trending hashtags {party} {state or 'India'} {current_year}",
                f"political hashtags {state or 'India'} viral trending {current_year}",
                f"opposition hashtags against {party} {state or 'India'} trending",
                f"campaign hashtags {party} {state or 'India'} performance analysis",
                f"election hashtags {state or 'India'} {current_year} trending topics"
            ],
            "target_audience_analysis": [
                f"social media demographics {party} {state or 'India'} supporters analysis",
                f"age group social media engagement {party} {state or 'India'} patterns",
                f"gender based social media preferences {party} {state or 'India'}",
                f"urban rural social media usage {party} {state or 'India'} patterns",
                f"language preferences social media {state or 'India'} political content",
                f"platform preferences by demographics {party} {state or 'India'} analysis"
            ],
            "social_campaigns": [
                f"successful social media campaigns {party} {state or 'India'} {current_year}",
                f"digital outreach programs {party} {state or 'India'} effectiveness",
                f"voter mobilization campaigns {party} {state or 'India'} social media",
                f"awareness campaigns {party} {state or 'India'} digital platforms",
                f"community engagement initiatives {party} {state or 'India'} social media"
            ],
            "platform_analytics": [
                # f"Facebook political advertising {party} {state or 'India'} spend analysis",
                # f"Instagram political content {party} {state or 'India'} engagement metrics",
                # f"Twitter political discussions {party} {state or 'India'} sentiment analysis",
                # f"YouTube political videos {party} {state or 'India'} view statistics",
                # f"WhatsApp political messaging {party} {state or 'India'} reach analysis"
                f"{party} Facebook ad spend {state or 'India'} site:facebook.com OR site:transparency.fb.com",
                f"{party} Instagram engagement stats {state or 'India'} political posts site:instagram.com",
                f"{party} Twitter political sentiment {state or 'India'} tweets site:twitter.com",
                f"{party} YouTube campaign videos {state or 'India'} views likes comments site:youtube.com",
                f"{party} WhatsApp election campaign messages {state or 'India'} reach analysis"
                        ],
            "regional_intelligence":[
                f"regional political issues {state} {party} {current_year}",
                f"{state or 'India'} political controversies {party} {current_year}",
                f"{state or 'India'} election issues {party} {current_year}",
                f"{state or 'India'} policy debates {party} {current_year}",
                f"{state or 'India'} government criticism {party} {current_year}",
                f"{state or 'India'} local governance issues {party} {current_year}",
            ]
        }
        
        print(f"🚀 Parallel processing {len(intelligence_categories)} intelligence categories")
        
        # Execute comprehensive intelligence collection
        start_time = time.time()
        data = self.collect_intelligence(intelligence_categories, party, state)
        end_time = time.time()
        
        print(f"✅ Intelligence collection completed in {end_time - start_time:.2f} seconds")
        
        # Survey data integration (if available)
        if hasattr(self, 'rag_enabled') and getattr(self, 'rag_enabled', False):
            data = self._integrate_survey_intelligence(data, party, state)
        
        return data
    
    def _get_comprehensive_regional_queries(self, state: str, party: str, current_year: str) -> List[str]:
        """Generate comprehensive regional intelligence queries"""
        if not state:
            return [
                f"national political issues {party} {current_year}",
                f"pan-India concerns {party} latest",
                f"central government policies impact {party} {current_year}"
            ]
        
        # Dynamic regional issue discovery
        discovery_queries = [
            f"{state} political issues trending {current_year}",
            f"{state} current political controversies {current_year}",
            f"{state} election issues latest news",
            f"{state} policy debates {current_year}",
            f"{state} government criticism recent"
        ]
        
        # Discover current issues
        current_issues = self._discover_regional_issues(state, discovery_queries)
        
        # Generate comprehensive regional queries
        regional_queries = []
        
        # Issue-based queries
        for issue in current_issues[:6]:
            regional_queries.extend([
                f"{issue} {state} {party} position stance {current_year}",
                f"{issue} {state} {party} response latest",
                f"{party} {issue} {state} policy promises"
            ])
        
        # Standard regional queries
        standard_regional = [
            f"{state} local governance issues {party} criticism {current_year}",
            f"{state} development projects {party} stance latest",
            f"{state} cultural political issues {party} response {current_year}",
            f"{state} economic concerns {party} solutions",
            f"{state} social issues {party} outreach programs {current_year}",
            f"{state} infrastructure problems {party} promises",
            f"{state} law and order {party} criticism latest",
            f"{state} employment issues {party} job promises {current_year}"
        ]
        
        regional_queries.extend(standard_regional)
        return regional_queries[:12]  # Limit for performance
    
    def _integrate_survey_intelligence(self, data: Dict, party: str, state: str) -> Dict:
        """Integrate survey data intelligence if RAG system is available"""
        print("📊 Integrating survey data intelligence...")
        
        try:
            # Survey intelligence queries
            survey_queries = {
                "voting_behavior": f"voting patterns party preference {party} election behavior",
                "government_satisfaction": f"government performance satisfaction {party} policy effectiveness", 
                "demographic_strategy": f"demographic voting patterns caste community {party} support",
                "policy_priorities": f"policy issues concerns unemployment inflation {party} government work",
                "leadership_perception": f"leadership political leaders trust confidence {party}"
            }
            
            survey_contexts = {}
            if hasattr(self, 'survey_rag') and self.survey_rag:
                for area, query in survey_queries.items():
                    try:
                        context = self.survey_rag.generate_strategic_context(query)
                        survey_contexts[area] = context
                    except Exception as e:
                        survey_contexts[area] = f"Survey context unavailable for {area}: {str(e)[:50]}"
            
            # Enhance intelligence with survey data
            enhancement_mapping = {
                "recent_developments": "voting_behavior",
                "current_controversies": "government_satisfaction", 
                "ground_sentiment": "demographic_strategy",
                "demographic_intelligence": "demographic_strategy",
                "policy_announcements": "policy_priorities"
            }
            
            for intelligence_key, survey_key in enhancement_mapping.items():
                if intelligence_key in data and survey_key in survey_contexts:
                    survey_context = survey_contexts[survey_key]
                    if survey_context and "unavailable" not in survey_context.lower():
                        data[intelligence_key] = (
                            f"**📊 SURVEY INTELLIGENCE:**\n{survey_context}\n\n"
                            f"**🔍 REAL-TIME INTELLIGENCE:**\n{data[intelligence_key]}"
                        )
            
            print("✅ Survey data integration complete")
            
        except Exception as e:
            print(f"⚠️ Survey integration failed: {str(e)[:100]}")
        
        return data


# Usage example
def main():
    """Example usage of the cleaned crawler"""
    
    # Initialize crawler
    crawler = PoliticalIntelligenceCrawler()
    
    # Define intelligence categories and queries
    intelligence_categories = {
        "current_sentiment": [
            "public opinion polls BJP Maharashtra 2025",
            "voter sentiment BJP Maharashtra latest",
            "BJP approval rating Maharashtra current"
        ],
        "key_issues": [
            "Maharashtra political issues BJP 2025",
            "BJP Maharashtra policy criticism",
            "Maharashtra development BJP promises"
        ],
        "opposition_analysis": [
            "Congress Maharashtra strategy against BJP",
            "Shiv Sena BJP Maharashtra political rivalry",
            "opposition alliance Maharashtra BJP"
        ],
        "regional_issues": [
            "Maharashtra regional political issues 2025",
            "BJP Maharashtra local governance",
            "Maharashtra state specific concerns BJP"
        ],
        "influencer_intelligence": [],  # Handled by social media analyzer
        "hashtag_trends": [],           # Handled by social media analyzer
        "target_audience_analysis": []  # Handled by social media analyzer
    }
    
    # Collect intelligence
    print("🚀 Starting Political Intelligence Collection...")
    results = crawler.collect_intelligence(
        categories=intelligence_categories,
        party="BJP",
        state="Maharashtra"
    )
    
    # Display results
    for category, content in results.items():
        print(f"\n{'='*60}")
        print(f"CATEGORY: {category.upper().replace('_', ' ')}")
        print(f"{'='*60}")
        print(content[:500] + "..." if len(content) > 500 else content)


    def collect_comprehensive_data(self, party: str, election: str, state: str = None) -> Dict:
        """Comprehensive real-time political intelligence collection with survey integration"""
        print("🔍 COMPREHENSIVE POLITICAL INTELLIGENCE COLLECTION")
        print("=" * 60)
        
        current_year = datetime.now().strftime("%Y")
        current_month = datetime.now().strftime("%B %Y")
        print(f"📅 Current Year: {current_year}, Month: {current_month}")
        print(f"🎯 Target: {party} | Election: {election} | State: {state or 'National'}")
        
        # Comprehensive intelligence categories for parallel processing
        intelligence_categories = {
            "recent_developments": [
                f"{party} latest announcements declarations {current_month}",
                f"{party} recent policy changes {state or 'India'} {current_year}",
                f"{party} leadership statements {state or 'India'} latest news",
                f"{party} new schemes launched {current_year}",
                f"{party} alliance updates coalition changes {current_year}"
            ],
            "current_controversies": [
                f"{party} recent controversies issues {state or 'India'} {current_year}",
                f"{party} opposition attacks criticism latest",
                f"{party} policy backlash public reaction {current_year}",
                f"protests against {party} {state or 'India'} recent",
                f"{party} damage control recent statements"
            ],
            "electoral_dynamics": [
                f"{election} election {state or 'India'} latest updates {current_year}",
                f"candidate selection {party} {state or 'India'} {current_year}",
                f"seat sharing negotiations {party} latest news",
                f"{election} election dates schedule {state or 'India'} {current_year}",
                f"polling predictions {party} {state or 'India'} latest"
            ],
            "policy_announcements": [
                f"{party} manifesto promises {state or 'India'} {current_year}",
                f"{party} budget announcements schemes {current_year}",
                f"{party} welfare programs launched {state or 'India'} recent",
                f"{party} economic policy changes {current_year}",
                f"{party} social policy initiatives {current_year}"
            ],
            "ground_sentiment": [
                f"public opinion {party} {state or 'India'} latest surveys",
                f"voter sentiment {party} {state or 'India'} recent polls",
                f"caste community response {party} {state or 'India'} {current_year}",
                f"youth opinion {party} {state or 'India'} recent feedback",
                f"rural urban divide {party} {state or 'India'} current trends"
            ],
            "regional_issues": self._get_comprehensive_regional_queries(state, party, current_year),
            "opposition_activities": [
                f"opposition parties strategy against {party} {state or 'India'} {current_year}",
                f"rival candidates {party} {state or 'India'} latest announcements",
                f"opposition alliance formation {state or 'India'} {current_year}",
                f"attack campaigns against {party} recent examples",
                f"opposition policy alternatives {party} {current_year}"
            ],
            "demographic_intelligence": [
                f"women voters {party} {state or 'India'} trends {current_year}",
                f"youth voting patterns {party} {state or 'India'} latest",
                f"first time voters {party} appeal {current_year}",
                f"urban women professionals {party} support {current_year}",
                f"college students political preferences {state or 'India'} {current_year}"
            ],
            "education_sentiment": [
                f"education policy criticism {party} {state or 'India'} {current_year}",
                f"teacher protests {party} response {state or 'India'} recent",
                f"student issues {party} stance {current_year}",
                f"education budget {party} promises {state or 'India'} {current_year}",
                f"exam reforms {party} position latest"
            ],
            "media_landscape": [
                f"media coverage {party} {state or 'India'} bias analysis {current_year}",
                f"social media influencers {party} {state or 'India'} support",
                f"news channel coverage {party} recent trends",
                f"digital media strategy {party} effectiveness {current_year}",
                f"content viral trends {party} {state or 'India'} analysis",
                f"emerging media platforms {party} {state or 'India'} presence {current_year}"
            ],
            # Social media categories handled by specialized analyzer
            "social_media_strategy": [],
            "influencer_intelligence": [],
            "hashtag_trends": [],
            "target_audience_analysis": [],
            "social_campaigns": [],
            "platform_analytics": []
        }
        
        print(f"🚀 Parallel processing {len(intelligence_categories)} intelligence categories")
        
        # Execute comprehensive intelligence collection
        start_time = time.time()
        data = self.collect_intelligence(intelligence_categories, party, state)
        end_time = time.time()
        
        print(f"✅ Intelligence collection completed in {end_time - start_time:.2f} seconds")
        
        # Survey data integration (if available)
        if hasattr(self, 'rag_enabled') and getattr(self, 'rag_enabled', False):
            data = self._integrate_survey_intelligence(data, party, state)
        
        return data
    
    def _get_comprehensive_regional_queries(self, state: str, party: str, current_year: str) -> List[str]:
        """Generate comprehensive regional intelligence queries"""
        if not state:
            return [
                f"national political issues {party} {current_year}",
                f"pan-India concerns {party} latest",
                f"central government policies impact {party} {current_year}"
            ]
        
        # Dynamic regional issue discovery
        discovery_queries = [
            f"{state} political issues trending {current_year}",
            f"{state} current political controversies {current_year}",
            f"{state} election issues latest news",
            f"{state} policy debates {current_year}",
            f"{state} government criticism recent"
        ]
        
        # Discover current issues
        current_issues = self._discover_regional_issues(state, discovery_queries)
        
        # Generate comprehensive regional queries
        regional_queries = []
        
        # Issue-based queries
        for issue in current_issues[:6]:
            regional_queries.extend([
                f"{issue} {state} {party} position stance {current_year}",
                f"{issue} {state} {party} response latest",
                f"{party} {issue} {state} policy promises"
            ])
        
        # Standard regional queries
        standard_regional = [
            f"{state} local governance issues {party} criticism {current_year}",
            f"{state} development projects {party} stance latest",
            f"{state} cultural political issues {party} response {current_year}",
            f"{state} economic concerns {party} solutions",
            f"{state} social issues {party} outreach programs {current_year}",
            f"{state} infrastructure problems {party} promises",
            f"{state} law and order {party} criticism latest",
            f"{state} employment issues {party} job promises {current_year}"
        ]
        
        regional_queries.extend(standard_regional)
        return regional_queries[:12]  # Limit for performance
    
    def _integrate_survey_intelligence(self, data: Dict, party: str, state: str) -> Dict:
        """Integrate survey data intelligence if RAG system is available"""
        print("📊 Integrating survey data intelligence...")
        
        try:
            # Survey intelligence queries
            survey_queries = {
                "voting_behavior": f"voting patterns party preference {party} election behavior",
                "government_satisfaction": f"government performance satisfaction {party} policy effectiveness", 
                "demographic_strategy": f"demographic voting patterns caste community {party} support",
                "policy_priorities": f"policy issues concerns unemployment inflation {party} government work",
                "leadership_perception": f"leadership political leaders trust confidence {party}"
            }
            
            survey_contexts = {}
            if hasattr(self, 'survey_rag') and self.survey_rag:
                for area, query in survey_queries.items():
                    try:
                        context = self.survey_rag.generate_strategic_context(query)
                        survey_contexts[area] = context
                    except Exception as e:
                        survey_contexts[area] = f"Survey context unavailable for {area}: {str(e)[:50]}"
            
            # Enhance intelligence with survey data
            enhancement_mapping = {
                "recent_developments": "voting_behavior",
                "current_controversies": "government_satisfaction", 
                "ground_sentiment": "demographic_strategy",
                "demographic_intelligence": "demographic_strategy",
                "policy_announcements": "policy_priorities"
            }
            
            for intelligence_key, survey_key in enhancement_mapping.items():
                if intelligence_key in data and survey_key in survey_contexts:
                    survey_context = survey_contexts[survey_key]
                    if survey_context and "unavailable" not in survey_context.lower():
                        data[intelligence_key] = (
                            f"**📊 SURVEY INTELLIGENCE:**\n{survey_context}\n\n"
                            f"**🔍 REAL-TIME INTELLIGENCE:**\n{data[intelligence_key]}"
                        )
            
            print("✅ Survey data integration complete")
            
        except Exception as e:
            print(f"⚠️ Survey integration failed: {str(e)[:100]}")
        
        return data