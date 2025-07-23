#!/usr/bin/env python3
import re
import os
import sys
import argparse
import requests
import urllib3
from bs4 import BeautifulSoup
from ddgs import DDGS
import json
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import concurrent.futures
import time
import tiktoken
import subprocess
import platform
import asyncio
import aiohttp
from concurrent.futures import ThreadPoolExecutor, as_completed

from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableSequence
from langchain_community.llms import Ollama



# Enhanced modules with ultra-tactical professional execution focus (18 slides)
ROADMAP_MODULES = {
    "strategic_foundation": {
        "slides": [1, 2, 3],
        "headers": {
            1: "Campaign Strategy & Current Political Positioning",
            2: "Narrative Framework & Real-Time Messaging Strategy", 
            3: "Caste Engineering & Social Coalition Architecture"
        }
    },
    "tactical_execution": {
        "slides": [4, 5, 6],
        "headers": {
            4: "Alliance Management & Seat Sharing Negotiations",
            5: "Regional Warfare Strategy & Ground Campaign Operations",
            6: "Digital Ecosystem & Brand Warfare Strategy"
        }
    },
    "demographic_warfare": {
        "slides": [7, 8, 9],
        "headers": {
            7: "Women & Youth Vote Strategy",
            8: "Education Issue Reframe & Policy Warfare",
            9: "Symbolic Leadership Actions & Image Management"
        }
    },
    "communication_operations": {
        "slides": [10, 11, 12],
        "headers": {
            10: "Influencers & Speech Coaching Operations",
            11: "Counter-Narrative Playbook & Opposition Neutralization",
            12: "Media & Content Plan - Information Warfare"
        }
    },
    "operational_warfare": {
        "slides": [13, 14, 15],
        "headers": {
            13: "Candidate Selection Methodology & Cadre War Machine",
            14: "Manifesto Engineering & Policy Commitment Strategy",
            15: "Command Center Operations & Intelligence Warfare"
        }
    },
    "victory_framework": {
        "slides": [16, 17, 18],
        "headers": {
            16: "Resource Mobilization & Financial War Chest Strategy",
            17: "Victory Timeline & Phase-wise Battle Plan",
            18: "Victory Metrics & Battle Contingency Operations"
        }
    },
    "digital_warfare_ecosystem": {
        "slides": [19, 20, 21, 22],
        "headers": {
            19: "Social Media Intelligence & Platform Strategy",
            20: "Influencer Ecosystem & Community Mobilization",
            21: "Viral Content & Hashtag Warfare Strategy",
            22: "Digital Analytics & Social Listening Operations"
        }
    },
    "micro_targeting_campaigns": {
        "slides": [23, 24, 25, 26],
        "headers": {
            23: "Demographic-Specific Social Campaigns",
            24: "Regional Language & Cultural Content Strategy",
            25: "Opposition Counter-Narrative Digital Operations",
            26: "Crisis Management & Rapid Response Digital Protocols"
        }
    }

}

# Enhanced token limits for comprehensive content extraction
TOKEN_LIMITS = {
    "web_search_content": 1500,     # Increased for richer content
    "historical_analysis": 800,     # Enhanced for deeper analysis
    "sentiment_analysis": 600,      # More detailed sentiment insights
    "events_analysis": 600,         # Comprehensive event coverage
    "demographic_analysis": 600,    # Detailed demographic insights
    "slide_generation": 2500,       # Extended for comprehensive slides
    "context_buffer": 800,          # Larger context window
    "social_media_analysis": 1000,  # Enhanced social media insights
    "influencer_analysis": 800,     # Detailed influencer profiles
    "hashtag_analysis": 600,        # Comprehensive hashtag analysis
    "campaign_analysis": 800,       # Enhanced campaign strategies
    "audience_analysis": 700,       # Detailed audience insights
    "regional_content": 1000,       # State-specific content analysis
    "multilingual_content": 1200    # Enhanced multilingual processing
}

# State-wise language mapping for regional content crawling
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

# Enhanced news sources categorized by type and language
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

class OllamaRoadmapEngine:
    # Class-level constants for state language mapping and enhanced news sources
    STATE_LANGUAGE_MAPPING = STATE_LANGUAGE_MAPPING
    ENHANCED_NEWS_SOURCES = ENHANCED_NEWS_SOURCES
    TOKEN_LIMITS = TOKEN_LIMITS
    
    def __init__(self,
                 model_name: str = "political-llama-3.1-8b",
                 sample_file: str = None,
                 db_path: str = "political_data.db",
                 temperature: float = 0.7,
                 base_url: str = "http://localhost:11434",
                 finetuned_model_path: str = "political-llama-3.1-8b-working"):
        
        self.model_name = model_name
        self.base_url = base_url
        self.finetuned_model_path = finetuned_model_path
        
        # Setup fine-tuned model in Ollama if not already exists
        self._setup_finetuned_model()
        
        # Check Ollama connection and model availability
        self._verify_ollama_setup()
        
        # Initialize Ollama LLM with optimized parameters for political analysis
        self.llm = Ollama(
            model=self.model_name,  # Use the potentially updated model name
            base_url=base_url,
            temperature=temperature,
            num_predict=2000,  # Increased for comprehensive political analysis
            top_k=40,
            top_p=0.9,
            repeat_penalty=1.1,
            stop=["</s>", "<|end|>", "<|endoftext|>", "<|eot_id|>"]  # Added fine-tuned model stop tokens
        )
        
        # Token management
        try:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        except:
            self.tokenizer = None
        
        # Initialize database
        self.db_path = db_path
        self._setup_database()
        
        # Load and compress sample data
        if sample_file:
            self.sample_slides = self._load_and_compress_sample(sample_file)
        else:
            self.sample_slides = {}
        
        # Setup chains with token awareness
        self._setup_token_aware_chains()
        
        # Data collection status
        self.data_collected = {
            "historical": False,
            "sentiment": False,
            "current_events": False,
            "demographic": False
        }

    def _setup_finetuned_model(self):
        """Setup the fine-tuned model in Ollama"""
        print("🔧 Setting up fine-tuned political model...")
        
        # Check if the fine-tuned model directory exists
        if not os.path.exists(self.finetuned_model_path):
            print(f"❌ Fine-tuned model directory not found: {self.finetuned_model_path}")
            print("Using default model instead...")
            self.model_name = "llama3.1:8b"
            return
        
        # Check if model is already created in Ollama
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [model["name"] for model in models]
                
                if self.model_name in model_names:
                    print(f"✅ Fine-tuned model '{self.model_name}' already exists in Ollama")
                    return
        except:
            pass
        
        # Create the model from Modelfile
        modelfile_path = os.path.join(self.finetuned_model_path, "Modelfile")
        if os.path.exists(modelfile_path):
            print(f"📦 Creating fine-tuned model '{self.model_name}' in Ollama...")
            try:
                # Change to the model directory to ensure relative paths work
                original_cwd = os.getcwd()
                os.chdir(self.finetuned_model_path)
                
                # Use subprocess to call ollama create
                result = subprocess.run([
                    "ollama", "create", self.model_name, "-f", "Modelfile"
                ], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
                
                # Restore original working directory
                os.chdir(original_cwd)
                
                if result.returncode == 0:
                    print(f"✅ Successfully created fine-tuned model '{self.model_name}'")
                else:
                    print(f"❌ Failed to create model: {result.stderr}")
                    print("Using default model instead...")
                    self.model_name = "llama3.1:8b"
                    
            except subprocess.TimeoutExpired:
                print("⏰ Model creation timed out. Using default model...")
                self.model_name = "llama3.1:8b"
                os.chdir(original_cwd)
            except FileNotFoundError:
                print("❌ Ollama CLI not found. Please ensure Ollama is installed and in PATH.")
                print("Using default model instead...")
                self.model_name = "llama3.1:8b"
            except Exception as e:
                print(f"❌ Error creating model: {e}")
                print("Using default model instead...")
                self.model_name = "llama3.1:8b"
                os.chdir(original_cwd)
        else:
            print(f"❌ Modelfile not found in {self.finetuned_model_path}")
            print("Using default model instead...")
            self.model_name = "llama3.1:8b"

    def test_finetuned_model(self, test_prompt: str = "Analyze the current political situation in Indian politics.") -> str:
        """Test the fine-tuned model with a political analysis prompt"""
        try:
            print(f"🧪 Testing fine-tuned model '{self.model_name}'...")
            print(f"📝 Test prompt: {test_prompt}")
            
            response = self.llm.invoke(test_prompt)
            
            print("✅ Fine-tuned model response:")
            print("-" * 50)
            print(response)
            print("-" * 50)
            
            return response
            
        except Exception as e:
            print(f"❌ Error testing fine-tuned model: {e}")
            return f"Error: {e}"

    def switch_model(self, model_name: str, reinitialize: bool = True) -> bool:
        """Switch to a different model (useful for comparing original vs fine-tuned)"""
        try:
            print(f"🔄 Switching from '{self.model_name}' to '{model_name}'...")
            
            old_model = self.model_name
            self.model_name = model_name
            
            if reinitialize:
                # Reinitialize the LLM with the new model
                self.llm = Ollama(
                    model=self.model_name,
                    base_url=self.base_url,
                    temperature=0.7,
                    num_predict=2000,
                    top_k=40,
                    top_p=0.9,
                    repeat_penalty=1.1,
                    stop=["</s>", "<|end|>", "<|endoftext|>", "<|eot_id|>"]
                )
            
            print(f"✅ Successfully switched to model '{self.model_name}'")
            return True
            
        except Exception as e:
            print(f"❌ Failed to switch model: {e}")
            self.model_name = old_model  # Revert to previous model
            return False

    def get_model_info(self) -> dict:
        """Get information about the currently loaded model"""
        return {
            "model_name": self.model_name,
            "base_url": self.base_url,
            "is_finetuned": "political-llama" in self.model_name.lower(),
            "finetuned_model_path": getattr(self, 'finetuned_model_path', None)
        }

    def _verify_ollama_setup(self):
        """Verify Ollama is running and model is available"""
        try:
            # Check if Ollama is running
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code != 200:
                raise Exception("Ollama server not responding")
            
            # Check if requested model is available
            models = response.json().get("models", [])
            model_names = [model["name"] for model in models]
            
            # Handle both exact match and :latest tag variants
            model_found = (self.model_name in model_names or 
                          f"{self.model_name}:latest" in model_names)
            
            if not model_found:
                print(f"🔄 Model '{self.model_name}' not found. Available models:")
                for model in model_names:
                    print(f"   - {model}")
                
                # Try to pull the model
                print(f"📥 Attempting to pull '{self.model_name}'...")
                self._pull_model()
            else:
                print(f"✅ Ollama model '{self.model_name}' ready")
                self._print_model_info()
                
        except requests.exceptions.RequestException:
            print("❌ Ollama not running. Please start Ollama:")
            print("   Windows: Start Ollama from Start Menu")
            print("   macOS: Run 'ollama serve' in terminal")
            print("   Linux: Run 'systemctl start ollama' or 'ollama serve'")
            sys.exit(1)
        except Exception as e:
            print(f"❌ Ollama setup error: {e}")
            sys.exit(1)

    def _pull_model(self):
        """Pull model if not available"""
        try:
            print(f"📥 Pulling model '{self.model_name}' (this may take a few minutes)...")
            
            # Start the pull
            response = requests.post(
                f"{self.base_url}/api/pull",
                json={"name": self.model_name},
                stream=True,
                timeout=1800  # 30 minutes timeout
            )
            
            if response.status_code == 200:
                for line in response.iter_lines():
                    if line:
                        data = json.loads(line)
                        if "status" in data:
                            if "total" in data and "completed" in data:
                                pct = (data["completed"] / data["total"]) * 100
                                print(f"\r📥 Progress: {pct:.1f}%", end="", flush=True)
                            elif data["status"] == "success":
                                print(f"\n✅ Model '{self.model_name}' successfully downloaded!")
                                break
            else:
                raise Exception(f"Failed to pull model: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Failed to pull model '{self.model_name}': {e}")
            print("\nTry manually:")
            print(f"   ollama pull {self.model_name}")
            sys.exit(1)

    def _print_model_info(self):
        """Print model information"""
        try:
            response = requests.post(
                f"{self.base_url}/api/show",
                json={"name": self.model_name},
                timeout=10
            )
            
            if response.status_code == 200:
                info = response.json()
                if "details" in info:
                    details = info["details"]
                    print(f"📊 Model: {self.model_name}")
                    print(f"   Size: ~{details.get('size', 'Unknown')} bytes")
                    print(f"   Family: {details.get('family', 'Unknown')}")
                    print(f"   Parameters: {details.get('parameter_size', 'Unknown')}")
        except:
            pass  # Silent failure for model info

    def _count_tokens(self, text: str) -> int:
        """Estimate token count"""
        if self.tokenizer:
            return len(self.tokenizer.encode(text))
        else:
            # Rough estimation: 1 token ≈ 4 characters
            return len(text) // 4

    def _truncate_to_tokens(self, text: str, max_tokens: int) -> str:
        """Truncate text to fit within token limit"""
        if self._count_tokens(text) <= max_tokens:
            return text
        
        # Binary search to find optimal truncation point
        words = text.split()
        left, right = 0, len(words)
        
        while left < right:
            mid = (left + right + 1) // 2
            candidate = " ".join(words[:mid])
            if self._count_tokens(candidate) <= max_tokens:
                left = mid
            else:
                right = mid - 1
        
        return " ".join(words[:left]) + "..."

    def _setup_database(self):
        """Create lightweight political database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Simplified tables for token efficiency
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analysis_cache (
                id INTEGER PRIMARY KEY,
                query_hash TEXT UNIQUE,
                analysis_type TEXT,
                content TEXT,
                tokens_used INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS generation_log (
                id INTEGER PRIMARY KEY,
                party TEXT,
                election TEXT,
                state TEXT,
                module_name TEXT,
                slide_number INTEGER,
                tokens_used INTEGER,
                status TEXT,
                model_used TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Social media analytics tracking table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS social_media_analytics (
                id INTEGER PRIMARY KEY,
                party TEXT,
                election TEXT,
                state TEXT,
                category TEXT,
                influencers_found INTEGER,
                hashtags_found INTEGER,
                campaigns_generated INTEGER,
                analysis_quality TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()

    def _setup_token_aware_chains(self):
        """Setup chains with tactical execution focus"""
        
        # Ultra-detailed slide generation template for professional tactical execution
        slide_template = """You are a senior political strategist creating a tactical execution roadmap based on CURRENT political intelligence for a professional political campaign.

REAL-TIME INTELLIGENCE BRIEFING:
Recent Developments: {recent_developments}
Current Controversies: {current_controversies}  
Electoral Dynamics: {electoral_dynamics}
Policy Announcements: {policy_announcements}
Ground Sentiment: {ground_sentiment}
Regional Issues: {regional_issues}
Opposition Activities: {opposition_activities}

SOCIAL MEDIA INTELLIGENCE BRIEFING:
Social Media Strategy: {social_media_strategy}
Influencer Intelligence: {influencer_intelligence}
Hashtag Trends: {hashtag_trends}
Target Audience Analysis: {target_audience_analysis}
Social Campaigns: {social_campaigns}
Platform Analytics: {platform_analytics}

TACTICAL REFERENCE:
{sample_text}

MISSION: Create ultra-detailed tactical execution plan for "{header}" - {party}'s {election} campaign {scope} based on CURRENT political climate and SOCIAL MEDIA intelligence.

EXECUTION REQUIREMENTS:
- 1500-2000 words with granular tactical details based on RECENT developments
- Address CURRENT controversies with specific response strategies
- Include branded initiatives with memorable names and detailed implementation
- INCORPORATE social media strategies, influencer collaborations, and hashtag campaigns
- You can suggest creating specific apps, events, programs, social media campaigns with timelines
- Respond to LATEST opposition activities with counter-strategies
- Provide micro-level caste/community strategies with vote-share targets
- Include SOCIAL MEDIA execution schedules and influencer engagement plans
- War room operational procedures with roles and responsibilities
- Risk mitigation with specific contingency triggers
- Success metrics with precise measurement methods including SOCIAL MEDIA KPIs

FORMAT STRUCTURE:
**{header}**

**Current Political Context & Opportunity Assessment**
[1-2 sentences on current developments and strategic implications]

**Tactical Execution Framework**
[Detailed operational plan with specific branded initiatives including SOCIAL MEDIA campaigns]

**Social Media Strategy Implementation**
[Detailed influencer collaboration, hashtag campaigns, platform-specific strategies]

**Micro-Implementation Strategy**
[Granular execution details with specific roles, costs, timelines, and SOCIAL MEDIA schedules]

**Opposition Counter-Strategy** 
[Specific responses to current opposition activities and threats including DIGITAL warfare]

**Community Micro-Targeting**
[Caste/community specific strategies with vote-share projections and SOCIAL MEDIA targeting]

**Daily Implementation Schedule**
[Day-by-day execution plan with milestones including SOCIAL MEDIA calendar]

**War Room Operations & Monitoring**
[Real-time tracking systems and adjustment protocols including SOCIAL MEDIA monitoring]

**Success Metrics & Performance Tracking**
[Specific KPIs with measurement methodology and trigger points including SOCIAL MEDIA analytics]

**Risk Mitigation & Contingency Plans**
[Threat assessment with specific response protocols including SOCIAL MEDIA crisis management]

[Begin ultra-comprehensive tactical analysis with professional consultant-level detail including comprehensive social media strategy]"""
        
        self.slide_prompt = PromptTemplate(
            template=slide_template,
            input_variables=[
                "recent_developments", "current_controversies", "electoral_dynamics", 
                "policy_announcements", "ground_sentiment", "regional_issues", 
                "opposition_activities", "demographic_intelligence", "education_sentiment",
                "media_landscape", "social_media_strategy", "influencer_intelligence",
                "hashtag_trends", "target_audience_analysis", "social_campaigns", 
                "platform_analytics", "sample_text", "header", 
                "party", "election", "scope"
            ]
        )
        
        # Ultra-enhanced analysis template for professional tactical insights
        analysis_template = """Analyze this political intelligence for ultra-detailed tactical campaign execution:

CURRENT POLITICAL INTELLIGENCE:
{content}

PROFESSIONAL TACTICAL ANALYSIS FRAMEWORK:
1. **Immediate Tactical Opportunities** - Specific actions to take within 48-72 hours
2. **Opposition Vulnerability Assessment** - Exploitable weaknesses and tactical openings
3. **Community Micro-Targeting Strategy** - Granular demographic strategies with vote-share projections
4. **Resource Optimization Matrix** - Precise budget allocation for maximum ROI
5. **Timeline Critical Path Analysis** - Mission-critical sequences and dependencies
6. **Risk-Threat Assessment Grid** - Probability-impact analysis with mitigation protocols
7. **Success Measurement Framework** - Quantifiable KPIs with real-time tracking systems
8. **Tactical Pivot Mechanisms** - Pre-planned adjustment triggers and alternative strategies

Provide ultra-detailed tactical intelligence analysis (600-800 words) with specific actionable recommendations, budget estimates, timeline milestones, and measurable outcomes:"""
        
        self.analysis_prompt = PromptTemplate(
            template=analysis_template,
            input_variables=["content"]
        )

    def _load_and_compress_sample(self, path: str) -> Dict:
        """Load and compress sample data efficiently"""
        with open(path, encoding="utf-8") as f:
            text = f.read()
        
        pattern = re.compile(r"Slide\s+(\d+):(.*?)(?=(?:Slide\s+\d+:)|\Z)", re.S)
        slides = {}
        
        for num, body in pattern.findall(text):
            slide_num = int(num)
            # Extract key strategic points
            compressed = self._extract_strategic_points(body.strip())
            # Ensure it fits token limits for context
            compressed = self._truncate_to_tokens(compressed, 400)
            slides[slide_num] = compressed
            
        return slides

    def _extract_strategic_points(self, text: str) -> str:
        """Extract strategic points from sample text"""
        lines = text.split('\n')
        strategic_points = []
        
        for line in lines:
            line = line.strip()
            if (line and 
                (line.startswith('•') or 
                 line.startswith('-') or
                 ':' in line[:80] or
                 any(keyword in line.lower()[:150] for keyword in 
                     ['strategy', 'target', 'focus', 'approach', 'framework', 
                      'coalition', 'campaign', 'messaging', 'mobilization']))):
                strategic_points.append(line[:200])
                if len(strategic_points) >= 8:
                    break
        
        return '\n'.join(strategic_points)

    def _enhanced_web_search(self, query: str, max_results: int = 8, state: str = None) -> str:
        """Enhanced web search with multilingual support and comprehensive content extraction"""
        try:
            segments = []
            
            # Get state-specific language preferences
            language_config = self.STATE_LANGUAGE_MAPPING.get(state, {}) if state else {}
            preferred_domains = language_config.get("domains", [])
            primary_language = language_config.get("primary", "english")
            
            # Enhanced search with language-specific terms
            if state and primary_language != "english":
                # Add regional language terms to search
                regional_query = f"{query} {state} {primary_language}"
                search_results = DDGS().text(regional_query, num_results=max_results)
            else:
                search_results = DDGS().text(query, num_results=max_results)
            
            # Prioritize sources based on relevance and language
            prioritized_results = self._prioritize_search_results(search_results, preferred_domains, state)
            
            for result in prioritized_results:
                snippet = result.get("body", "")
                url = result.get("href", "")
                title = result.get("title", "")
                
                # Enhanced content extraction with multilingual support
                extracted_content = self._extract_enhanced_content(url, title, snippet, primary_language)
                if extracted_content:
                    segments.append(extracted_content)
            
            combined = "\n\n---MULTILINGUAL SOURCE BREAK---\n\n".join(segments)
            return self._truncate_to_tokens(combined, self.TOKEN_LIMITS["web_search_content"])
            
        except Exception as e:
            return f"Enhanced search error for '{query}': {str(e)[:150]}"

    def _prioritize_search_results(self, search_results: List[Dict], preferred_domains: List[str], state: str) -> List[Dict]:
        """Prioritize search results based on domain relevance and credibility"""
        prioritized = []
        regular = []
        
        for result in search_results:
            url = result.get("href", "").lower()
            
            # Check if result is from preferred regional domains
            is_preferred = any(domain in url for domain in preferred_domains)
            
            # Check if result is from credible news sources
            is_credible_news = any(source in url for source in 
                self.ENHANCED_NEWS_SOURCES["national_english"] + 
                self.ENHANCED_NEWS_SOURCES["national_hindi"] + 
                self.ENHANCED_NEWS_SOURCES["regional_specialized"])
            
            # Check for state-specific content
            is_state_specific = state and state.lower().replace(" ", "") in url
            
            if is_preferred or is_state_specific:
                prioritized.insert(0, result)  # Highest priority
            elif is_credible_news:
                prioritized.append(result)      # Medium priority
            else:
                regular.append(result)          # Lower priority
        
        return prioritized + regular

    def _extract_enhanced_content(self, url: str, title: str, snippet: str, language: str) -> str:
        """Enhanced content extraction with multilingual processing"""
        try:
            # Enhanced headers for better crawling
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5,hi;q=0.3',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
            
            # Suppress SSL warnings for better output readability
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            
            response = requests.get(url, timeout=12, headers=headers, verify=False)
            if response.status_code != 200:
                return self._format_snippet_content(title, snippet, url, language)
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Remove unwanted elements
            for unwanted in soup(["script", "style", "nav", "footer", "header", "aside", "advertisement"]):
                unwanted.decompose()
            
            # Enhanced content selectors for different site types
            content_selectors = [
                # News article selectors
                'article', '.story-content', '.article-content', '.post-content', 
                '.news-content', '.main-content', '.content-body', 
                # Regional site selectors
                '.story-body', '.news-detail', '.article-body', '.content-area',
                # Blog and analysis selectors
                '.entry-content', '.post-body', '.article-text', '.main-article',
                # Generic content selectors
                'main', '.content', '#content', '.container', '.wrapper'
            ]
            
            extracted_content = ""
            for selector in content_selectors:
                elements = soup.select(selector)
                if elements:
                    for element in elements[:2]:  # Process first 2 matching elements
                        paragraphs = element.find_all('p')
                        content_paragraphs = [
                            p.get_text().strip() 
                            for p in paragraphs 
                            if len(p.get_text().strip()) > 50
                        ][:4]  # Get first 4 substantial paragraphs
                        
                        if content_paragraphs:
                            extracted_content = '\n'.join(content_paragraphs)
                            break
                    
                    if extracted_content:
                        break
            
            # Fallback to general paragraph extraction
            if not extracted_content:
                paragraphs = soup.find_all('p')
                content_paragraphs = [
                    p.get_text().strip() 
                    for p in paragraphs 
                    if len(p.get_text().strip()) > 50
                ][:3]
                
                if content_paragraphs:
                    extracted_content = '\n'.join(content_paragraphs)
            
            if extracted_content:
                # Clean and format the content
                cleaned_content = self._clean_extracted_content(extracted_content)
                return self._format_extracted_content(title, cleaned_content, url, language)
            else:
                return self._format_snippet_content(title, snippet, url, language)
                
        except Exception as e:
            # Fallback to snippet on any error
            return self._format_snippet_content(title, snippet, url, language)

    def _clean_extracted_content(self, content: str) -> str:
        """Clean extracted content from HTML artifacts and formatting issues"""
        import re
        
        # Remove HTML entities
        content = content.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&quot;', '"')
        content = content.replace('&lt;', '<').replace('&gt;', '>').replace('&apos;', "'")
        
        # Remove extra whitespace
        content = re.sub(r'\s+', ' ', content)
        content = re.sub(r'\n\s*\n', '\n\n', content)
        
        # Remove common unwanted phrases
        unwanted_phrases = [
            'Subscribe to our newsletter', 'Follow us on', 'Share this article',
            'Read more:', 'Also read:', 'Download our app', 'Join our WhatsApp group',
            'Advertisement', 'ADVERTISEMENT', 'Sponsored content', 'Promoted content'
        ]
        
        for phrase in unwanted_phrases:
            content = content.replace(phrase, '')
        
        return content.strip()

    def _format_extracted_content(self, title: str, content: str, url: str, language: str) -> str:
        """Format extracted content with metadata"""
        source_domain = url.split('/')[2] if len(url.split('/')) > 2 else url
        language_marker = f"[{language.upper()}]" if language != "english" else "[NEWS]"
        
        formatted_content = f"{language_marker} {title}\nSource: {source_domain}\n\n{content}"
        return self._truncate_to_tokens(formatted_content, 500)

    def _format_snippet_content(self, title: str, snippet: str, url: str, language: str) -> str:
        """Format snippet content with metadata"""
        source_domain = url.split('/')[2] if len(url.split('/')) > 2 else url
        language_marker = f"[{language.upper()}-SNIPPET]" if language != "english" else "[SNIPPET]"
        
        formatted_content = f"{language_marker} {title}\nSource: {source_domain}\n\n{snippet}"
        return self._truncate_to_tokens(formatted_content, 300)

    def _collect_regional_multilingual_content(self, query: str, state: str, party: str) -> str:
        """Collect content from regional and multilingual sources"""
        if not state or state not in STATE_LANGUAGE_MAPPING:
            return self._enhanced_web_search(query, max_results=4, state=state)
        
        language_config = STATE_LANGUAGE_MAPPING[state]
        primary_language = language_config.get("primary", "english")
        preferred_domains = language_config.get("domains", [])
        
        print(f"   🌐 Collecting {primary_language} content for {state}...")
        
        segments = []
        
        # Enhanced regional search strategies
        regional_queries = [
            f"{query} {state} {primary_language}",
            f"{query} {state} site:{'|'.join(preferred_domains[:3])}",  # Domain-specific search
            f"{party} {state} {primary_language} latest news"
        ]
        
        # Collect from multiple regional query variations
        with ThreadPoolExecutor(max_workers=3) as executor:
            future_to_query = {
                executor.submit(self._enhanced_regional_search, rq, state, primary_language): rq
                for rq in regional_queries
            }
            
            for future in as_completed(future_to_query):
                try:
                    result = future.result(timeout=15)
                    if result and len(result.strip()) > 100:
                        segments.append(result)
                except:
                    continue
        
        combined_regional_content = "\n\n---REGIONAL CONTENT BREAK---\n\n".join(segments)
        return self._truncate_to_tokens(combined_regional_content, self.TOKEN_LIMITS["regional_content"])

    def _enhanced_regional_search(self, query: str, state: str, language: str) -> str:
        """Enhanced search specifically for regional content"""
        try:
            # Use enhanced web search with regional preferences
            return self._enhanced_web_search(query, max_results=3, state=state)
        except Exception as e:
            return f"Regional search error for {language}: {str(e)[:100]}"

    def _collect_multilingual_social_media_content(self, category: str, queries: List[str], 
                                                 party: str, state: str) -> str:
        """Collect social media content with multilingual support"""
        if not state or state not in STATE_LANGUAGE_MAPPING:
            return self._collect_social_media_intelligence(category, queries, party, state)
        
        language_config = STATE_LANGUAGE_MAPPING[state]
        primary_language = language_config.get("primary", "english")
        
        print(f"   📱 Collecting {primary_language} social media intelligence for {category}...")
        
        # Enhanced multilingual social media queries
        multilingual_queries = []
        for query in queries[:3]:  # Limit base queries
            multilingual_queries.extend([
                f"{query} {primary_language}",
                f"{query} {state} {primary_language} social media",
                f"{query} {state} regional influencers {primary_language}"
            ])
        
        # Collect using enhanced search
        segments = []
        for query in multilingual_queries[:6]:  # Limit total queries for performance
            try:
                result = self._fast_web_search(query, state=state)
                if result and len(result.strip()) > 50:
                    segments.append(result)
                time.sleep(0.5)
            except:
                continue
        
        combined_content = "\n\n---MULTILINGUAL SOCIAL MEDIA BREAK---\n\n".join(segments)
        if combined_content.strip():
            return self._create_multilingual_social_media_analysis(
                combined_content, category, party, state, primary_language
            )
        else:
            return f"Limited {category.replace('_', ' ')} intelligence in {primary_language} - expanding search scope."

    def _create_multilingual_social_media_analysis(self, content: str, analysis_type: str, 
                                                 party: str, state: str, language: str) -> str:
        """Create specialized multilingual social media analysis"""
        try:
            multilingual_prompt = f"""Analyze the following multilingual social media intelligence for {party} in {state} (Primary language: {language}):

MULTILINGUAL SOCIAL MEDIA INTELLIGENCE:
{content}

ENHANCED MULTILINGUAL ANALYSIS FRAMEWORK:
1. **Language-Specific Content Performance** - How {language} content performs vs English
2. **Regional Social Media Patterns** - {state}-specific engagement trends
3. **Cultural Context Integration** - Local cultural references and sentiment
4. **Cross-Language Strategy** - Optimal language mix for maximum reach
5. **Regional Influencer Landscape** - Key voices in {language} social media
6. **Local Hashtag Trends** - Regional trending topics and political hashtags
7. **Cultural Sensitivity Analysis** - Regional sensitivities and opportunities
8. **Multilingual Campaign Optimization** - Language-specific content strategies

Provide detailed multilingual social media analysis (500-600 words) with {language}-specific insights and cross-cultural recommendations:"""
            
            analysis = self.llm.invoke(multilingual_prompt)
            
            # Add multilingual specific markers
            timestamped_analysis = f"[{language.upper()} SOCIAL MEDIA INTELLIGENCE - {datetime.now().strftime('%B %Y')}]\n\n{analysis}"
            
            max_tokens = self.TOKEN_LIMITS.get("multilingual_content", 1200)
            return self._truncate_to_tokens(timestamped_analysis, max_tokens)
            
        except Exception as e:
            return f"Multilingual social media analysis error for {analysis_type}: {str(e)[:200]}"

    def collect_comprehensive_data(self, party: str, election: str, state: str = None) -> Dict:
        """Async enhanced real-time political intelligence collection"""
        print("🔍 ASYNC REAL-TIME POLITICAL INTELLIGENCE COLLECTION")
        print("=" * 60)
        
        current_year = datetime.now().year
        current_month = datetime.now().strftime("%B %Y")
        
        # All intelligence categories for parallel processing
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
            "regional_issues": self._get_regional_intelligence_queries(state, party, current_year),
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
                f"Facebook political advertising {party} {state or 'India'} spend analysis",
                f"Instagram political content {party} {state or 'India'} engagement metrics",
                f"Twitter political discussions {party} {state or 'India'} sentiment analysis",
                f"YouTube political videos {party} {state or 'India'} view statistics",
                f"WhatsApp political messaging {party} {state or 'India'} reach analysis"
            ]
        }
        
        print(f"📅 Collecting intelligence for {current_month}")
        print(f"🚀 Parallel processing {len(intelligence_categories)} categories")
        
        # Parallel processing of all categories
        start_time = time.time()
        data = self._collect_data_parallel(intelligence_categories, party, state)
        end_time = time.time()
        
        print(f"✅ Data collection completed in {end_time - start_time:.2f} seconds")
        
        return data

    def _collect_data_parallel(self, categories: Dict, party: str, state: str) -> Dict:
        """Collect data using parallel processing for maximum speed"""
        data = {}
        
        # Use ThreadPoolExecutor for I/O bound web scraping
        with ThreadPoolExecutor(max_workers=12) as executor:  # Optimal for web scraping
            # Submit all category collection tasks
            future_to_category = {
                executor.submit(self._collect_category_data_fast, category, queries, party, state): category
                for category, queries in categories.items()
            }
            
            # Process completed tasks as they finish
            for future in as_completed(future_to_category):
                category = future_to_category[future]
                try:
                    result = future.result(timeout=30)  # 30 second timeout per category
                    data[category] = result
                    print(f"   ✅ {category.replace('_', ' ').title()}: {len(result)} chars")
                except Exception as e:
                    data[category] = f"Parallel collection failed for {category}: {str(e)[:100]}"
                    print(f"   ❌ {category.replace('_', ' ').title()}: Error - {str(e)[:50]}")
        
        return data

    def _collect_category_data_fast(self, category: str, queries: List[str], party: str, state: str) -> str:
        """Enhanced fast data collection for a single category with multilingual and regional support"""
        
        # Special handling for social media intelligence categories with multilingual support
        if category in ["social_media_strategy", "influencer_intelligence", "hashtag_trends", 
                       "target_audience_analysis", "social_campaigns", "platform_analytics"]:
            return self._collect_multilingual_social_media_content(category, queries, party, state)
        
        # Special handling for regional issues with multilingual content
        if category == "regional_issues" and state:
            return self._collect_regional_multilingual_content(
                f"regional political issues {party} {state}", state, party
            )
        
        # Enhanced general category collection with multilingual support
        category_content = []
        
        # Get language configuration for the state
        language_config = self.STATE_LANGUAGE_MAPPING.get(state, {}) if state else {}
        primary_language = language_config.get("primary", "english")
        
        # Parallel search execution within category with multilingual queries
        enhanced_queries = self._create_multilingual_queries(queries, state, party, primary_language)
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            future_to_query = {
                executor.submit(self._enhanced_category_search, query, state): query
                for query in enhanced_queries[:6]  # Increased limit for better content
            }
            
            for future in as_completed(future_to_query):
                query = future_to_query[future]
                try:
                    search_result = future.result(timeout=12)  # Increased timeout for better content extraction
                    if search_result and len(search_result.strip()) > 100:
                        category_content.append(search_result)
                except Exception as e:
                    # Silent failure for individual searches to maintain speed
                    pass
        
        # Process and analyze collected content with multilingual context
        combined_content = "\n\n---INTELLIGENCE BREAK---\n\n".join(category_content)
        if combined_content.strip():
            return self._create_enhanced_real_time_analysis(
                combined_content, category, party, state, primary_language
            )
        else:
            language_note = f" in {primary_language}" if primary_language != "english" else ""
            return f"Limited current {category.replace('_', ' ')} intelligence{language_note} - monitoring for updates."

    def _create_multilingual_queries(self, base_queries: List[str], state: str, party: str, language: str) -> List[str]:
        """Create enhanced multilingual queries for better regional coverage"""
        enhanced_queries = []
        
        for query in base_queries[:4]:  # Limit base queries
            enhanced_queries.append(query)  # Original query
            
            if state and language != "english":
                # Add regional language variations
                enhanced_queries.extend([
                    f"{query} {language}",
                    f"{query} {state} {language} regional",
                    f"{party} {state} {language} news"
                ])
        
        return enhanced_queries

    def _enhanced_category_search(self, query: str, state: str) -> str:
        """Enhanced search with regional and multilingual support"""
        try:
            return self._fast_web_search(query, state=state)
        except Exception as e:
            return f"Enhanced search error: {str(e)[:100]}"

    def _create_enhanced_real_time_analysis(self, content: str, analysis_type: str, 
                                          party: str, state: str, language: str) -> str:
        """Create enhanced real-time analysis with multilingual context"""
        if not content or len(content.strip()) < 50:
            return f"Limited {analysis_type.replace('_', ' ')} data for enhanced analysis."
        
        try:
            # Enhanced prompt with multilingual and regional context
            enhanced_prompt = f"""Analyze the following enhanced multilingual political intelligence for {party} in {state or 'India'} (Primary language: {language}):

ENHANCED MULTILINGUAL INTELLIGENCE:
{content}

COMPREHENSIVE STRATEGIC ANALYSIS FRAMEWORK:
1. **Immediate Tactical Opportunities** - Specific actions based on current developments
2. **Regional Cultural Context** - {state}-specific cultural and linguistic considerations
3. **Multilingual Strategy Integration** - Optimal use of {language} vs English content
4. **Opposition Vulnerability Assessment** - Exploitable weaknesses and tactical openings
5. **Community Micro-Targeting Strategy** - Granular demographic strategies with regional focus
6. **Resource Optimization Matrix** - Precise budget allocation for regional campaigns
7. **Timeline Critical Path Analysis** - Mission-critical sequences for {state}
8. **Risk-Threat Assessment Grid** - Regional-specific threats and mitigation protocols
9. **Cross-Cultural Communication Strategy** - Language-appropriate messaging frameworks
10. **Success Measurement Framework** - Quantifiable KPIs with regional benchmarks

Provide ultra-detailed tactical intelligence analysis (700-900 words) with specific actionable recommendations for {state}, incorporating {language} language strategies, cultural insights, and measurable outcomes:"""
            
            analysis = self.llm.invoke(enhanced_prompt)
            
            # Add enhanced metadata with language and regional context
            timestamped_analysis = f"[{language.upper()} ENHANCED INTELLIGENCE - {state or 'NATIONAL'} - {datetime.now().strftime('%B %Y')}]\n\n{analysis}"
            
            max_tokens = self.TOKEN_LIMITS.get(f"{analysis_type}_analysis", 800)
            return self._truncate_to_tokens(timestamped_analysis, max_tokens)
            
        except Exception as e:
            return f"Enhanced multilingual analysis generation error for {analysis_type}: {str(e)[:200]}"

    def _collect_social_media_intelligence(self, category: str, queries: List[str], party: str, state: str) -> str:
        """Specialized collection for social media intelligence categories"""
        print(f"   🔍 Collecting {category.replace('_', ' ')} intelligence...")
        
        current_year = datetime.now().year
        
        try:
            if category == "influencer_intelligence":
                # Discover influencers and analyze their impact
                influencers = self._discover_social_media_influencers(party, state, current_year)
                
                # Analyze influencer data
                influencer_analysis = self._analyze_influencer_data(influencers, party, state)
                
                # Log analytics (without election parameter that's not available here)
                self._log_social_media_analytics(party, "unknown", state, category, 
                                               len(influencers), 0, 0, "Comprehensive")
                
                return f"""**INFLUENCER INTELLIGENCE ANALYSIS**

**Key Political Influencers Identified:**
{chr(10).join(f"• {inf}" for inf in influencers[:8])}

**Influencer Impact Assessment:**
{influencer_analysis}

**Recommended Influencer Engagement Strategy:**
- Identify top 3-5 influencers for direct collaboration
- Develop content partnership programs
- Monitor influencer sentiment and engagement
- Create influencer-specific campaign materials
- Track reach and conversion metrics"""

            elif category == "hashtag_trends":
                # Discover trending hashtags
                hashtags = self._discover_trending_hashtags(party, state, current_year)
                
                # Analyze hashtag performance
                hashtag_analysis = self._analyze_hashtag_data(hashtags, party, state)
                
                # Log analytics
                self._log_social_media_analytics(party, "unknown", state, category, 
                                               0, len(hashtags), 0, "Comprehensive")
                
                return f"""**HASHTAG TRENDS ANALYSIS**

**Trending Political Hashtags:**
{chr(10).join(f"• {tag}" for tag in hashtags[:10])}

**Hashtag Performance Analysis:**
{hashtag_analysis}

**Recommended Hashtag Strategy:**
- Adopt top-performing hashtags for campaign content
- Create party-specific branded hashtags
- Monitor hashtag sentiment and usage patterns
- Develop counter-hashtag strategies for opposition tags
- Schedule hashtag campaigns around key events"""

            elif category == "target_audience_analysis":
                # Analyze target demographics
                demographics = self._analyze_target_demographics(party, state, current_year)
                
                return f"""**TARGET AUDIENCE ANALYSIS**

**Age Group Insights:**
{chr(10).join(f"• {age}: Priority demographic" for age in list(demographics.get('age_groups', {}).keys())[:5])}

**Gender Engagement Patterns:**
{chr(10).join(f"• {gender}: Engagement strategy required" for gender in list(demographics.get('gender_patterns', {}).keys())[:3])}

**Platform Preferences:**
{chr(10).join(f"• {platform}: High engagement potential" for platform in list(demographics.get('platform_preferences', {}).keys())[:5])}

**Targeting Recommendations:**
- Customize content for each age group
- Develop gender-specific messaging strategies
- Optimize platform-specific content formats
- Create demographic-targeted ad campaigns
- Monitor engagement patterns by demographic"""

            elif category == "social_campaigns":
                # Generate campaign strategies
                influencers = self._discover_social_media_influencers(party, state, current_year)
                hashtags = self._discover_trending_hashtags(party, state, current_year)
                demographics = self._analyze_target_demographics(party, state, current_year)
                
                campaigns = self._generate_social_media_campaigns(party, state, influencers, hashtags, demographics)
                
                # Log analytics
                total_campaigns = (len(campaigns.get('influencer_campaigns', [])) + 
                                 len(campaigns.get('hashtag_campaigns', [])) + 
                                 len(campaigns.get('demographic_campaigns', [])))
                self._log_social_media_analytics(party, "unknown", state, category, 
                                               len(influencers), len(hashtags), total_campaigns, "Comprehensive")
                
                return f"""**SOCIAL MEDIA CAMPAIGN STRATEGIES**

**Influencer Collaboration Campaigns:**
{chr(10).join(f"• {camp['influencer']}: {camp['campaign_type']}" for camp in campaigns['influencer_campaigns'][:5])}

**Hashtag Campaign Themes:**
{chr(10).join(f"• {camp['hashtag']}: {camp['campaign_theme']}" for camp in campaigns['hashtag_campaigns'][:5])}

**Demographic-Targeted Campaigns:**
{chr(10).join(f"• {camp['target_demographic']}: {camp['content_style']}" for camp in campaigns['demographic_campaigns'][:5])}

**Implementation Roadmap:**
- Phase 1: Influencer outreach and partnership agreements
- Phase 2: Hashtag campaign launch with content calendar
- Phase 3: Demographic-targeted content rollout
- Phase 4: Cross-platform campaign amplification
- Phase 5: Performance monitoring and optimization"""

            else:
                # Default social media analysis using web search
                category_content = []
                
                for query in queries[:3]:  # Limit queries for specialized analysis
                    try:
                        search_result = self._fast_web_search(query)
                        if search_result and len(search_result.strip()) > 50:
                            category_content.append(search_result)
                        time.sleep(0.5)
                    except:
                        continue
                
                combined_content = "\n\n---SOCIAL MEDIA BREAK---\n\n".join(category_content)
                if combined_content.strip():
                    return self._create_social_media_analysis(combined_content, category, party, state)
                else:
                    return f"Limited {category.replace('_', ' ')} intelligence - requires enhanced social media monitoring."
        
        except Exception as e:
            return f"Social media intelligence collection error for {category}: {str(e)[:200]}"

    def _analyze_influencer_data(self, influencers: List[str], party: str, state: str) -> str:
        """Analyze influencer data for strategic insights"""
        if not influencers:
            return "No significant political influencers identified for detailed analysis."
        
        analysis = f"""Based on discovered influencers, key insights:
• Total identified influencers: {len(influencers)}
• Potential reach: High-impact political content creators
• Engagement opportunity: Direct collaboration potential
• Monitoring priority: Track sentiment and party alignment
• Strategic value: Amplification of campaign messages"""
        
        return analysis

    def _analyze_hashtag_data(self, hashtags: List[str], party: str, state: str) -> str:
        """Analyze hashtag data for strategic insights"""
        if not hashtags:
            return "No significant trending hashtags identified for analysis."
        
        analysis = f"""Based on discovered hashtags, strategic insights:
• Total trending hashtags: {len(hashtags)}
• Campaign integration: Immediate adoption potential
• Viral potential: High engagement trending topics
• Opposition monitoring: Counter-narrative opportunities
• Strategic timing: Optimal for campaign amplification"""
        
        return analysis

    def _create_social_media_analysis(self, content: str, analysis_type: str, party: str, state: str) -> str:
        """Create specialized social media analysis"""
        if not content or len(content.strip()) < 50:
            return f"Limited {analysis_type.replace('_', ' ')} data for social media analysis."
        
        try:
            # Enhanced prompt for social media analysis
            social_media_prompt = f"""Analyze the following social media intelligence for {party} in {state or 'India'}:

SOCIAL MEDIA INTELLIGENCE:
{content}

STRATEGIC SOCIAL MEDIA ANALYSIS FRAMEWORK:
1. **Platform Performance Assessment** - Current effectiveness across platforms
2. **Content Strategy Insights** - What content performs best
3. **Audience Engagement Patterns** - How audiences interact with political content
4. **Viral Potential Analysis** - Opportunities for viral campaign content
5. **Competitive Analysis** - Opposition social media strategies
6. **Influencer Impact Assessment** - Key voices and their reach
7. **Hashtag Strategy Recommendations** - Trending tags to leverage
8. **Crisis Management Preparedness** - Social media risk mitigation

Provide detailed social media strategy analysis (400-500 words) with specific actionable recommendations:"""
            
            analysis = self.llm.invoke(social_media_prompt)
            
            # Add social media specific markers
            timestamped_analysis = f"[SOCIAL MEDIA INTELLIGENCE - {datetime.now().strftime('%B %Y')}]\n\n{analysis}"
            
            max_tokens = self.TOKEN_LIMITS.get(f"{analysis_type}_analysis", 500)
            return self._truncate_to_tokens(timestamped_analysis, max_tokens)
            
        except Exception as e:
            return f"Social media analysis generation error for {analysis_type}: {str(e)[:200]}"

    def _fast_web_search(self, query: str, state: str = None) -> str:
        """Optimized fast web search with multilingual support and enhanced processing"""
        try:
            segments = []
            
            # Get state-specific configuration
            language_config = STATE_LANGUAGE_MAPPING.get(state, {}) if state else {}
            preferred_domains = language_config.get("domains", [])
            primary_language = language_config.get("primary", "english")
            
            # Enhanced query with time-sensitive and language-specific keywords
            if state and primary_language != "english":
                enhanced_query = f"{query} {state} {primary_language} latest news {datetime.now().strftime('%Y %B')}"
            else:
                enhanced_query = f"{query} latest news {datetime.now().strftime('%Y %B')}"
            
            # Optimized search with increased results for better content variety
            search_results = DDGS().text(enhanced_query, num_results=4)  # Increased from 2 to 4
            
            # Prioritize results based on domain preference and credibility
            prioritized_results = self._prioritize_search_results(search_results, preferred_domains, state)
            
            for result in prioritized_results[:3]:  # Process top 3 prioritized results
                snippet = result.get("body", "")
                url = result.get("href", "")
                title = result.get("title", "")
                
                # Enhanced source categorization
                source_type = self._categorize_news_source(url, preferred_domains)
                
                if source_type in ["preferred_regional", "credible_news"]:
                    # For high-priority sources, try enhanced content extraction
                    try:
                        # Suppress SSL warnings
                        import urllib3
                        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
                        
                        response = requests.get(url, timeout=8, headers={
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                            'Accept-Language': 'en-US,en;q=0.9,hi;q=0.8'
                        }, verify=False)
                        soup = BeautifulSoup(response.text, 'html.parser')
                        
                        # Enhanced content extraction for regional sources
                        content = self._extract_fast_content(soup, primary_language)
                        
                        if content:
                            language_marker = f"[{primary_language.upper()}-NEWS]" if primary_language != "english" else "[NEWS]"
                            content_with_source = f"{language_marker} {title}\n{content}"
                            segments.append(self._truncate_to_tokens(content_with_source, 400))
                        else:
                            fallback_content = self._format_snippet_content(title, snippet, url, primary_language)
                            segments.append(self._truncate_to_tokens(fallback_content, 250))
                            
                    except:
                        # Enhanced fallback formatting
                        fallback_content = self._format_snippet_content(title, snippet, url, primary_language)
                        segments.append(self._truncate_to_tokens(fallback_content, 250))
                else:
                    # For other sources: enhanced snippet processing
                    enhanced_snippet = self._format_snippet_content(title, snippet, url, primary_language)
                    segments.append(self._truncate_to_tokens(enhanced_snippet, 200))
            
            combined = "\n\n---FAST SOURCE BREAK---\n\n".join(segments)
            return self._truncate_to_tokens(combined, self.TOKEN_LIMITS["web_search_content"])
            
        except Exception as e:
            return f"Fast multilingual search error for '{query}': {str(e)[:100]}"

    def _categorize_news_source(self, url: str, preferred_domains: List[str]) -> str:
        """Categorize news source by type and priority"""
        url_lower = url.lower()
        
        # Check preferred regional domains first
        if any(domain in url_lower for domain in preferred_domains):
            return "preferred_regional"
        
        # Check national credible sources
        if any(source in url_lower for source in 
               self.ENHANCED_NEWS_SOURCES["national_english"] + 
               self.ENHANCED_NEWS_SOURCES["national_hindi"]):
            return "credible_news"
        
        # Check specialized regional sources
        if any(source in url_lower for source in self.ENHANCED_NEWS_SOURCES["regional_specialized"]):
            return "specialized_regional"
        
        # Check political analysis sources
        if any(source in url_lower for source in self.ENHANCED_NEWS_SOURCES["political_analysis"]):
            return "political_analysis"
        
        return "general_web"

    def _extract_fast_content(self, soup: BeautifulSoup, language: str) -> str:
        """Fast content extraction optimized for different languages and site structures"""
        # Remove unwanted elements quickly
        for unwanted in soup(["script", "style", "nav", "footer", "advertisement"]):
            unwanted.decompose()
        
        # Language-specific content selectors
        if language == "hindi":
            content_selectors = [
                '.story-content', '.news-content', '.article-content', 
                '.content-body', '.news-detail', 'article', '.post-content'
            ]
        elif language in ["tamil", "telugu", "kannada", "malayalam"]:
            content_selectors = [
                '.article-content', '.story-body', '.news-content',
                '.content-area', '.post-content', 'article', '.main-content'
            ]
        elif language in ["marathi", "gujarati", "bengali"]:
            content_selectors = [
                '.story-content', '.article-body', '.news-detail',
                '.content-body', 'article', '.post-content'
            ]
        else:
            # English and other languages
            content_selectors = [
                'article', '.story-content', '.article-content', '.post-content',
                '.news-content', '.main-content', '.content-body'
            ]
        
        # Try each selector and extract content
        for selector in content_selectors:
            elements = soup.select(selector)
            if elements:
                element = elements[0]  # Take first matching element
                paragraphs = element.find_all('p')
                content_paragraphs = [
                    p.get_text().strip() 
                    for p in paragraphs 
                    if len(p.get_text().strip()) > 60
                ][:3]  # First 3 substantial paragraphs
                
                if content_paragraphs:
                    content = ' '.join(content_paragraphs)
                    return self._clean_extracted_content(content)
        
        # Fallback to general paragraph extraction
        paragraphs = soup.find_all('p', limit=5)
        content_paragraphs = [
            p.get_text().strip() 
            for p in paragraphs 
            if len(p.get_text().strip()) > 60
        ][:3]
        
        if content_paragraphs:
            content = ' '.join(content_paragraphs)
            return self._clean_extracted_content(content)
        
        return ""

    def _discover_current_regional_issues(self, state: str, discovery_queries: List[str]) -> List[str]:
        """Fast parallel discovery of current regional issues"""
        print(f"   🔍 Fast-discovering current {state} political issues...")
        
        discovered_issues = []
        issue_keywords = set()
        
        # Parallel discovery for speed
        with ThreadPoolExecutor(max_workers=3) as executor:
            future_to_query = {
                executor.submit(self._fast_discovery_search, query): query
                for query in discovery_queries[:3]  # Limit discovery queries for speed
            }
            
            for future in as_completed(future_to_query):
                try:
                    keywords = future.result(timeout=8)
                    issue_keywords.update(keywords)
                except:
                    continue
        
        # Convert discovered keywords into clean issue phrases
        for keyword in list(issue_keywords)[:6]:  # Limit to top 6 issues
            if len(keyword) > 5 and keyword.replace(' ', '').isalnum():
                discovered_issues.append(keyword)
        
        print(f"   📋 Fast-discovered {len(discovered_issues)} current regional issues")
        return discovered_issues

    def _fast_discovery_search(self, query: str) -> List[str]:
        """Fast discovery search for regional issues"""
        keywords = []
        try:
            search_results = DDGS().text(query, num_results=2)  # Reduced for speed
            
            for result in search_results:
                title = result.get("title", "").lower()
                snippet = result.get("body", "").lower()
                combined_text = f"{title} {snippet}"
                
                # Quick keyword extraction
                extracted = self._extract_political_issues(combined_text, "")
                keywords.extend(extracted[:3])  # Limit extractions
                
        except:
            pass
        
        return keywords

    def _get_regional_intelligence_queries(self, state: str, party: str, year: int) -> List[str]:
        """Generate dynamic state-specific intelligence queries based on current search trends"""
        if not state:
            return [
                f"national political issues {party} {year}",
                f"pan-India concerns {party} latest",
                f"central government policies impact {party} {year}"
            ]
        
        # DYNAMIC approach: First discover current regional issues, then build queries
        regional_discovery_queries = [
            f"{state} political issues trending {year}",
            f"{state} current political controversies {year}",
            f"{state} election issues latest news",
            f"{state} policy debates {year}",
            f"{state} government criticism recent"
        ]
        
        # Discover current regional issues dynamically
        current_issues = self._discover_current_regional_issues(state, regional_discovery_queries)
        
        # Generate queries based on discovered issues + party positioning
        dynamic_queries = []
        
        # Add discovered issue-based queries
        for issue in current_issues:
            dynamic_queries.extend([
                f"{issue} {state} {party} position stance {year}",
                f"{issue} {state} {party} response latest",
                f"{party} {issue} {state} policy promises"
            ])
        
        # Add standard regional political queries
        standard_regional = [
            f"{state} local governance issues {party} criticism {year}",
            f"{state} development projects {party} stance latest",
            f"{state} cultural political issues {party} response {year}",
            f"{state} economic concerns {party} solutions",
            f"{state} social issues {party} outreach programs {year}",
            f"{state} infrastructure problems {party} promises",
            f"{state} law and order {party} criticism latest",
            f"{state} employment issues {party} job promises {year}"
        ]
        
        dynamic_queries.extend(standard_regional)
        
        # Limit to prevent token overflow while ensuring comprehensive coverage
        return dynamic_queries[:12]
    
    def _discover_current_regional_issues(self, state: str, discovery_queries: List[str]) -> List[str]:
        """Dynamically discover current trending issues in the state"""
        print(f"   🔍 Discovering current {state} political issues...")
        
        discovered_issues = []
        issue_keywords = set()
        
        for query in discovery_queries:
            try:
                # Quick search to identify trending issues
                search_results = DDGS().text(query, num_results=3)
                
                for result in search_results:
                    title = result.get("title", "").lower()
                    snippet = result.get("body", "").lower()
                    combined_text = f"{title} {snippet}"
                    
                    # Extract key issue terms using political keyword detection
                    extracted_issues = self._extract_political_issues(combined_text, state)
                    issue_keywords.update(extracted_issues)
                    
                time.sleep(0.5)  # Quick discovery, minimal delay
                
            except Exception as e:
                print(f"     ⚠️ Issue discovery failed for: {query[:50]}")
                continue
        
        # Convert discovered keywords into clean issue phrases
        for keyword in list(issue_keywords)[:8]:  # Limit to top 8 issues
            if len(keyword) > 5 and keyword.replace(' ', '').isalnum():
                discovered_issues.append(keyword)
        
        print(f"   📋 Discovered {len(discovered_issues)} current regional issues")
        return discovered_issues
    
    def _extract_political_issues(self, text: str, state: str) -> List[str]:
        """Extract political issue keywords from text using dynamic pattern matching"""
        
        # Dynamic issue patterns - these catch various types of political issues
        political_patterns = [
            # Language and cultural issues
            r'(\w+\s+language\s+\w+)', r'(\w+\s+imposition)', r'(linguistic\s+\w+)',
            r'(cultural\s+\w+)', r'(\w+\s+identity)', r'(heritage\s+\w+)',
            
            # Economic and development issues  
            r'(\w+\s+crisis)', r'(\w+\s+shortage)', r'(\w+\s+scarcity)',
            r'(unemployment\s+\w+)', r'(inflation\s+\w+)', r'(price\s+rise)',
            r'(\w+\s+development)', r'(industrial\s+\w+)', r'(economic\s+\w+)',
            
            # Social and governance issues
            r'(\w+\s+protests?)', r'(\w+\s+agitation)', r'(\w+\s+movement)',
            r'(law\s+and\s+order)', r'(women\s+safety)', r'(crime\s+\w+)',
            r'(corruption\s+\w+)', r'(scam\s+\w+)', r'(governance\s+\w+)',
            
            # Infrastructure and utilities
            r'(\w+\s+dispute)', r'(water\s+\w+)', r'(power\s+\w+)',
            r'(transport\s+\w+)', r'(road\s+\w+)', r'(infrastructure\s+\w+)',
            
            # Agricultural and rural issues
            r'(farmer\s+\w+)', r'(agriculture\s+\w+)', r'(crop\s+\w+)',
            r'(rural\s+\w+)', r'(irrigation\s+\w+)', r'(land\s+\w+)',
            
            # Caste and reservation issues
            r'(caste\s+\w+)', r'(reservation\s+\w+)', r'(quota\s+\w+)',
            r'(backward\s+class\w*)', r'(scheduled\s+\w+)', r'(tribal\s+\w+)',
            
            # Recent trending political terms
            r'(\w+\s+controversy)', r'(\w+\s+row)', r'(\w+\s+debate)',
            r'(\w+\s+policy)', r'(\w+\s+scheme)', r'(\w+\s+program)',
            r'(electoral\s+\w+)', r'(alliance\s+\w+)', r'(coalition\s+\w+)'
        ]
        
        extracted_issues = []
        
        for pattern in political_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                # Clean and validate the match
                clean_issue = ' '.join(match.split()) if isinstance(match, str) else ' '.join(match)
                clean_issue = clean_issue.strip().lower()
                
                # Filter out generic terms and ensure relevance
                if (len(clean_issue) > 8 and 
                    len(clean_issue) < 50 and
                    not any(generic in clean_issue for generic in ['the', 'and', 'for', 'with', 'this', 'that']) and
                    any(political in clean_issue for political in ['policy', 'issue', 'crisis', 'dispute', 'protest', 'scheme', 'program', 'development', 'controversy', 'language', 'caste', 'farmer', 'water', 'reservation'])):
                    
                    extracted_issues.append(clean_issue)
        
        # Remove duplicates and return unique issues
        return list(set(extracted_issues))[:6]  # Limit to prevent overflow

    def _real_time_web_search(self, query: str, max_results: int = 4) -> str:
        """Enhanced real-time web search with focus on recent content"""
        try:
            segments = []
            
            # Add time-sensitive keywords to get recent results
            enhanced_query = f"{query} latest news recent {datetime.now().strftime('%Y %B')}"
            
            search_results = DDGS().text(enhanced_query, num_results=max_results)
            
            for result in search_results:
                snippet = result.get("body", "")
                url = result.get("href", "")
                title = result.get("title", "")
                
                # Priority to recent news sources
                is_recent_news = any(keyword in url.lower() for keyword in [
                    'news', 'times', 'hindu', 'express', 'wire', 'scroll', 'quint', 
                    'ndtv', 'aaj', 'dainik', 'livelaw', 'newslaundry', 'thewire'
                ])
                
                try:
                    response = requests.get(url, timeout=10, headers={
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                    })
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Extract content more aggressively for news sites
                    content_selectors = ['article', '.story-content', '.article-content', 
                                       '.post-content', 'main', '.content']
                    
                    extracted_content = ""
                    for selector in content_selectors:
                        elements = soup.select(selector)
                        if elements:
                            paragraphs = elements[0].find_all('p')
                            content_paragraphs = [
                                p.get_text().strip() 
                                for p in paragraphs 
                                if len(p.get_text().strip()) > 80
                            ][:4]  # More paragraphs for detailed content
                            
                            if content_paragraphs:
                                extracted_content = "\n".join(content_paragraphs)
                                break
                    
                    if extracted_content:
                        # Add source credibility marker
                        source_marker = "[RECENT NEWS]" if is_recent_news else "[WEB SOURCE]"
                        content_with_source = f"{source_marker} {title}\n{extracted_content}"
                        segments.append(self._truncate_to_tokens(content_with_source, 400))
                    else:
                        segments.append(self._truncate_to_tokens(f"[SNIPPET] {title}\n{snippet}", 200))
                        
                except Exception as e:
                    # Fallback to snippet with enhanced context
                    segments.append(self._truncate_to_tokens(f"[SNIPPET] {title}\n{snippet}", 200))
            
            combined = "\n\n---SOURCE BREAK---\n\n".join(segments)
            return self._truncate_to_tokens(combined, self.TOKEN_LIMITS["web_search_content"])
            
        except Exception as e:
            return f"Real-time intelligence gathering error for '{query}': {str(e)[:150]}"

    def _discover_social_media_influencers(self, party: str, state: str, current_year: int) -> List[str]:
        """Discover key social media influencers in the political space"""
        print(f"   🔍 Discovering social media influencers for {party} in {state or 'India'}...")
        
        influencer_queries = [
            f"top political influencers {state or 'India'} {current_year} social media",
            f"political YouTube channels {state or 'India'} {party} supporters",
            f"Twitter influencers {state or 'India'} political opinions {current_year}",
            f"Instagram political content creators {state or 'India'} {current_year}",
            f"political bloggers {state or 'India'} {party} analysis {current_year}"
        ]
        
        discovered_influencers = []
        influencer_data = {}
        
        for query in influencer_queries:
            try:
                search_results = DDGS().text(query, num_results=3)
                
                for result in search_results:
                    title = result.get("title", "").lower()
                    snippet = result.get("body", "").lower()
                    combined_text = f"{title} {snippet}"
                    
                    # Extract influencer names and handles
                    extracted_influencers = self._extract_influencer_info(combined_text, state)
                    for influencer in extracted_influencers:
                        if influencer not in influencer_data:
                            influencer_data[influencer] = {
                                "mentions": 1,
                                "context": snippet[:200]
                            }
                        else:
                            influencer_data[influencer]["mentions"] += 1
                
                time.sleep(0.5)
                
            except Exception as e:
                print(f"     ⚠️ Influencer discovery failed for: {query[:50]}")
                continue
        
        # Sort by mentions and return top influencers
        sorted_influencers = sorted(influencer_data.items(), key=lambda x: x[1]["mentions"], reverse=True)
        discovered_influencers = [inf[0] for inf in sorted_influencers[:10]]
        
        print(f"   📋 Discovered {len(discovered_influencers)} key influencers")
        return discovered_influencers

    def _extract_influencer_info(self, text: str, state: str) -> List[str]:
        """Extract influencer names and handles from text"""
        influencer_patterns = [
            r'@(\w+)',  # Twitter handles
            r'(\w+\s+\w+)\s+(?:influencer|youtuber|blogger|creator)',
            r'(?:influencer|creator|youtuber)\s+(\w+\s+\w+)',
            r'(\w+\s+\w+)\s+(?:has|have)\s+(?:\d+)?(?:k|K|million|M)?\s+(?:followers|subscribers)',
            r'popular\s+(?:political\s+)?(?:influencer|creator|youtuber)\s+(\w+\s+\w+)'
        ]
        
        extracted_influencers = []
        
        for pattern in influencer_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    match = ' '.join(match)
                
                clean_influencer = match.strip().title()
                if (len(clean_influencer) > 3 and 
                    len(clean_influencer) < 30 and
                    not any(generic in clean_influencer.lower() for generic in ['the', 'and', 'for', 'with', 'this', 'that', 'news', 'channel'])):
                    extracted_influencers.append(clean_influencer)
        
        return list(set(extracted_influencers))[:5]

    def _discover_trending_hashtags(self, party: str, state: str, current_year: int) -> List[str]:
        """Discover trending political hashtags"""
        print(f"   🔍 Discovering trending hashtags for {party} in {state or 'India'}...")
        
        hashtag_queries = [
            f"trending political hashtags {state or 'India'} {current_year}",
            f"{party} hashtags trending {state or 'India'} social media",
            f"viral political hashtags {state or 'India'} {current_year}",
            f"election hashtags {state or 'India'} {current_year} trending",
            f"campaign hashtags {party} {state or 'India'} popular"
        ]
        
        discovered_hashtags = []
        hashtag_data = {}
        
        for query in hashtag_queries:
            try:
                search_results = DDGS().text(query, num_results=3)
                
                for result in search_results:
                    title = result.get("title", "")
                    snippet = result.get("body", "")
                    combined_text = f"{title} {snippet}"
                    
                    # Extract hashtags
                    extracted_hashtags = self._extract_hashtags(combined_text)
                    for hashtag in extracted_hashtags:
                        if hashtag not in hashtag_data:
                            hashtag_data[hashtag] = {
                                "mentions": 1,
                                "context": snippet[:100]
                            }
                        else:
                            hashtag_data[hashtag]["mentions"] += 1
                
                time.sleep(0.5)
                
            except Exception as e:
                print(f"     ⚠️ Hashtag discovery failed for: {query[:50]}")
                continue
        
        # Sort by mentions and return top hashtags
        sorted_hashtags = sorted(hashtag_data.items(), key=lambda x: x[1]["mentions"], reverse=True)
        discovered_hashtags = [tag[0] for tag in sorted_hashtags[:15]]
        
        print(f"   📋 Discovered {len(discovered_hashtags)} trending hashtags")
        return discovered_hashtags

    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from text"""
        # Pattern to match hashtags
        hashtag_pattern = r'#(\w+)'
        hashtags = re.findall(hashtag_pattern, text)
        
        # Clean and filter hashtags
        clean_hashtags = []
        for hashtag in hashtags:
            if (len(hashtag) > 2 and 
                len(hashtag) < 20 and
                not hashtag.isdigit()):
                clean_hashtags.append(f"#{hashtag}")
        
        return list(set(clean_hashtags))

    def _analyze_target_demographics(self, party: str, state: str, current_year: int) -> Dict:
        """Analyze target demographics for social media campaigns"""
        print(f"   🔍 Analyzing target demographics for {party} in {state or 'India'}...")
        
        demographic_queries = [
            f"social media demographics {party} {state or 'India'} supporters {current_year}",
            f"age group voting patterns {party} {state or 'India'} social media usage",
            f"gender based political engagement {party} {state or 'India'} digital platforms",
            f"urban rural digital divide {party} {state or 'India'} social media",
            f"youth political engagement {party} {state or 'India'} online platforms"
        ]
        
        demographic_insights = {
            "age_groups": {},
            "gender_patterns": {},
            "geographic_distribution": {},
            "platform_preferences": {},
            "engagement_patterns": {}
        }
        
        for query in demographic_queries:
            try:
                search_results = DDGS().text(query, num_results=2)
                
                for result in search_results:
                    snippet = result.get("body", "")
                    
                    # Extract demographic insights
                    age_insights = self._extract_age_insights(snippet)
                    gender_insights = self._extract_gender_insights(snippet)
                    platform_insights = self._extract_platform_insights(snippet)
                    
                    # Aggregate insights
                    for insight in age_insights:
                        demographic_insights["age_groups"][insight] = demographic_insights["age_groups"].get(insight, 0) + 1
                    
                    for insight in gender_insights:
                        demographic_insights["gender_patterns"][insight] = demographic_insights["gender_patterns"].get(insight, 0) + 1
                    
                    for insight in platform_insights:
                        demographic_insights["platform_preferences"][insight] = demographic_insights["platform_preferences"].get(insight, 0) + 1
                
                time.sleep(0.5)
                
            except Exception as e:
                print(f"     ⚠️ Demographic analysis failed for: {query[:50]}")
                continue
        
        print(f"   📊 Analyzed target demographics across multiple dimensions")
        return demographic_insights

    def _extract_age_insights(self, text: str) -> List[str]:
        """Extract age-related insights from text"""
        age_patterns = [
            r'(\d{2}-\d{2})\s+(?:year|age)',
            r'(youth|young|millennial|gen z|gen x|senior|elderly)',
            r'(18-25|26-35|36-45|46-55|56-65|65\+)',
            r'(first time voters|college students|working professionals|retired)'
        ]
        
        age_insights = []
        for pattern in age_patterns:
            matches = re.findall(pattern, text.lower())
            for match in matches:
                if isinstance(match, tuple):
                    match = ' '.join(match)
                age_insights.append(match.strip())
        
        return list(set(age_insights))

    def _extract_gender_insights(self, text: str) -> List[str]:
        """Extract gender-related insights from text"""
        gender_patterns = [
            r'(women|female|male|men)\s+(?:voters|supporters|engagement)',
            r'(?:gender|sex)\s+(?:gap|difference|pattern)',
            r'(working women|housewives|professional women|stay-at-home mothers)'
        ]
        
        gender_insights = []
        for pattern in gender_patterns:
            matches = re.findall(pattern, text.lower())
            for match in matches:
                if isinstance(match, tuple):
                    match = ' '.join(match)
                gender_insights.append(match.strip())
        
        return list(set(gender_insights))

    def _extract_platform_insights(self, text: str) -> List[str]:
        """Extract platform preference insights from text"""
        platform_patterns = [
            r'(facebook|instagram|twitter|youtube|whatsapp|linkedin|tiktok|snapchat)',
            r'(social media|digital platform|online engagement)',
            r'(mobile usage|smartphone|desktop|tablet)'
        ]
        
        platform_insights = []
        for pattern in platform_patterns:
            matches = re.findall(pattern, text.lower())
            for match in matches:
                if isinstance(match, tuple):
                    match = ' '.join(match)
                platform_insights.append(match.strip())
        
        return list(set(platform_insights))

    def _generate_social_media_campaigns(self, party: str, state: str, influencers: List[str], 
                                       hashtags: List[str], demographics: Dict) -> Dict:
        """Generate targeted social media campaign strategies"""
        
        campaign_strategies = {
            "influencer_campaigns": [],
            "hashtag_campaigns": [],
            "demographic_campaigns": [],
            "platform_specific_campaigns": [],
            "content_themes": []
        }
        
        # Generate influencer collaboration campaigns
        for influencer in influencers[:5]:
            campaign_strategies["influencer_campaigns"].append({
                "influencer": influencer,
                "campaign_type": "Political Awareness Collaboration",
                "content_format": "Interview/Discussion/Policy Explanation",
                "target_metrics": "Reach, Engagement, Conversion to Support"
            })
        
        # Generate hashtag campaigns
        for hashtag in hashtags[:8]:
            campaign_strategies["hashtag_campaigns"].append({
                "hashtag": hashtag,
                "campaign_theme": f"Build momentum around {hashtag}",
                "content_strategy": "User-generated content, policy explanations, success stories",
                "engagement_tactics": "Contests, challenges, user testimonials"
            })
        
        # Generate demographic-specific campaigns
        for age_group in demographics.get("age_groups", {}).keys():
            campaign_strategies["demographic_campaigns"].append({
                "target_demographic": age_group,
                "content_style": "Age-appropriate messaging and visuals",
                "platform_focus": "Platform preference based on demographic data",
                "key_issues": "Issues relevant to this demographic"
            })
        
        return campaign_strategies

    def _create_real_time_analysis(self, content: str, analysis_type: str, party: str, state: str = None) -> str:
        """Create analysis focused on current political developments with enhanced multilingual support"""
        if not content or len(content.strip()) < 50:
            return f"Limited current {analysis_type.replace('_', ' ')} intelligence - requires enhanced monitoring."
        
        # Get language context for better analysis
        language_config = self.STATE_LANGUAGE_MAPPING.get(state, {}) if state else {}
        primary_language = language_config.get("primary", "english")
        
        try:
            # Enhanced prompt for real-time political analysis with multilingual context
            real_time_prompt = f"""Analyze the following CURRENT political intelligence for {party} in {state or 'India'} (Language context: {primary_language}):

REAL-TIME MULTILINGUAL INTELLIGENCE:
{content}

ENHANCED ANALYSIS FRAMEWORK - Focus on RECENT developments (2024-2025):
1. **Current Developments Summary** - What has happened recently?
2. **Political Impact Assessment** - How does this affect {party}'s electoral prospects?
3. **Regional Cultural Context** - {state}-specific cultural and linguistic considerations
4. **Strategic Implications** - What should the campaign response be?
5. **Tactical Opportunities** - Specific actions to capitalize or counter
6. **Multilingual Communication Strategy** - Language-appropriate messaging in {primary_language}
7. **Risk Assessment** - Potential threats and mitigation strategies
8. **Timeline Considerations** - Urgency and immediate action items

Provide current political analysis (500-600 words) with focus on ACTIONABLE intelligence and {primary_language} regional insights:"""
            
            analysis = self.llm.invoke(real_time_prompt)
            
            # Add enhanced timestamp with language context
            language_marker = f" - {primary_language.upper()}" if primary_language != "english" else ""
            timestamped_analysis = f"[CURRENT INTELLIGENCE{language_marker} - {datetime.now().strftime('%B %Y')}]\n\n{analysis}"
            
            max_tokens = self.TOKEN_LIMITS.get(f"{analysis_type}_analysis", 700)
            return self._truncate_to_tokens(timestamped_analysis, max_tokens)
            
        except Exception as e:
            return f"Real-time analysis generation error for {analysis_type}: {str(e)[:200]}"

    def _get_enhanced_regional_sources(self, state: str) -> List[str]:
        """Get enhanced list of regional news sources for better crawling"""
        if not state or state not in self.STATE_LANGUAGE_MAPPING:
            return self.ENHANCED_NEWS_SOURCES["national_english"][:5]
        
        language_config = self.STATE_LANGUAGE_MAPPING[state]
        preferred_domains = language_config.get("domains", [])
        primary_language = language_config.get("primary", "english")
        
        enhanced_sources = []
        
        # Add state-specific preferred domains
        enhanced_sources.extend(preferred_domains)
        
        # Add language-specific national sources
        if primary_language == "hindi":
            enhanced_sources.extend(self.ENHANCED_NEWS_SOURCES["national_hindi"][:3])
        
        # Add general credible sources
        enhanced_sources.extend(self.ENHANCED_NEWS_SOURCES["national_english"][:3])
        enhanced_sources.extend(self.ENHANCED_NEWS_SOURCES["regional_specialized"][:2])
        
        return enhanced_sources[:10]  # Limit to top 10 sources

    def _validate_multilingual_content(self, content: str, expected_language: str) -> bool:
        """Validate if content is in expected language (basic validation)"""
        if not content or len(content.strip()) < 20:
            return False
        
        # Basic language detection based on script/characters
        language_indicators = {
            "hindi": ["की", "के", "में", "है", "और", "को", "से", "का", "पर", "न"],
            "tamil": ["க", "ம", "த", "ந", "ர", "ல", "வ", "ய", "ப", "ட"],
            "telugu": ["అ", "ఆ", "ఇ", "ఈ", "ఉ", "ఊ", "ఋ", "ౠ", "ఌ", "ౡ"],
            "kannada": ["ಕ", "ಖ", "ಗ", "ಘ", "ಙ", "ಚ", "ಛ", "ಜ", "ಝ", "ಞ"],
            "malayalam": ["അ", "ആ", "ഇ", "ഈ", "ഉ", "ഊ", "ഋ", "ൠ", "ഌ", "ൡ"],
            "bengali": ["অ", "আ", "ই", "ঈ", "উ", "ঊ", "ঋ", "ৠ", "ঌ", "ৡ"],
            "marathi": ["की", "के", "में", "आहे", "आणि", "ला", "ने", "चा", "वर", "नाही"],
            "gujarati": ["ક", "ખ", "ગ", "ઘ", "ઙ", "ચ", "છ", "જ", "ઝ", "ઞ"]
        }
        
        if expected_language == "english":
            # For English, check if it doesn't contain too many non-Latin characters
            non_latin_chars = sum(1 for char in content if ord(char) > 127)
            return non_latin_chars / len(content) < 0.3
        
        if expected_language in language_indicators:
            indicators = language_indicators[expected_language]
            found_indicators = sum(1 for indicator in indicators if indicator in content)
            return found_indicators >= 2  # At least 2 language indicators found
        
        return True  # Default to True for unknown languages

    def _create_tactical_analysis(self, content: str, analysis_type: str) -> str:
        """Create tactical analysis focused on execution details"""
        if not content or len(content.strip()) < 20:
            return f"Insufficient {analysis_type} intelligence for tactical analysis."
        
        try:
            # Create tactical analysis chain
            chain = self.analysis_prompt | self.llm
            
            # Ensure content fits comfortably in context
            safe_content = self._truncate_to_tokens(content, 1200)
            
            analysis = chain.invoke({"content": safe_content})
            
            # Ensure analysis fits token limits but allows for detailed tactical insights
            max_tokens = self.TOKEN_LIMITS[f"{analysis_type}_analysis"] if f"{analysis_type}_analysis" in self.TOKEN_LIMITS else 500
            return self._truncate_to_tokens(analysis, max_tokens)
            
        except Exception as e:
            return f"Tactical analysis generation error for {analysis_type}: {str(e)[:200]}"

    def generate_comprehensive_roadmap(self, party: str, election: str, state: str = None) -> Dict:
        """Generate comprehensive roadmap using async data collection + sequential slide generation"""
        
        scope = "pan-India" if election == "loksabha" else f"in {state}"
        
        print(f"🚀 HYBRID ASYNC ROADMAP GENERATION")
        print(f"🤖 Model: {self.model_name}")
        print(f"🎯 Target: {party} {election} {scope}")
        print(f"⚡ Data: Parallel collection | 📝 Slides: Sequential generation")
        print("=" * 70)
        
        # PHASE 1: Async comprehensive data collection (fast)
        collection_start = time.time()
        all_data = self.collect_comprehensive_data(party, election, state)
        collection_end = time.time()
        
        print(f"\n📊 Data collection completed in {collection_end - collection_start:.2f} seconds")
        
        # PHASE 2: Sequential roadmap module generation (deliberate pace)
        print(f"\n🎯 GENERATING COMPREHENSIVE ROADMAP (Sequential Mode)...")
        generation_start = time.time()
        
        roadmap = {}
        total_tokens_used = 0
        
        # Generate modules sequentially for quality
        for module_name, module_info in ROADMAP_MODULES.items():
            print(f"\n🔄 {module_name.replace('_', ' ').title()}...")
            roadmap[module_name] = {}
            
            for slide_num in module_info["slides"]:
                header = module_info["headers"][slide_num]
                sample = self.sample_slides.get(slide_num, "No sample available")
                
                print(f"   📝 Slide {slide_num}: {header}")
                
                try:
                    # Generate slide with comprehensive context (sequential for quality)
                    chain = self.slide_prompt | self.llm
                    
                    slide_content = chain.invoke({
                        "recent_developments": all_data.get("recent_developments", "")[:400],
                        "current_controversies": all_data.get("current_controversies", "")[:400],
                        "electoral_dynamics": all_data.get("electoral_dynamics", "")[:400],
                        "policy_announcements": all_data.get("policy_announcements", "")[:400],
                        "ground_sentiment": all_data.get("ground_sentiment", "")[:400],
                        "regional_issues": all_data.get("regional_issues", "")[:400],
                        "opposition_activities": all_data.get("opposition_activities", "")[:400],
                        "demographic_intelligence": all_data.get("demographic_intelligence", "")[:400],
                        "education_sentiment": all_data.get("education_sentiment", "")[:400],
                        "media_landscape": all_data.get("media_landscape", "")[:400],
                        "social_media_strategy": all_data.get("social_media_strategy", "")[:400],
                        "influencer_intelligence": all_data.get("influencer_intelligence", "")[:400],
                        "hashtag_trends": all_data.get("hashtag_trends", "")[:400],
                        "target_audience_analysis": all_data.get("target_audience_analysis", "")[:400],
                        "social_campaigns": all_data.get("social_campaigns", "")[:400],
                        "platform_analytics": all_data.get("platform_analytics", "")[:400],
                        "sample_text": sample[:400],
                        "header": header,
                        "party": party,
                        "election": election,
                        "scope": scope
                    })
                    
                    # Clean up the output
                    slide_content = self._clean_slide_content(slide_content)
                    
                    roadmap[module_name][slide_num] = {
                        "header": header,
                        "content": slide_content,
                        "status": "Generated",
                        "generation_method": "Sequential"
                    }
                    
                    tokens_used = self._count_tokens(slide_content)
                    total_tokens_used += tokens_used
                    
                    # Log generation
                    state_name = state if state else (scope.split()[-1] if 'in' in scope else None)
                    self._log_generation(party, election, state_name, module_name, 
                                       slide_num, tokens_used, "Success")
                    
                    print(f"   ✅ Generated ({tokens_used} tokens)")
                    
                except Exception as e:
                    error_msg = f"Generation failed: {str(e)[:300]}"
                    roadmap[module_name][slide_num] = {
                        "header": header,
                        "content": error_msg,
                        "status": "Failed",
                        "generation_method": "Sequential"
                    }
                    
                    state_name = state if state else (scope.split()[-1] if 'in' in scope else None)
                    self._log_generation(party, election, state_name, module_name, 
                                       slide_num, 0, "Failed")
                    
                    print(f"   ❌ Failed: {str(e)[:100]}")
        
        generation_end = time.time()
        
        print(f"\n📈 Roadmap generation completed in {generation_end - generation_start:.2f} seconds")
        print(f"🎯 Total processing time: {(collection_end - collection_start) + (generation_end - generation_start):.2f} seconds")
        
        # PHASE 3: Generate executive summary
        executive_summary = self._generate_executive_summary(roadmap, all_data, party, election)
        
        # Add comprehensive summary
        roadmap["generation_summary"] = {
            "model_used": self.model_name,
            "total_tokens_used": total_tokens_used,
            "data_collection_time": f"{collection_end - collection_start:.2f}s",
            "generation_time": f"{generation_end - generation_start:.2f}s",
            "total_processing_time": f"{(collection_end - collection_start) + (generation_end - generation_start):.2f}s",
            "data_collection_method": "Async Parallel",
            "slide_generation_method": "Sequential",
            "data_collection": all_data,
            "executive_summary": executive_summary,
            "timestamp": datetime.now().isoformat(),
            "status": "Complete"
        }
        
        return roadmap

    def _generate_modules_parallel(self, all_data: Dict, party: str, election: str, scope: str) -> Dict:
        """Generate roadmap modules with intelligent parallelization"""
        roadmap = {}
        
        # Process modules sequentially but slides within modules in parallel when possible
        for module_name, module_info in ROADMAP_MODULES.items():
            print(f"\n🔄 {module_name.replace('_', ' ').title()}...")
            roadmap[module_name] = {}
            
            # Generate slides in parallel within each module
            slide_futures = {}
            
            with ThreadPoolExecutor(max_workers=3) as executor:  # 3 parallel slides per module
                # Submit slide generation tasks
                for slide_num in module_info["slides"]:
                    header = module_info["headers"][slide_num]
                    sample = self.sample_slides.get(slide_num, "No sample available")
                    
                    future = executor.submit(
                        self._generate_single_slide,
                        slide_num, header, sample, all_data, party, election, scope
                    )
                    slide_futures[future] = (slide_num, header)
                
                # Collect results as they complete
                for future in as_completed(slide_futures):
                    slide_num, header = slide_futures[future]
                    try:
                        slide_data = future.result(timeout=60)  # 60 second timeout per slide
                        roadmap[module_name][slide_num] = slide_data
                        
                        tokens_used = self._count_tokens(slide_data.get('content', ''))
                        self._log_generation(party, election, scope.split()[-1] if 'in' in scope else None, 
                                           module_name, slide_num, tokens_used, "Success")
                        
                        print(f"   ✅ Slide {slide_num}: {header} ({tokens_used} tokens)")
                        
                    except Exception as e:
                        error_data = {
                            "header": header,
                            "content": f"Parallel generation failed: {str(e)[:300]}",
                            "status": "Failed"
                        }
                        roadmap[module_name][slide_num] = error_data
                        
                        self._log_generation(party, election, scope.split()[-1] if 'in' in scope else None,
                                           module_name, slide_num, 0, "Failed")
                        
                        print(f"   ❌ Slide {slide_num}: {header} - {str(e)[:100]}")
        
        return roadmap

    def _generate_single_slide(self, slide_num: int, header: str, sample: str, 
                             all_data: Dict, party: str, election: str, scope: str) -> Dict:
        """Generate a single slide with comprehensive context"""
        try:
            # Create slide generation chain
            chain = self.slide_prompt | self.llm
            
            slide_content = chain.invoke({
                "recent_developments": all_data.get("recent_developments", "")[:400],
                "current_controversies": all_data.get("current_controversies", "")[:400],
                "electoral_dynamics": all_data.get("electoral_dynamics", "")[:400],
                "policy_announcements": all_data.get("policy_announcements", "")[:400],
                "ground_sentiment": all_data.get("ground_sentiment", "")[:400],
                "regional_issues": all_data.get("regional_issues", "")[:400],
                "opposition_activities": all_data.get("opposition_activities", "")[:400],
                "demographic_intelligence": all_data.get("demographic_intelligence", "")[:400],
                "education_sentiment": all_data.get("education_sentiment", "")[:400],
                "media_landscape": all_data.get("media_landscape", "")[:400],
                "social_media_strategy": all_data.get("social_media_strategy", "")[:400],
                "influencer_intelligence": all_data.get("influencer_intelligence", "")[:400],
                "hashtag_trends": all_data.get("hashtag_trends", "")[:400],
                "target_audience_analysis": all_data.get("target_audience_analysis", "")[:400],
                "social_campaigns": all_data.get("social_campaigns", "")[:400],
                "platform_analytics": all_data.get("platform_analytics", "")[:400],
                "sample_text": sample[:400],
                "header": header,
                "party": party,
                "election": election,
                "scope": scope
            })
            
            # Clean up the output
            slide_content = self._clean_slide_content(slide_content)
            
            return {
                "header": header,
                "content": slide_content,
                "status": "Generated",
                "generation_method": "Parallel"
            }
            
        except Exception as e:
            return {
                "header": header,
                "content": f"Slide generation failed: {str(e)[:300]}",
                "status": "Failed",
                "generation_method": "Parallel",
                "status": "Complete"
            }

    def _clean_slide_content(self, content: str) -> str:
        """Clean and format slide content"""
        # Remove any unwanted prefixes or artifacts
        content = re.sub(r'^.*?\*\*[^*]+\*\*\s*', '', content, flags=re.MULTILINE)
        content = re.sub(r'^\[Begin[^\]]*\]\s*', '', content)
        content = content.strip()
        
        return content

    def _generate_executive_summary(self, roadmap: Dict, data: Dict, party: str, election: str) -> str:
        """Generate tactical executive summary"""
        summary_prompt = f"""Based on the comprehensive tactical roadmap for {party}'s {election} campaign, create a tactical executive summary.

TACTICAL INTELLIGENCE OVERVIEW:
- Recent Developments: {data.get('recent_developments', 'Not available')[:200]}...
- Current Controversies: {data.get('current_controversies', 'Not available')[:200]}...
- Electoral Dynamics: {data.get('electoral_dynamics', 'Not available')[:200]}...
- Policy Announcements: {data.get('policy_announcements', 'Not available')[:200]}...
- Ground Sentiment: {data.get('ground_sentiment', 'Not available')[:200]}...
- Regional Issues: {data.get('regional_issues', 'Not available')[:200]}...
- Opposition Activities: {data.get('opposition_activities', 'Not available')[:200]}...
- Demographic Intelligence: {data.get('demographic_intelligence', 'Not available')[:200]}...
- Education Sentiment: {data.get('education_sentiment', 'Not available')[:200]}...
- Media Landscape: {data.get('media_landscape', 'Not available')[:200]}...

EXECUTIVE SUMMARY REQUIREMENTS:
Generate a 500-word tactical executive summary covering:

1. **Strategic Position Assessment** - Current standing and opportunities
2. **Tactical Execution Priorities** - Top 3 operational focus areas with specific initiatives
3. **Resource Allocation Strategy** - Budget priorities and investment areas
4. **Success Metrics Framework** - KPIs, milestones, and monitoring systems
5. **Risk Mitigation Plan** - Key threats and countermeasures

Include specific tactical elements like:
- Branded campaign initiatives with names
- Digital products and platforms
- Ground mobilization events and programs
- Alliance and coalition specifics
- Timeline with critical milestones
- Budget estimates for major components

TACTICAL EXECUTIVE SUMMARY:"""
        
        try:
            summary = self.llm.invoke(summary_prompt)
            return self._truncate_to_tokens(summary, 800)
        except Exception as e:
            return f"Tactical executive summary generation failed: {str(e)[:200]}"

    def _log_generation(self, party: str, election: str, state: str, 
                       module: str, slide: int, tokens: int, status: str):
        """Log generation statistics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO generation_log 
                (party, election, state, module_name, slide_number, tokens_used, status, model_used)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (party, election, state, module, slide, tokens, status, self.model_name))
            
            conn.commit()
            conn.close()
        except:
            pass  # Fail silently for logging

    def _log_social_media_analytics(self, party: str, election: str, state: str, 
                                  category: str, influencers_found: int, 
                                  hashtags_found: int, campaigns_generated: int, 
                                  analysis_quality: str):
        """Log social media analytics statistics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO social_media_analytics 
                (party, election, state, category, influencers_found, hashtags_found, 
                 campaigns_generated, analysis_quality)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (party, election, state, category, influencers_found, hashtags_found, 
                  campaigns_generated, analysis_quality))
            
            conn.commit()
            conn.close()
        except:
            pass  # Fail silently for logging

    def export_comprehensive_roadmap(self, roadmap: Dict, party: str, 
                                   election: str, output_file: str):
        """Export comprehensive roadmap with all analytics"""
        
        with open(output_file, 'w', encoding='utf-8') as f:
            # Header
            f.write(f"# COMPREHENSIVE POLITICAL ROADMAP\n")
            f.write(f"## {party.upper()} {election.upper()} STRATEGY\n")
            f.write("=" * 80 + "\n\n")
            
            # Generation info
            summary = roadmap.get("generation_summary", {})
            f.write("## GENERATION DETAILS\n")
            f.write(f"Model Used: {summary.get('model_used', 'Unknown')}\n")
            f.write(f"Total Tokens: {summary.get('total_tokens_used', 'Unknown')}\n")
            f.write(f"Generated: {summary.get('timestamp', 'Unknown')}\n")
            f.write(f"Status: {summary.get('status', 'Unknown')}\n\n")
            
            # Executive summary
            f.write("## EXECUTIVE SUMMARY\n")
            f.write("-" * 50 + "\n")
            f.write(summary.get("executive_summary", "Not available") + "\n\n")
            
            # Enhanced data insights with tactical focus
            f.write("## TACTICAL INTELLIGENCE OVERVIEW\n")
            f.write("-" * 50 + "\n")
            data = summary.get("data_collection", {})
            intelligence_categories = {
                "recent_developments": "Recent Political Developments",
                "current_controversies": "Current Controversies & Issues", 
                "electoral_dynamics": "Electoral Dynamics & Candidate Updates",
                "policy_announcements": "Policy Announcements & Promises",
                "ground_sentiment": "Ground-Level Sentiment Intelligence",
                "regional_issues": "Regional Issues & Local Concerns",
                "opposition_activities": "Opposition Activities & Counter-strategies",
                "demographic_intelligence": "Women & Youth Demographic Intelligence",
                "education_sentiment": "Education Policy & Student Sentiment",
                "media_landscape": "Media Coverage & Influence Analysis",
                "social_media_strategy": "Social Media Strategy & Digital Engagement",
                "influencer_intelligence": "Political Influencer Analysis & Outreach",
                "hashtag_trends": "Trending Hashtags & Viral Content Analysis",
                "target_audience_analysis": "Social Media Audience Demographics & Targeting",
                "social_campaigns": "Social Media Campaign Strategies & Implementation",
                "platform_analytics": "Platform-Specific Performance & Analytics"
            }
            
            for analysis_type, content in data.items():
                category_name = intelligence_categories.get(analysis_type, analysis_type.title())
                f.write(f"**{category_name}:**\n")
                f.write(content[:400] + "...\n\n")
            
            # Detailed roadmap
            f.write("## DETAILED STRATEGIC ROADMAP\n")
            f.write("=" * 60 + "\n\n")
            
            for module_name, slides in roadmap.items():
                if module_name == "generation_summary":
                    continue
                    
                f.write(f"### {module_name.upper().replace('_', ' ')}\n")
                f.write("-" * 50 + "\n\n")
                
                for slide_num, slide_data in slides.items():
                    f.write(f"#### Slide {slide_num}: {slide_data['header']}\n")
                    f.write(f"*Generation Status: {slide_data['status']}*\n\n")
                    f.write(slide_data['content'] + "\n\n")
                    f.write("-" * 30 + "\n\n")

def main():
    parser = argparse.ArgumentParser(
        description="Ollama-Powered Political Roadmap Generator"
    )
    parser.add_argument("-m", "--model", 
                       default="political-llama-3.1-8b",
                       help="Ollama model name (default: political-llama-3.1-8b)")
    parser.add_argument("-i", "--sample-file", 
                       help="Sample roadmap file (optional)")
    parser.add_argument("-p", "--party", required=True,
                       help="Political party name")
    parser.add_argument("-e", "--election", 
                       choices=["loksabha", "vidhansabha"], 
                       required=True)
    parser.add_argument("-s", "--state", 
                       help="State (required for vidhansabha)")
    parser.add_argument("-o", "--output", 
                       default="ollama_roadmap.txt")
    parser.add_argument("-d", "--database", 
                       default="ollama_analytics.db")
    parser.add_argument("--base-url",
                       default="http://localhost:11434",
                       help="Ollama server URL")
    parser.add_argument("--temperature",
                       type=float,
                       default=0.7,
                       help="Model temperature (0.0-1.0)")
    parser.add_argument("--tactical-mode",
                       action="store_true",
                       help="Generate professional tactical execution roadmap (12 slides)")
    parser.add_argument("--professional-mode",
                       action="store_true",
                       help="Generate ultra-detailed professional consultant-grade roadmap")
    parser.add_argument("--micro-targeting",
                       action="store_true", 
                       default=True,
                       help="Include granular caste/community micro-targeting strategies")
    parser.add_argument("--intelligence-depth",
                       choices=["basic", "detailed", "comprehensive"],
                       default="comprehensive",
                       help="Level of political intelligence gathering")
    
    args = parser.parse_args()

    if args.election == "vidhansabha" and not args.state:
        print("❌ Error: State required for vidhansabha elections")
        sys.exit(1)

    print("🚀 INITIALIZING OLLAMA POLITICAL ROADMAP ENGINE")
    print("=" * 60)
    print(f"🤖 Model: {args.model}")
    print(f"🎯 Party: {args.party}")
    print(f"📊 Election: {args.election}")
    print(f"🌍 Scope: {args.state if args.state else 'Pan-India'}")
    print(f"💾 Database: {args.database}")
    print(f"📄 Output: {args.output}")
    print("=" * 60)
    
    try:
        engine = OllamaRoadmapEngine(
            model_name=args.model,
            sample_file=args.sample_file,
            db_path=args.database,
            temperature=args.temperature,
            base_url=args.base_url
        )
        
        # Generate comprehensive roadmap
        roadmap = engine.generate_comprehensive_roadmap(
            args.party, 
            args.election, 
            args.state
        )
        
        # Export results
        engine.export_comprehensive_roadmap(
            roadmap, 
            args.party, 
            args.election, 
            args.output
        )
        
        summary = roadmap.get("generation_summary", {})
        print(f"\n🎉 ROADMAP GENERATION COMPLETE!")
        print(f"🤖 Model Used: {summary.get('model_used', 'Unknown')}")
        print(f"📊 Total Tokens: {summary.get('total_tokens_used', 'Unknown')}")
        print(f"📄 Output File: {args.output}")
        print(f"💾 Analytics DB: {args.database}")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()